# MTG AI Project

This is a learning project focused on creating an AI chatbot for the Magic: The Gathering card game. Users can ask questions to search for cards. Like, "show me all the blue cards that include trees in the artwork." It will have an initial focus on the Commander format.

This project is unofficial Fan Content permitted under the [Fan Content Policy](https://company.wizards.com/en/legal/fancontentpolicy). Not approved/endorsed by Wizards. Portions of the materials used are property of Wizards of the Coast. ©Wizards of the Coast LLC.

## Contents

- [Magic API POC](#magic-api-poc)
- [Card Data Download](#card-data-download)
- [Research Concepts](#research-concepts)

## Magic API POC

A small local app for searching Magic cards in plain English, e.g. "blue creatures with flying, mana value 3 or less, for commander". It is two FastAPI apps (a UI and a backend API) over a local SQLite database built from the Scryfall bulk data. No external AI provider or API key is needed: questions are parsed by a small rule-based parser (`src/magic_api/ai/query_parser.py`) that recognizes colors, card types, common keywords, mana value, "commander", quoted phrases and `named X`.

Requires Python 3.11+.

### Install

```shell
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

### Load card data (once)

This uses the existing downloader to fetch the `oracle_cards` bulk file (about 25 MB), then loads it into `data/magic.db`:

```shell
make load-data
```

Without `make` (for example on Windows):

```shell
SCRYFALL_BULK_TYPE=oracle_cards python card-data-download/driver.py
python -m magic_api load-data
```

### Run

```shell
python -m magic_api        # or: make run
```

- UI: http://127.0.0.1:8000 (opens in your browser automatically; add `--no-browser` to skip)
- API docs (Swagger): http://127.0.0.1:8001/docs
- Health check: http://127.0.0.1:8001/health

Press Ctrl+C to stop both apps. Run the tests with `make test` (or `python -m pytest`).

### Configuration

All settings live in `src/magic_api/config.yaml` (sections `ui`, `backend`, `ai`, `database`) and are read through `src/magic_api/utils/config.py`. Override any value with an environment variable named `MAGIC_<SECTION>_<KEY>`, for example `MAGIC_BACKEND_PORT=9001` or `MAGIC_DATABASE_URL=sqlite:////tmp/magic.db` (lists are comma-separated). Set `MAGIC_API_CONFIG` to use a different YAML file. Relative paths resolve against the repository root.

## Card Data Download

The script under `card-data-download` pulls bulk card data from Scrfall.com's API. This data will be transformed and inserted into a database for reference.

Run the script with:
```shell
python3 card-data-download/driver.py
```

By default, it downloads the `default_cards` bulk file and writes results into the `bulk-data` folder at the project root:

- `bulk-data/bulk-data-catalog.json` (bulk metadata)
- `bulk-data/<downloaded-file>` (for example `oracle-cards-YYYYMMDDHHMMSS.jsonl.gz`)

To download a different bulk type, set `SCRYFALL_BULK_TYPE`, for example:

```shell
SCRYFALL_BULK_TYPE=oracle_cards python3 card-data-download/driver.py
```

You can also use Makefile targets for each bulk type:

```shell
make bulk-default-cards
make bulk-oracle-cards
make bulk-unique-artwork
make bulk-all-cards
make bulk-rulings
make bulk-art-tags
make bulk-oracle-tags
```

To run all bulk data downloads in one command:

```shell
make bulk-all
```

Valid Bulk Data Types

- oracle_cards
- unique_artwork
- default_cards
- all_cards
- rulings
- art_tags
- oracle_tags

- [Bulk Data Files - Scrfall](https://scryfall.com/docs/api/bulk-data)

## Research Concepts

The `research-concepts` folder holds artifacts from our development. Such as initial system design concepts, prototype scripts or items we individually wanted to explore as part of this learning project.
