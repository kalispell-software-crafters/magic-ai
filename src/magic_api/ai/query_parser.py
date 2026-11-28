"""Turns a plain-English card question into database filters.

This is a small rule-based parser, not an LLM: it recognises colors, card
types, common keywords, mana value, "commander", quoted phrases and
"named X". It also returns a readable `interpretation` so the UI can show
how the question was understood. Config `ai.provider` names the strategy;
only "rules" exists today, which keeps the POC runnable without API keys.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from magic_api.database.cards import CardFilters

COLOR_WORDS = {"white": "W", "blue": "U", "black": "B", "red": "R", "green": "G"}
TYPE_WORDS = (
    "creature", "instant", "sorcery", "artifact", "enchantment", "planeswalker",
    "land", "battle", "legendary", "equipment", "aura", "vehicle", "saga",
)
KEYWORDS = (
    "flying", "trample", "haste", "lifelink", "deathtouch", "vigilance", "menace",
    "reach", "first strike", "double strike", "hexproof", "flash", "indestructible",
    "ward", "defender", "prowess", "infect", "proliferate",
)

_LESS = r"or less|or fewer|or lower"
_MORE = r"or more|or greater|or higher"
_CMC_PATTERNS = (
    # "mana value <= 3", "cmc 3 or less"
    re.compile(rf"\b(?:mana value|cmc|mv)\s*(<=|>=|<|>|=)?\s*(\d+)\s*({_LESS}|{_MORE})?"),
    # "costs 3 or less", "3 mana or more"
    re.compile(rf"\b(?:(?:cost|costs|costing)\s+(\d+)|(\d+)\s*(?:mana|cmc))\s*({_LESS}|{_MORE})?"),
)


@dataclass
class ParsedQuery:
    filters: CardFilters
    interpretation: list[str] = field(default_factory=list)


def _apply_cmc(f: CardFilters, op: str | None, n: int, suffix: str | None) -> str:
    if suffix and suffix in _LESS.split("|") or op in ("<=", "<"):
        f.cmc_max = n - 1 if op == "<" else n
        return f"mana value <= {f.cmc_max:g}"
    if suffix or op in (">=", ">"):
        f.cmc_min = n + 1 if op == ">" else n
        return f"mana value >= {f.cmc_min:g}"
    f.cmc_min = f.cmc_max = n
    return f"mana value = {n}"


def parse_query(question: str) -> ParsedQuery:
    text = question.lower().strip()
    f = CardFilters()
    notes: list[str] = []

    # "named Sol Ring" / 'called "Sol Ring"'
    m = re.search(r"\b(?:named|called)\s+\"?([^\"]+?)\"?\s*$", question, re.I)
    if m:
        f.name = m.group(1).strip()
        notes.append(f"name contains '{f.name}'")
        text = text[: m.start()]

    # Quoted phrases -> oracle text
    for phrase in re.findall(r"\"([^\"]+)\"", text):
        f.text.append(phrase)
        notes.append(f"text contains '{phrase}'")
    text = re.sub(r"\"[^\"]*\"", " ", text)

    # Mana value
    for pattern in _CMC_PATTERNS:
        m = pattern.search(text)
        if not m:
            continue
        if pattern is _CMC_PATTERNS[0]:
            op, n, suffix = m.group(1), int(m.group(2)), m.group(3)
        else:
            op, n, suffix = None, int(m.group(1) or m.group(2)), m.group(3)
        notes.append(_apply_cmc(f, op, n, suffix))
        text = text[: m.start()] + " " + text[m.end():]
        break

    # Colors
    colorless = re.search(r"\bcolorless\b", text)
    if colorless:
        f.colorless = True
        notes.append("colorless")
    for word, letter in COLOR_WORDS.items():
        if re.search(rf"\b{word}\b", text):
            f.colors += letter
            notes.append(word)

    # Types and keywords
    for word in TYPE_WORDS:
        if re.search(rf"\b{word}s?\b", text):
            f.type_line.append(word)
            notes.append(f"type: {word}")
    for word in KEYWORDS:
        if re.search(rf"\b{word}\b", text):
            f.text.append(word)
            notes.append(f"text contains '{word}'")

    if re.search(r"\b(commander|edh)\b", text):
        f.commander_legal = True
        notes.append("legal in Commander")

    # Nothing recognised: treat the whole question as a name search.
    if not notes:
        f.name = question.strip()
        notes.append(f"name contains '{f.name}'")

    return ParsedQuery(filters=f, interpretation=notes)
