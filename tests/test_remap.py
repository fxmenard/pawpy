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
