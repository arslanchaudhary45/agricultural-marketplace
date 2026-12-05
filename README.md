# Agricultural Marketplace

Connect farmers with buyers through crop listings and product information. Data is stored in `marketplace.json` next to the code.
Use it from the command line or from the web app below.

## Web app

```bash
cd agricultural-marketplace
pip install -r requirements.txt
python app.py
```

Then open http://127.0.0.1:5000 in your browser. The web app has the same
features as the command line: add, list, edit and delete every record type,
plus the dashboard statistics. Set the `PORT` environment variable to run
on a different port.

## Setup

```bash
cd agricultural-marketplace
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Requirements

- Python 3.12+
- Flask (for the web app only; see `requirements.txt`)

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

The tests in `tests/` cover the service layer in `agricultural_marketplace.py`: adding,
editing and deleting records, validation errors and corrupted data files.

## Architecture

- `agricultural_marketplace.py` — the service layer: record rules, validation and storage
  (typed functions, `MarketplaceError` on bad input). The `cmd_*` functions
  at the bottom are thin command-line wrappers around it.
- `app.py` — the Flask web UI: thin routes that validate HTTP input
  and call the service. No record rules live in the routes.
- `templates/` + `static/` — the web pages and the shared design
  system (same layout, colors and components as the other projects).
- `marketplace.json` — the data file (created on first use; shipped with
  a small set of clearly-marked demo records).

## Command line

```bash
cd agricultural-marketplace
python3 agricultural_marketplace.py --help
```

## Commands

### Listings

```bash
python3 agricultural_marketplace.py add-listing --farmer <farmer> --crop <crop> --variety <variety> --quantity <quantity> --unit <unit> --price_per_unit <price_per_unit> --location <location> --phone <phone> --status <status>
python3 agricultural_marketplace.py list-listings
python3 agricultural_marketplace.py edit-listing 1 --farmer <new value>
python3 agricultural_marketplace.py delete-listing 1
```


## Data

Records are saved in `marketplace.json` in this folder.
