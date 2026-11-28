import gzip
import json

import pytest

from magic_api.database import cards
from magic_api.utils import config

SAMPLE = [
    {"id": "1", "name": "Sol Ring", "mana_cost": "{1}", "cmc": 1.0, "type_line": "Artifact",
     "oracle_text": "{T}: Add {C}{C}.", "colors": [], "color_identity": [], "rarity": "uncommon",
     "set": "c21", "legalities": {"commander": "legal"},
     "image_uris": {"normal": "https://img/sol.jpg"}, "scryfall_uri": "https://scryfall/sol"},
    {"id": "2", "name": "Storm Crow", "mana_cost": "{1}{U}", "cmc": 2.0,
     "type_line": "Creature — Bird", "oracle_text": "Flying", "colors": ["U"],
     "color_identity": ["U"], "legalities": {"commander": "legal"}, "image_uris": {}},
    {"id": "3", "name": "Serra Angel", "mana_cost": "{3}{W}{W}", "cmc": 5.0,
     "type_line": "Creature — Angel", "oracle_text": "Flying, vigilance", "colors": ["W"],
     "color_identity": ["W"], "legalities": {"commander": "legal"}},
    {"id": "4", "name": "Banned Thing", "cmc": 3.0, "type_line": "Sorcery", "colors": ["B"],
     "color_identity": ["B"], "oracle_text": "Draw a card.", "legalities": {"commander": "banned"}},
    {"id": "5", "name": "Delver of Secrets // Insectile Aberration", "cmc": 1.0, "colors": [],
     "color_identity": ["U"], "legalities": {"commander": "legal"},
     "card_faces": [
         {"name": "Delver of Secrets", "type_line": "Creature — Human Wizard",
          "oracle_text": "Transform.", "colors": ["U"],
          "image_uris": {"normal": "https://img/delver.jpg"}},
         {"name": "Insectile Aberration", "type_line": "Creature — Human Insect",
          "oracle_text": "Flying"}]},
]


@pytest.fixture
def db(tmp_path, monkeypatch):
    """Temp SQLite DB loaded with SAMPLE cards; config cache is reset around it."""
    monkeypatch.setenv("MAGIC_DATABASE_URL", f"sqlite:///{tmp_path / 'test.db'}")
    config.get_config.cache_clear()
    cards._initialized.clear()
    bulk = tmp_path / "oracle-cards-test.jsonl.gz"
    with gzip.open(bulk, "wt", encoding="utf-8") as fp:
        fp.write("\n".join(json.dumps(c) for c in SAMPLE) + "\n")
    cards.load_bulk(bulk)
    yield tmp_path
    config.get_config.cache_clear()
    cards._initialized.clear()
