"""Local SQLite card store: load Scryfall bulk data, search it.

Loads the JSONL file written by card-data-download/driver.py (one Scryfall
card object per line, optionally gzipped).
"""

from __future__ import annotations

import gzip
import json
import sqlite3
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable

from magic_api.utils.config import database_path, get, resolve_path

SCHEMA = """
CREATE TABLE IF NOT EXISTS cards (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    mana_cost TEXT,
    cmc REAL,
    type_line TEXT,
    oracle_text TEXT,
    colors TEXT NOT NULL DEFAULT '',          -- letters, e.g. 'UB'
    color_identity TEXT NOT NULL DEFAULT '',
    power TEXT,
    toughness TEXT,
    rarity TEXT,
    set_code TEXT,
    image_uri TEXT,
    scryfall_uri TEXT,
    commander_legal INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_cards_name ON cards(name);
"""

_COLUMNS = (
    "id", "name", "mana_cost", "cmc", "type_line", "oracle_text", "colors",
    "color_identity", "power", "toughness", "rarity", "set_code", "image_uri",
    "scryfall_uri", "commander_legal",
)
_initialized: set[Path] = set()


@dataclass
class CardFilters:
    """All fields optional; combined with AND."""

    name: str | None = None
    text: list[str] = field(default_factory=list)       # oracle text contains each
    type_line: list[str] = field(default_factory=list)  # type line contains each
    colors: str = ""                                    # must include each letter
    colorless: bool = False
    identity_within: str | None = None                  # color identity subset of
    cmc_min: float | None = None
    cmc_max: float | None = None
    commander_legal: bool | None = None


def connect() -> sqlite3.Connection:
    path = database_path()
    if path not in _initialized:
        path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    if path not in _initialized:
        conn.executescript(SCHEMA)
        _initialized.add(path)
    return conn


def _to_row(card: dict[str, Any]) -> tuple | None:
    if "id" not in card or "name" not in card:
        return None
    faces = card.get("card_faces") or []
    uris = card.get("image_uris") or (faces[0].get("image_uris") if faces else None) or {}
    oracle_text = card.get("oracle_text") or "\n//\n".join(
        f.get("oracle_text") or "" for f in faces
    )
    colors = card.get("colors") or (faces[0].get("colors") if faces else None) or []
    return (
        card["id"],
        card["name"],
        card.get("mana_cost"),
        card.get("cmc"),
        card.get("type_line") or " // ".join(f.get("type_line", "") for f in faces),
        oracle_text or None,
        "".join(colors),
        "".join(card.get("color_identity") or []),
        card.get("power"),
        card.get("toughness"),
        card.get("rarity"),
        card.get("set"),
        uris.get("normal") or uris.get("large") or uris.get("small"),
        card.get("scryfall_uri"),
        1 if (card.get("legalities") or {}).get("commander") == "legal" else 0,
    )


def _iter_jsonl(path: Path) -> Iterable[dict[str, Any]]:
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as fp:
        for line in fp:
            line = line.strip()
            if line:
                yield json.loads(line)


def find_bulk_file() -> Path:
    """Newest downloaded bulk file matching database.bulk_prefix."""
    bulk_dir = resolve_path(get("database", "bulk_dir"))
    prefix = get("database", "bulk_prefix")
    matches = sorted(bulk_dir.glob(f"{prefix}*.jsonl*"), key=lambda p: p.stat().st_mtime)
    if not matches:
        raise FileNotFoundError(
            f"No {prefix}*.jsonl[.gz] file in {bulk_dir}. "
            "Download one first (e.g. `make bulk-oracle-cards`)."
        )
    return matches[-1]


def load_bulk(path: Path, batch_size: int = 2000) -> int:
    """Insert/replace every card in a Scryfall JSONL dump. Returns rows loaded."""
    placeholders = ", ".join("?" for _ in _COLUMNS)
    sql = f"INSERT OR REPLACE INTO cards ({', '.join(_COLUMNS)}) VALUES ({placeholders})"
    total, batch = 0, []
    with connect() as conn:
        for card in _iter_jsonl(path):
            row = _to_row(card)
            if row is None:
                continue
            batch.append(row)
            if len(batch) >= batch_size:
                conn.executemany(sql, batch)
                total += len(batch)
                batch = []
        if batch:
            conn.executemany(sql, batch)
            total += len(batch)
    return total


def _like(value: str) -> str:
    escaped = value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def _where(f: CardFilters) -> tuple[str, list[Any]]:
    clauses: list[str] = []
    params: list[Any] = []
    if f.name:
        clauses.append("name LIKE ? ESCAPE '\\'")
        params.append(_like(f.name))
    for term in f.text:
        clauses.append("oracle_text LIKE ? ESCAPE '\\'")
        params.append(_like(term))
    for term in f.type_line:
        clauses.append("type_line LIKE ? ESCAPE '\\'")
        params.append(_like(term))
    for letter in f.colors.upper():
        clauses.append("colors LIKE ?")
        params.append(f"%{letter}%")
    if f.colorless:
        clauses.append("colors = ''")
    if f.identity_within is not None:
        for letter in "WUBRG":
            if letter not in f.identity_within.upper():
                clauses.append("color_identity NOT LIKE ?")
                params.append(f"%{letter}%")
    if f.cmc_min is not None:
        clauses.append("cmc >= ?")
        params.append(f.cmc_min)
    if f.cmc_max is not None:
        clauses.append("cmc <= ?")
        params.append(f.cmc_max)
    if f.commander_legal is not None:
        clauses.append("commander_legal = ?")
        params.append(1 if f.commander_legal else 0)
    return (f"WHERE {' AND '.join(clauses)}" if clauses else ""), params


def search(f: CardFilters, limit: int = 20, offset: int = 0) -> tuple[int, list[dict[str, Any]]]:
    """Returns (total matching, one page of cards ordered by name)."""
    where, params = _where(f)
    with connect() as conn:
        total = conn.execute(f"SELECT COUNT(*) FROM cards {where}", params).fetchone()[0]
        rows = conn.execute(
            f"SELECT * FROM cards {where} ORDER BY name LIMIT ? OFFSET ?",
            [*params, limit, offset],
        ).fetchall()
    return total, [dict(r) for r in rows]


def get_card(card_id: str) -> dict[str, Any] | None:
    with connect() as conn:
        row = conn.execute("SELECT * FROM cards WHERE id = ?", (card_id,)).fetchone()
    return dict(row) if row else None


def count() -> int:
    with connect() as conn:
        return conn.execute("SELECT COUNT(*) FROM cards").fetchone()[0]
