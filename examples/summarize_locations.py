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
  replace-token   the instance is one token inside a longer string (path, href)
  inspect         server-like keys whose values never match a known instance
  review-label    titles, names and object names: never rewritten automatically
  review          anything else
"""

import csv
import re
from collections import Counter, defaultdict
from pathlib import Path

DUMPS = Path("dumps")

# older scans folded only part of a UUID: sheet_model<id>-30cd-497f-8cdb-<id>
_PARTIAL_UUID = re.compile(r"<id>(?:-[0-9a-f]{4}){3}-<id>", re.IGNORECASE)

VALUE_KEYS = {"server", "servername", "selecteddatabase", "database", "datasource", "instance"}
TOKEN_KEYS = {"href", "path", "url", "mdx"}
INSPECT_KEYS = {"servers", "databases", "instances"}
LABEL_KEYS = {"name", "originalpath", "title", "default", "content", "bookname", "cube", "caption", "description"}


def refold(location: str) -> str:
    return _PARTIAL_UUID.sub("<id>", location)


def category(location: str) -> str:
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

    unknown = Counter()
    values_path = DUMPS / "instance_values.csv"
    if values_path.exists():
        with values_path.open(encoding="utf-8") as f:
            for row in csv.DictReader(f):
                location = refold(row["location"])
                if category(location) == "replace-value" and row["known_instance"] != "True":
                    unknown[row["value"]] += 1

    by_category = defaultdict(list)
    for location, stats in rows.items():
        by_category[category(location)].append((location, stats))

    with (DUMPS / "location_rules.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["category", "location", "mentions", "assets_approx", "known_values", "other_values"])
        for cat in sorted(by_category):
            for location, s in sorted(by_category[cat], key=lambda x: -x[1]["mentions"]):
                writer.writerow([cat, location, s["mentions"], s["assets"], s["known_values"], s["other_values"]])

    with (DUMPS / "unknown_instances.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["value", "distinct_locations"])
        writer.writerows(unknown.most_common())

    print(f"{len(rows)} locations after refolding (from the scan's raw list)\n")
    for cat in ("replace-value", "replace-token", "inspect", "review-label", "review"):
        items = by_category.get(cat, [])
        mentions = sum(s["mentions"] for _, s in items)
        print(f"{cat}: {len(items)} locations, {mentions} mentions")
        for location, s in sorted(items, key=lambda x: -x[1]["mentions"])[:12]:
            print(f"  {s['mentions']:>6} {s['known_values']:>6} {s['other_values']:>6}  {location}")
        print()
    print(f"{len(unknown)} distinct values in server fields are not instances of the scanned PAW")
    print(f"Saved {DUMPS / 'location_rules.csv'} (shareable) and {DUMPS / 'unknown_instances.csv'} (for you)")


if __name__ == "__main__":
    main()
