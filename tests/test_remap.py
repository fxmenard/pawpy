from pypaw.remap import find_instance_references, rewrite_strings

SPEC = {
    "widgets": [
        {"server": "SalesDev", "mdx": "SELECT {} ON 0 FROM [Revenue]"},
        {"source": {"database": "salesdev", "cube": "Revenue"}},
        {"title": "SalesDevelopment report"},  # longer word: not a reference
    ],
    "SalesDev": {"note": "a key can hold the name too"},
}


def test_finds_whole_token_case_insensitive_in_values_and_keys():
    refs = find_instance_references(SPEC, ["SalesDev"])
    paths = sorted(r.path_str for r in refs)
    assert paths == ["$.<key:SalesDev>", "$.widgets[0].server", "$.widgets[1].source.database"]


def test_longest_name_wins():
    refs = find_instance_references({"a": "SalesDevArchive"}, ["SalesDev", "SalesDevArchive"])
    assert [r.instance for r in refs] == ["SalesDevArchive"]


def test_rewrite_strings_copies_and_rewrites_keys():
    out = rewrite_strings(SPEC, lambda s: s.replace("SalesDev", "SalesQal"))
    assert out["widgets"][0]["server"] == "SalesQal"
    assert "SalesQal" in out and "SalesDev" in SPEC


def test_fold_path_folds_indexes_and_generated_ids():
    from pypaw.remap import fold_path

    path = ("tm1", "sync", "values", "sheet_model0000019a2b3c4d5e_00000000", 3, "serverName")
    assert fold_path(path) == "$.tm1.sync.values.sheet_model<id>[*].serverName"
    uuid_key = "sheet_model3f2a9c1e-30cd-497f-8cdb-0a1b2c3d4e5f"
    assert fold_path(("sync", "values", uuid_key, 0, "serverName")) == "$.sync.values.sheet_model<id>[*].serverName"
    assert fold_path(("layout", "items", 0, "features", "PAContentLoader", "server")) == (
        "$.layout.items[*].features.PAContentLoader.server"
    )


def test_server_like_values_finds_server_keys_only():
    from pypaw.remap import server_like_values

    found = list(server_like_values(SPEC))
    assert [(p, v) for p, v in found] == [
        (("widgets", 0, "server"), "SalesDev"),
        (("widgets", 1, "source", "database"), "salesdev"),
    ]
