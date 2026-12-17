"""Download the full JSON of Workspace assets and show where TM1 instance names appear.

Usage (same environment variables as smoke_test.py):

    python examples/inspect_asset.py "shared/Sales Dashboard" "shared/Budget Book"

For each asset it:
  1. saves the complete JSON to dumps/<asset name>.json (dumps/ is ignored by git: it
     stays on your machine);
  2. prints a SUMMARY of the JSON locations that mention a TM1 instance name, with
     list indexes folded to [*] and no values, safe to share;
  3. prints the DETAILS (location, instance, start of the value), for you only.
"""

import json
import re
import sys
from collections import Counter
from pathlib import Path

from connect import connect

from pypaw import PAWRestException
from pypaw.remap import find_instance_references

DUMPS = Path("dumps")
SERVER_KEY = re.compile(r"server|database|datasource|instance|^db$|dbname", re.IGNORECASE)


def outline(obj, depth=0, max_depth=3, indent="      "):
    """Print the shape of a JSON value (keys, types, list sizes) without any value."""
    pad = indent + "  " * depth
    if isinstance(obj, dict):
        for key, value in obj.items():
            kind = type(value).__name__
            size = f"[{len(value)}]" if isinstance(value, (list, dict)) else ""
            print(f"{pad}{key}: {kind}{size}")
            if depth < max_depth:
                outline(value, depth + 1, max_depth, indent)
    elif isinstance(obj, list) and obj and depth < max_depth:
        print(f"{pad}[0]:")
        outline(obj[0], depth + 1, max_depth, indent)


def server_like_keys(obj, path="$"):
    """Yield (folded path, value) for string values under keys that look like a server reference."""
    if isinstance(obj, dict):
        for key, value in obj.items():
            if isinstance(value, str) and SERVER_KEY.search(key):
                yield re.sub(r"\[\d+\]", "[*]", f"{path}.{key}"), value
            yield from server_like_keys(value, f"{path}.{key}")
    elif isinstance(obj, list):
        for i, value in enumerate(obj):
            yield from server_like_keys(value, f"{path}[{i}]")


def load_content(paw, asset, path):
    """The asset's full specification, trying the two forms PAW documents."""
    try:
        content = paw.content.get_content(asset.id)
    except PAWRestException as e:
        print(f"    /content answered HTTP {e.status_code}; trying $expand=content")
        content = paw.content.get_by_path(path, include_content=True).raw.get("content")
    if isinstance(content, str):  # some assets keep their spec as a JSON string
        try:
            content = json.loads(content)
        except ValueError:
            pass
    return content


def main(paths):
    paw = connect()
    databases = paw.databases.get_all()
    instances = {d.name for d in databases if d.name} | {d.display_name for d in databases if d.display_name}
    print(f"{len(databases)} TM1 instances known to PAW ({len(instances)} distinct names and display names)")
    DUMPS.mkdir(exist_ok=True)

    for path in paths:
        print(f"\n=== {path}")
        try:
            asset = paw.content.get_by_path(path)
            print(f"    type={asset.type} id={asset.id}")
            spec = load_content(paw, asset, path)
        except PAWRestException as e:
            print(f"    HTTP {e.status_code} {e.reason}: {e.message[:200]}")
            continue

        safe_name = re.sub(r"[^A-Za-z0-9_.-]+", "_", asset.name or path)
        out = DUMPS / f"{safe_name}.json"
        out.write_text(json.dumps(spec, indent=2, ensure_ascii=False), encoding="utf-8")
        size = out.stat().st_size
        print(f"    saved {out} ({size:,} bytes, top-level type {type(spec).__name__})")
        if isinstance(spec, dict):
            print(f"    top-level keys: {sorted(spec)[:25]}")

        refs = find_instance_references(spec, instances)
        folded = Counter(re.sub(r"\[\d+\]", "[*]", r.path_str) for r in refs)
        print(f"    SUMMARY: {len(refs)} mentions of an instance name in {len(folded)} locations")
        for location, count in folded.most_common():
            print(f"      {count:>4}  {location}")
        server_keys = list(server_like_keys(spec))
        print(f"    KEYS THAT LOOK LIKE A SERVER REFERENCE: {len(server_keys)}")
        for location, count in Counter(loc for loc, _ in server_keys).most_common(20):
            print(f"      {count:>4}  {location}")
        if isinstance(spec, dict) and "tm1" in spec:
            print("    SHAPE OF $.tm1 (keys and types only):")
            outline(spec["tm1"])
        print("    DETAILS (first 30, for you only):")
        for r in refs[:30]:
            print(f"      {r.path_str}  [{r.instance}]  {r.value[:90]!r}")
        for location, value in sorted(set(server_keys))[:30]:
            print(f"      {location}  {value[:90]!r}")

    paw.logout()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1:])
