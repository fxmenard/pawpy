"""List the books of a shared folder, then read a cube through TM1py.

Before running, create an OAuth client in PAW (Administration > Integrations) with
the redirect URL http://localhost:8765/callback, and set PAW_HOST, PAW_CLIENT_ID and
PAW_CLIENT_SECRET in your environment.
"""

import os

from pypaw import PAWService

with PAWService(
    os.environ["PAW_HOST"],
    client_id=os.environ["PAW_CLIENT_ID"],
    client_secret=os.environ["PAW_CLIENT_SECRET"],
    token_cache=os.path.expanduser("~/.pypaw/token.json"),
) as paw:
    for book in paw.content.get_books("shared", recursive=True):
        print(f"{book.path or ''}/{book.name}")

    for database in paw.databases.get_all():
        print(database.name, database.state)

    # Full TM1py API, through PAW (pip install "pypaw[tm1py]")
    tm1 = paw.tm1("Planning Sample")
    print(tm1.cubes.get_all_names())
