"""First write test: change the display name of YOUR OWN PAW account, then put it back.

Usage (same environment variables as smoke_test.py; PAW_USER = your login):

    python examples/rename_me.py "Fx Menard (pypaw test)"   # change it
    python examples/rename_me.py --restore                   # put the saved original back, exactly
    python examples/rename_me.py --restore --fix-accents     # same, repairing 'FranÃ§ois' into 'François'

Only your own user is touched, only its display name. Before writing, the current
record is saved to dumps/me_before.json and you are asked to confirm.
"""

import json
import os
import sys
from pathlib import Path

from connect import connect

from pypaw import PAWRestException
from pypaw.text import fix_mojibake

BACKUP = Path("dumps") / "me_before.json"


def find_me(paw):
    login = os.environ["PAW_USER"].lower()
    matches = [u for u in paw.users.get_all() if (u.login_id or "").lower() == login]
    if len(matches) != 1:
        sys.exit(f"Expected exactly one user with loginId {login!r}, found {len(matches)}")
    return matches[0]


def show(label, user):
    raw = user.raw
    print(
        f"    {label}: displayName={raw.get('displayName')!r} firstName={raw.get('firstName')!r} "
        f"lastName={raw.get('lastName')!r} lastModifiedDate={raw.get('lastModifiedDate')!r}"
    )


def write_name(paw, user_id, name):
    try:
        paw.users.update(user_id, displayName=name)
        print("    PATCH accepted")
    except PAWRestException as e:
        print(f"    PATCH refused: HTTP {e.status_code} {e.reason}: {e.message[:300]}")
        return False
    return True


def main(args):
    paw = connect()
    me = find_me(paw)
    show("now   ", me)

    restoring = bool(args) and args[0] == "--restore"
    if restoring and set(args[1:]) <= {"--fix-accents"}:
        if not BACKUP.exists():
            sys.exit(f"No backup at {BACKUP}")
        target = json.loads(BACKUP.read_text(encoding="utf-8"))["displayName"]
        if "--fix-accents" in args:
            target = fix_mojibake(target)
    elif len(args) == 1:
        target = args[0]
        if not BACKUP.exists():  # keep the very first original, never overwrite it
            BACKUP.parent.mkdir(exist_ok=True)
            BACKUP.write_text(json.dumps(me.raw, indent=2, ensure_ascii=False), encoding="utf-8")
            print(f"    original saved to {BACKUP}")
    else:
        sys.exit(__doc__)

    if input(f"    Set your display name to {target!r}? [y/N] ").strip().lower() != "y":
        sys.exit("    Cancelled, nothing written.")
    if write_name(paw, me.id, target):
        show("after ", find_me(paw))
        if not restoring:
            print("    To undo: python examples/rename_me.py --restore")
    paw.logout()


if __name__ == "__main__":
    main(sys.argv[1:])
