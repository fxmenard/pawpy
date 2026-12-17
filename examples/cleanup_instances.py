"""Plan the remapping of TM1 instance references in Workspace assets to one environment.

Usage:

    cp examples/environments.example.json environments.json   # then edit it
    python examples/cleanup_instances.py --env QAL                   # all of shared
    python examples/cleanup_instances.py --env QAL "shared/Finance" --limit 50

DRY RUN ONLY: nothing is written to PAW. The script connects to the PAW of the chosen
environment (``paw_host`` in environments.json, else PAW_HOST), reads every asset under
the folder and works out, with the conservative rules of ``pypaw.remap.remap_instances``,
which instance references do not belong to that environment and what they become:
INSTANCEDEV -> INSTANCEQAL for ``--env QAL``, INSTANCEDEV / INSTANCEQAL -> INSTANCE for
``--env PROD``.

Outputs (dumps/ is ignored by git):
  * dumps/cleanup_plan_<ENV>.csv: asset, type, JSON location, old and new instance,
    whether the new instance exists on that PAW, old and new full value;
  * dumps/cleanup_warnings_<ENV>.csv: other strings mentioning an instance, left as is
    (titles, cube names, folder paths...), for review;
  * dumps/cleanup_errors_<ENV>.csv: assets that could not be read.
"""

import argparse
import csv
import json
import os
from collections import Counter
from pathlib import Path

from connect import connect
from list_assets import walk
from scan_instance_locations import load_spec

from pypaw import PAWRestException
from pypaw.remap import InstanceNaming, fold_path, remap_instances

DUMPS = Path("dumps")


def load_config(path: Path) -> dict:
    if not path.exists():
        raise SystemExit(f"{path} not found: copy examples/environments.example.json to {path} and edit it")
    return json.loads(path.read_text(encoding="utf-8"))


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folder", nargs="?", default="shared")
    parser.add_argument("--env", required=True, help="target environment, as named in environments.json")
    parser.add_argument("--config", type=Path, default=Path("environments.json"))
    parser.add_argument("--limit", type=int, help="stop after this many assets (trial run)")
    args = parser.parse_args()

    config = load_config(args.config)
    envs = config["environments"]
    if args.env not in envs:
        raise SystemExit(f"unknown environment {args.env!r}; known: {', '.join(envs)}")
    naming = InstanceNaming({name: env.get("suffix", "") for name, env in envs.items()}, config.get("exceptions", {}))
    if envs[args.env].get("paw_host"):
        os.environ["PAW_HOST"] = envs[args.env]["paw_host"]
    print(f"Planning for {args.env} on {os.environ.get('PAW_HOST')} (dry run, nothing is written)")

    paw = connect()
    databases = paw.databases.get_all()
    # every environment's spelling of the instances this PAW knows, to warn about leftovers
    bases = {naming.split(d.name)[0] for d in databases if d.name}
    known = {naming.rename(base, env) for base in bases for env in envs}
    on_this_paw = {d.name.lower() for d in databases if d.name}

    plan, warnings, errors = [], [], []
    moves = Counter()
    scanned = 0
    for path, asset in walk(paw, args.folder):
        if asset.is_folder:
            continue
        if args.limit and scanned >= args.limit:
            break
        scanned += 1
        if scanned % 25 == 0:
            print(f"    {scanned} assets read, {len(plan)} changes planned")
        try:
            spec = load_spec(paw, asset, path)
        except PAWRestException as e:
            errors.append((path, asset.type, e.status_code))
            continue
        _, changes, refs = remap_instances(spec, lambda n: naming.rename(n, args.env), known)
        for c in changes:
            exists = c.new_instance.lower() in on_this_paw
            plan.append((path, asset.type, c.path_str, c.old_instance, c.new_instance, exists, c.old, c.new))
            moves[(c.old_instance, c.new_instance, exists)] += 1
        for r in refs:
            warnings.append((path, asset.type, fold_path(r.path), r.instance, r.value[:300]))
    paw.logout()

    DUMPS.mkdir(exist_ok=True)
    for name, header, rows in (
        (
            f"cleanup_plan_{args.env}.csv",
            ["asset", "type", "location", "old_instance", "new_instance", "target_exists", "old", "new"],
            plan,
        ),
        (f"cleanup_warnings_{args.env}.csv", ["asset", "type", "location", "instance", "value"], warnings),
        (f"cleanup_errors_{args.env}.csv", ["asset", "type", "http_status"], errors),
    ):
        with (DUMPS / name).open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(header)
            writer.writerows(rows)

    assets_changed = len({row[0] for row in plan})
    print(f"\n{scanned} assets read, {len(errors)} unreadable")
    print(f"{len(plan)} changes planned in {assets_changed} assets; {len(warnings)} other mentions left as is")
    for (old, new, exists), count in moves.most_common(40):
        flag = "" if exists else "   (target NOT on this PAW: deprecated or misspelled?)"
        print(f"  {count:>6}  {old} -> {new}{flag}")
    print(f"\nSee dumps/cleanup_plan_{args.env}.csv and dumps/cleanup_warnings_{args.env}.csv")


if __name__ == "__main__":
    main()
