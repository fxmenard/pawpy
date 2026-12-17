"""Find which URL form your PAW accepts to address an asset by its path.

Usage (same environment variables as smoke_test.py):

    python examples/probe_path.py "shared/Some Folder/Some Book"

It prints the "path" field PAW itself reports for the first assets under shared, then
tries several spellings of the asset path and shows the HTTP status of each. Nothing
is written to PAW.
"""

import sys
from urllib.parse import quote

from connect import connect


def spellings(path):
    bare = path.strip("/")
    for lead in ("", "/"):
        p = lead + bare
        yield f"{lead or 'no'} leading slash, plain /", quote(p, safe="/")
        yield f"{lead or 'no'} leading slash, %2F", quote(p, safe="")
        yield f"{lead or 'no'} leading slash, %252F", quote(p, safe="").replace("%2F", "%252F")


def main(path):
    paw = connect()
    rest = paw.rest
    session = rest._s

    print("Paths PAW reports under shared:")
    for asset in paw.content.get_children("shared")[:5]:
        print(f"    type={asset.type:<12} path={asset.raw.get('path')!r}")

    roots = {
        "/api/v1/content/assets": f"{rest.root_url}/api/v1/content/assets",
        "/pacontent/v1/Assets": f"{rest.root_url}/pacontent/v1/Assets",
    }
    print(f"\nProbing {path!r}:")
    for root_name, root in roots.items():
        for label, encoded in spellings(path):
            url = f"{root}(path='{encoded}')"
            try:
                status = session.get(url, timeout=rest.timeout).status_code
            except Exception as e:  # noqa: BLE001 (diagnostic script: report and go on)
                status = type(e).__name__
            print(f"    {status}  {root_name}  {label}")

    paw.logout()


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
