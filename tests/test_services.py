import json

import responses
from conftest import API


@responses.activate
def test_get_children_parses_assets(paw):
    responses.get(
        f"{API}/content/assets(path='shared')/assets",
        json={"value": [{"id": "1", "name": "Finance", "type": "folder"}, {"id": "2", "name": "P&L", "type": "book"}]},
    )
    assets = paw.content.get_children("shared")
    assert [a.name for a in assets] == ["Finance", "P&L"]
    assert assets[0].is_folder and assets[1].is_book
    assert assets[1].raw["id"] == "2"


@responses.activate
def test_get_books_recursive_walks_folders(paw):
    responses.get(
        f"{API}/content/assets(path='shared')/assets",
        json={"value": [{"id": "1", "name": "Finance", "type": "folder"}, {"id": "2", "name": "A", "type": "book"}]},
    )
    responses.get(
        f"{API}/content/assets(path='shared%2FFinance')/assets",
        json={"value": [{"id": "3", "name": "B", "type": "book"}, {"id": "4", "name": "V", "type": "view"}]},
    )
    assert [b.name for b in paw.content.get_books("shared", recursive=True)] == [
        "B",
        "A",
    ]  # depth-first, in listing order


@responses.activate
def test_create_folder_posts_body(paw):
    responses.post(f"{API}/content/assets", json={"id": "9", "name": "New", "type": "folder"})
    asset = paw.content.create_folder("New", "shared/Finance")
    assert asset.id == "9"
    assert json.loads(responses.calls[0].request.body) == {"name": "New", "type": "folder", "path": "shared/Finance"}


@responses.activate
def test_exists_false_on_404(paw):
    responses.get(f"{API}/content/assets(path='shared%2FMissing')", status=404)
    assert paw.content.exists("shared/Missing") is False


@responses.activate
def test_database_actions(paw):
    responses.get(f"{API}/databases", json={"value": [{"name": "Planning Sample", "state": "Running"}]})
    responses.post(f"{API}/databases/servers('Planning%20Sample')/restart", status=204)
    assert paw.databases.get_all_names() == ["Planning Sample"]
    assert paw.databases.restart("Planning Sample") is None


@responses.activate
def test_users_paginate(paw):
    page1 = [{"id": str(i), "loginId": f"u{i}"} for i in range(2)]
    responses.get(f"{API}/useradmin/users", json={"value": page1})
    users = paw.users.get_all(page_size=5)
    assert [u.login_id for u in users] == ["u0", "u1"]
    assert "%24top=5" in responses.calls[0].request.url
