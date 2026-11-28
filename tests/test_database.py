from magic_api.database import cards
from magic_api.database.cards import CardFilters


def names(f, **kw):
    return [c["name"] for c in cards.search(f, **kw)[1]]


def test_load_count(db):
    assert cards.count() == 5


def test_filters(db):
    # Delver's back face has Flying, so both blue flyers match.
    assert names(CardFilters(colors="U", type_line=["creature"], text=["flying"])) == [
        "Delver of Secrets // Insectile Aberration", "Storm Crow"]
    assert names(CardFilters(colors="U", text=["transform"])) == ["Delver of Secrets // Insectile Aberration"]
    assert names(CardFilters(colorless=True)) == ["Sol Ring"]  # Delver takes its front face color
    assert names(CardFilters(cmc_min=5)) == ["Serra Angel"]
    assert names(CardFilters(commander_legal=False)) == ["Banned Thing"]
    assert "Serra Angel" not in names(CardFilters(identity_within="U"))
    assert names(CardFilters(name="sol r")) == ["Sol Ring"]


def test_double_faced_card_uses_face_data(db):
    _, rows = cards.search(CardFilters(name="Delver"))
    assert rows[0]["image_uri"] == "https://img/delver.jpg"
    assert "Human Wizard" in rows[0]["type_line"]
    assert rows[0]["colors"] == "U"


def test_paging(db):
    total, rows = cards.search(CardFilters(), limit=2, offset=2)
    assert total == 5 and len(rows) == 2


def test_like_wildcards_are_literal(db):
    assert names(CardFilters(name="%")) == []
