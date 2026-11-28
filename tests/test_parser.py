from magic_api.ai.query_parser import parse_query


def test_colors_types_keywords_cmc_commander():
    f = parse_query("blue creatures with flying, mana value 3 or less, for commander").filters
    assert f.colors == "U"
    assert f.type_line == ["creature"]
    assert f.text == ["flying"]
    assert f.cmc_max == 3 and f.cmc_min is None
    assert f.commander_legal is True


def test_cost_phrases():
    assert parse_query("red instant that costs 1 or less").filters.cmc_max == 1
    f = parse_query("5 mana or more").filters
    assert f.cmc_min == 5
    f = parse_query("cmc < 4").filters
    assert f.cmc_max == 3
    f = parse_query("mana value 2").filters
    assert f.cmc_min == f.cmc_max == 2


def test_quoted_text_and_name():
    assert parse_query('artifact with "draw a card"').filters.text == ["draw a card"]
    assert parse_query("named Sol Ring").filters.name == "Sol Ring"


def test_fallback_is_name_search():
    parsed = parse_query("black lotus")  # 'black' is a color, so not a fallback
    assert parsed.filters.colors == "B"
    parsed = parse_query("Sol Ring")
    assert parsed.filters.name == "Sol Ring"
    assert parsed.interpretation == ["name contains 'Sol Ring'"]
