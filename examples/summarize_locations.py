"""Group the locations found by scan_instance_locations.py into remap categories.

Usage, after a scan (no PAW connection needed):

    python examples/summarize_locations.py

Reads dumps/instance_locations.csv and dumps/instance_values.csv and writes:
  * dumps/location_rules.csv: one row per location with a proposed category. No values:
    safe to share. This is the input for a cleanup / remap rule set.
  * dumps/unknown_instances.csv: values found in server fields that are not instances
    of the scanned PAW (stale or foreign references), with counts. For you only.

Categories (a proposal, to be reviewed):
  replace-value   the whole string is the instance name (server, serverName, ...)
  replace-prefix  values shaped "INSTANCE:OBJECT" (TM1 notation, e.g. a cube field):
                  only the part before the colon is the instance
  replace-token   the instance is one token inside a longer string (path, href)
  asset-path      Workspace paths of linked books/views: change only if folder names
                  differ between environments
  inspect         server-like keys whose values never match a known instance
  review-label    titles, names and object names: never rewritten automatically
  review          anything else
"""

import csv
import re
from collections import Counter, defaultdict
from pathlib import Path

DUMPS = Path("dumps")
# some asset strings are huge (embedded JSON or HTML); the default limit is 128 KB
csv.field_size_limit(2**31 - 1)

# older scans folded only part of a UUID: sheet_model<id>-30cd-497f-8cdb-<id>
_PARTIAL_UUID = re.compile(r"<id>(?:-[0-9a-f]{4}){3}-<id>", re.IGNORECASE)

VALUE_KEYS = {
    "server",
    "servername",
    "selecteddatabase",
    "database",
    "datasource",
    "instance",
    "tm1viewserver",
    "tm1websheetserver",
    "tiserverselected",
}
TOKEN_KEYS = {"href", "path", "url", "mdx", "imagelink", "hyperlink"}
#: Workspace folder paths of linked books and views: they follow the folder names
ASSET_PATH_SUFFIXES = (".content.path", "custom_properties.path", "tm1viewInfo.path")
#: user-entered data (process parameter values...): never rewritten automatically
DATA_PARENTS = ("savedRowsStates",)
INSPECT_KEYS = {"servers", "databases", "instances"}
LABEL_KEYS = {"name", "originalpath", "title", "default", "content", "bookname", "cube", "caption", "description"}


def refold(location: str) -> str:
    return _PARTIAL_UUID.sub("<id>", location)


def shape(value: str) -> str:
    """The form of a value: exact token, "prefix:rest", path/URL, or free text."""
    v = value.strip()
    if "://" in v:
        return "path"
    if re.fullmatch(r"[^:/\\()\s]+:[^:].*", v) and " " not in v.split(":", 1)[0]:
        return "prefix"
    if any(c in v for c in "/\\()") or "?" in v:
        return "path"
    if re.search(r"\s", v):
        return "text"
    return "exact"


def category(location: str, shapes: Counter = None) -> str:
    if any(parent in location for parent in DATA_PARENTS):
        return "review"
    if location.endswith(ASSET_PATH_SUFFIXES):
        return "asset-path"
    if shapes and shapes["prefix"] and shapes["prefix"] >= sum(shapes.values()) / 2:
        return "replace-prefix"
    last = location.rsplit(".", 1)[-1]
    is_item = last.endswith("[*]")
    key = last.replace("[*]", "").lower()
    if key in VALUE_KEYS or (key == "path" and is_item):
        return "replace-value"
    if key in TOKEN_KEYS:
        return "replace-token"
    if key in INSPECT_KEYS:
        return "inspect"
    if key in LABEL_KEYS:
        return "review-label"
    return "review"


def main():
    rows = defaultdict(lambda: Counter())
    with (DUMPS / "instance_locations.csv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            stats = rows[refold(row["location"])]
            for field in ("mentions", "assets", "known_values", "other_values"):
                stats[field] += int(row[field])

    shapes = defaultdict(Counter)  # location -> value shapes
    values = []
    values_path = DUMPS / "instance_values.csv"
    if values_path.exists():
        with values_path.open(encoding="utf-8") as f:
            for row in csv.DictReader(f):
                location = refold(row["location"])
                shapes[location][shape(row["value"])] += 1
                values.append((location, row))

    categories = {location: category(location, shapes.get(location)) for location in rows}
    unknown = Counter()
    for location, row in values:
        if categories.get(location) == "replace-value" and row["known_instance"] != "True":
            unknown[row["value"]] += 1

    by_category = defaultdict(list)
    for location, stats in rows.items():
        by_category[categories[location]].append((location, stats))

    def shape_str(location):
        return " ".join(f"{k}:{n}" for k, n in shapes[location].most_common()) if location in shapes else ""

    with (DUMPS / "location_rules.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(
            ["category", "location", "mentions", "assets_approx", "known_values", "other_values", "value_shapes"]
        )
        for cat in sorted(by_category):
            for location, s in sorted(by_category[cat], key=lambda x: -x[1]["mentions"]):
                writer.writerow(
                    [
                        cat,
                        location,
                        s["mentions"],
                        s["assets"],
                        s["known_values"],
                        s["other_values"],
                        shape_str(location),
                    ]
                )

    with (DUMPS / "unknown_instances.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["value", "distinct_locations"])
        writer.writerows(unknown.most_common())

    print(f"{len(rows)} locations after refolding (from the scan's raw list)\n")
    for cat in ("replace-value", "replace-prefix", "replace-token", "asset-path", "inspect", "review-label", "review"):
        items = by_category.get(cat, [])
        mentions = sum(s["mentions"] for _, s in items)
        print(f"{cat}: {len(items)} locations, {mentions} mentions")
        for location, s in sorted(items, key=lambda x: -x[1]["mentions"])[:12]:
            print(
                f"  {s['mentions']:>6} {s['known_values']:>6} {s['other_values']:>6}  {location}  {shape_str(location)}"
            )
        print()
    print(f"{len(unknown)} distinct values in server fields are not instances of the scanned PAW")
    print(f"Saved {DUMPS / 'location_rules.csv'} (shareable) and {DUMPS / 'unknown_instances.csv'} (for you)")


if __name__ == "__main__":
    main()
