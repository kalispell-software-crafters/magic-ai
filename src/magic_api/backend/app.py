"""Backend API (default port 8001): card search over the local SQLite database.

Interactive docs: /docs (Swagger UI) and /redoc.
"""

from __future__ import annotations

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from magic_api import __version__
from magic_api.ai.query_parser import parse_query
from magic_api.database import cards as db
from magic_api.database.cards import CardFilters
from magic_api.utils.config import get

app = FastAPI(
    title="Magic API",
    version=__version__,
    description=(
        "Search Magic: The Gathering cards loaded from Scryfall bulk data. "
        "Unofficial fan content under Wizards of the Coast's Fan Content Policy."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=get("backend", "cors_origins"),
    allow_methods=["*"],
    allow_headers=["*"],
)


class Card(BaseModel):
    id: str
    name: str
    mana_cost: str | None = None
    cmc: float | None = None
    type_line: str | None = None
    oracle_text: str | None = None
    colors: str = Field("", description="Color letters, e.g. `UB`. Empty = colorless.")
    color_identity: str = ""
    power: str | None = None
    toughness: str | None = None
    rarity: str | None = None
    set_code: str | None = None
    image_uri: str | None = None
    scryfall_uri: str | None = None
    commander_legal: bool = False


class SearchResponse(BaseModel):
    total: int = Field(..., description="Total matching cards across all pages.")
    offset: int
    limit: int
    cards: list[Card]


class AskRequest(BaseModel):
    question: str = Field(
        ..., min_length=1, max_length=500,
        examples=["blue creatures with flying, mana value 3 or less, for commander"],
    )
    limit: int | None = Field(None, ge=1, description="Page size (default and max set in config).")
    offset: int = Field(0, ge=0)


class AskResponse(SearchResponse):
    answer: str
    interpretation: list[str] = Field(
        ..., description="How the question was turned into filters."
    )


class Health(BaseModel):
    status: str = "ok"
    version: str
    cards: int = Field(..., description="Cards in the local database (0 = run `load-data`).")


def _cards(rows: list[dict]) -> list[Card]:
    return [Card(**{**r, "commander_legal": bool(r["commander_legal"])}) for r in rows]


def _limit(requested: int | None) -> int:
    return min(requested or get("backend", "default_limit"), get("backend", "max_limit"))


@app.get("/health", response_model=Health, tags=["meta"], summary="Liveness check")
def health() -> Health:
    return Health(version=__version__, cards=db.count())


@app.post(
    "/ask",
    response_model=AskResponse,
    tags=["cards"],
    summary="Ask a question in plain English",
    description=(
        "Parses the question with the built-in rule-based parser (colors, types, "
        "keywords, mana value, commander, quoted phrases, `named X`) and searches "
        "the local database. `interpretation` shows what was understood."
    ),
)
def ask(request: AskRequest) -> AskResponse:
    parsed = parse_query(request.question)
    limit = _limit(request.limit)
    total, rows = db.search(parsed.filters, limit=limit, offset=request.offset)
    if db.count() == 0:
        answer = "No card data is loaded yet. Run `python -m magic_api load-data` first."
    elif total == 0:
        answer = "No cards matched. Try fewer conditions."
    else:
        first, last = request.offset + 1, request.offset + len(rows)
        answer = f"Found {total} card{'s' if total != 1 else ''}. Showing {first}-{last}."
    return AskResponse(
        answer=answer, interpretation=parsed.interpretation, total=total,
        offset=request.offset, limit=limit, cards=_cards(rows),
    )


@app.get(
    "/cards/search",
    response_model=SearchResponse,
    tags=["cards"],
    summary="Search cards by structured filters",
    description="All filters are optional and combined with AND.",
)
def search_cards(
    name: str | None = Query(None, description="Substring of the card name."),
    text: str | None = Query(None, description="Substring of the Oracle text."),
    type_line: str | None = Query(None, description="Substring of the type line, e.g. `dragon`."),
    colors: str = Query("", description="Colors the card must include, e.g. `UB`."),
    identity_within: str | None = Query(
        None, description="Color identity must fit inside these colors, e.g. `WUG`."
    ),
    cmc_min: float | None = Query(None, ge=0),
    cmc_max: float | None = Query(None, ge=0),
    commander_legal: bool | None = Query(None),
    limit: int | None = Query(None, ge=1),
    offset: int = Query(0, ge=0),
) -> SearchResponse:
    filters = CardFilters(
        name=name,
        text=[text] if text else [],
        type_line=[type_line] if type_line else [],
        colors=colors,
        colorless=False,
        identity_within=identity_within,
        cmc_min=cmc_min,
        cmc_max=cmc_max,
        commander_legal=commander_legal,
    )
    page = _limit(limit)
    total, rows = db.search(filters, limit=page, offset=offset)
    return SearchResponse(total=total, offset=offset, limit=page, cards=_cards(rows))


@app.get(
    "/cards/{card_id}",
    response_model=Card,
    tags=["cards"],
    summary="Get one card by Scryfall id",
    responses={404: {"description": "No card with that id."}},
)
def get_card(card_id: str) -> Card:
    row = db.get_card(card_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Card not found")
    return _cards([row])[0]
