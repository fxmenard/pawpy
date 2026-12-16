"""First live test of pypaw against a Planning Analytics Workspace.

Each step is independent: a failure is printed and the next step still runs, so one
run tells you which endpoints work on your PAW release.

Set these environment variables first (PowerShell: $env:PAW_HOST = "paw.mycompany.com"):

    PAW_HOST            PAW host name, with :port if not 443
    PAW_CLIENT_ID       OAuth client id   (PAW > Administration > Integrations)
    PAW_CLIENT_SECRET   OAuth client secret
  or, without OAuth (experimental web-UI login; the password is asked at run time):
    PAW_USER            your PAW login (same as in the browser)
    PAW_NAMESPACE       optional: CAM namespace, only if PAW uses Cognos security
    PAW_DATABASE        optional: a TM1 database name, for the TM1py step
    PAW_CA_BUNDLE       optional: path to your company's root CA (.pem) if SSL verification fails

Run:  python examples/smoke_test.py
"""

import getpass
import os
import sys
import traceback

from pypaw import PAWRestException, PAWService


def step(title, func):
    print(f"\n=== {title}")
    try:
        func()
        print("    OK")
    except PAWRestException as e:
        print(f"    HTTP {e.status_code} {e.reason} on {e.url}\n    {e.message[:300]}")
    except Exception:  # report and carry on with the next step
        traceback.print_exc(limit=3)


def main():
    host = os.environ["PAW_HOST"]
    verify = os.environ.get("PAW_CA_BUNDLE") or True
    if os.environ.get("PAW_USER"):
        print("=== 1. Sign in with PAW_USER (web-UI login)")
        paw = PAWService(
            host,
            user=os.environ["PAW_USER"],
            password=getpass.getpass(f"Password for {os.environ['PAW_USER']}: "),
            namespace=os.environ.get("PAW_NAMESPACE"),
            verify=verify,
        )
        print(f"    OK, cookies: {sorted(c.name for c in paw.rest._s.cookies)}")
    else:
        paw = PAWService(
            host,
            client_id=os.environ["PAW_CLIENT_ID"],
            client_secret=os.environ.get("PAW_CLIENT_SECRET"),
            token_cache=os.path.expanduser("~/.pypaw/token.json"),
            verify=verify,
        )
        step("1. Sign in (OAuth, opens your browser the first time)", lambda: paw.rest.auth.get_token())

    def list_shared():
        assets = paw.content.get_children("shared")
        for asset in assets:
            print(f"    {asset.type!s:<10} {asset.name}")
        if assets:
            print(f"    raw keys of first asset: {sorted(assets[0].raw)}")

    step("2. Content: list the 'shared' folder (PAW 2.1.21 / 3.1.8)", list_shared)

    def show_raw(path):
        response = paw.rest.GET(path, params={"$top": 5}, timeout=30)
        print(f"    HTTP {response.status_code}, {len(response.content)} bytes, raw start:")
        print("    " + response.text[:600].replace("\n", " "))

    def list_databases():
        for db in paw.databases.get_all():
            print(f"    {db.name:<30} {db.state}")

    step("3. Databases: list (PAW 2.1.24 / 3.1.11)", list_databases)

    def list_users():
        users = paw.users.get_all()
        print(f"    {len(users)} users in total")
        me = os.environ.get("PAW_USER", "").lower()
        for user in users:
            if me and (user.login_id or "").lower() == me:
                print(f"    you: role={user.role} environment admin={user.is_environment_admin}")

    step("4. Users (PAW 2.1.25 / 3.1.12)", list_users)

    database = os.environ.get("PAW_DATABASE")
    if database:

        def tm1_via_paw():
            tm1 = paw.tm1(database)
            print(f"    TM1 version {tm1.version}")
            print(f"    first cubes: {tm1.cubes.get_all_names()[:5]}")

        step(f"5. TM1py through PAW on '{database}'", tm1_via_paw)

    paw.logout()


if __name__ == "__main__":
    sys.exit(main())
