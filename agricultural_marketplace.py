#!/usr/bin/env python3
"""Agricultural Marketplace — Connect farmers with buyers through crop listings and product information.

Architecture
------------
This module is the **service layer**: pure functions that own the data
and the rules (``load_data`` / ``save_data`` plus one add/list/update/
delete set per record type). They raise :class:`MarketplaceError` on bad input or a
missing record instead of printing or exiting, so the command-line app
and the Flask web app (``app.py``) can both use them.

The ``cmd_*`` functions at the bottom are the thin command-line
wrappers: they turn parsed arguments into service calls and print the
results. ``app.py`` does the same for HTTP requests.

Records are stored in ``marketplace.json`` next to this file. Standard
library only.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import date, datetime

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "marketplace.json")


class MarketplaceError(ValueError):
    """Raised when a agricultural marketplace operation is invalid (bad input, missing record)."""


# ---------------------------------------------------------------------------
# Persistence
# ---------------------------------------------------------------------------

def load_data() -> dict:
    """Load the whole store from :data:`DATA_FILE`.

    Returns an empty store when the file does not exist yet, and also
    when it is corrupted (a warning is printed to stderr in that case).
    """
    if not os.path.exists(DATA_FILE):
        return {"listings": []}
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        try:
            data = json.load(f)
        except json.JSONDecodeError:
            print(f"Warning: {DATA_FILE} is corrupted; starting with an "
                  "empty store.", file=sys.stderr)
            return {"listings": []}
    if not isinstance(data, dict):
        return {"listings": []}
    data.setdefault("listings", [])
    return data


def save_data(data: dict) -> None:
    """Persist ``data`` to :data:`DATA_FILE` as indented JSON."""
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


# ---------------------------------------------------------------------------
# Pure helpers (no I/O)
# ---------------------------------------------------------------------------

def parse_date(value: str, name: str = "date") -> date:
    """Parse a ``YYYY-MM-DD`` string into a :class:`datetime.date`.

    Raises :class:`MarketplaceError` on bad input.
    """
    try:
        return datetime.strptime(str(value), "%Y-%m-%d").date()
    except ValueError:
        raise MarketplaceError(f"invalid {name} {value!r}: expected YYYY-MM-DD")


def next_id(items: list[dict]) -> int:
    """Return the next free id for ``items``."""
    return max((t["id"] for t in items), default=0) + 1


def find_item(items: list[dict], item_id: int) -> dict | None:
    """Return the record with ``item_id``, or ``None`` when missing."""
    for item in items:
        if item["id"] == item_id:
            return item
    return None


def _req_str(value: object, label: str) -> str:
    """Require a non-blank string; raise :class:`MarketplaceError` otherwise."""
    text = str(value or '').strip()
    if not text:
        raise MarketplaceError(f"{label} is required.")
    return text


def _opt_str(value: object) -> str | None:
    """Return a stripped string, or ``None`` when blank."""
    text = str(value or '').strip()
    return text or None


def _to_float(value: object, label: str) -> float:
    """Coerce ``value`` to a float >= 0; raise :class:`MarketplaceError` otherwise."""
    try:
        number = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        raise MarketplaceError(f"{label} must be a number, got {value!r}.")
    if number < 0:
        raise MarketplaceError(f"{label} cannot be negative.")
    return number


def _to_float_any(value: object, label: str) -> float:
    """Coerce ``value`` to a float (negatives allowed); raise :class:`MarketplaceError` otherwise."""
    try:
        return float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        raise MarketplaceError(f"{label} must be a number, got {value!r}.")


def _to_int(value: object, label: str) -> int:
    """Coerce ``value`` to an int >= 0; raise :class:`MarketplaceError` otherwise."""
    try:
        number = int(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        raise MarketplaceError(f"{label} must be a whole number, got {value!r}.")
    if number < 0:
        raise MarketplaceError(f"{label} cannot be negative.")
    return number


def _to_date(value: object, label: str = "date") -> date | None:
    """Coerce ``value`` to a date (or ``None`` when blank)."""
    if value is None or str(value).strip() == '':
        return None
    if isinstance(value, date):
        return value
    return parse_date(str(value), label)


# ---------------------------------------------------------------------------
# Listings
# ---------------------------------------------------------------------------

def add_listing(farmer: str = "", crop: str = "", variety: str = "", quantity: float | None = None, unit: str = "", price_per_unit: float | None = None, location: str = "", phone: str = "", status: str = "") -> dict:
    """Create a listing, persist it and return it.

    Raises :class:`MarketplaceError` on invalid input.
    """
    farmer = _req_str(farmer, "Farmer")
    crop = _req_str(crop, "Crop")
    variety = _opt_str(variety)
    quantity = _to_float(quantity, "Quantity")
    unit = str(unit or "").strip()
    if unit not in ('kg', 'maund', 'ton', 'crate', 'dozen'):
        raise MarketplaceError(f"Invalid unit {unit!r}: "
                        f"expected one of kg, maund, ton, crate, dozen.")
    price_per_unit = _to_float(price_per_unit, "Price / unit (PKR)")
    location = _req_str(location, "Location")
    phone = _opt_str(phone)
    status = str(status or "").strip()
    if status not in ('available', 'sold', 'reserved'):
        raise MarketplaceError(f"Invalid status {status!r}: "
                        f"expected one of available, sold, reserved.")
    data = load_data()
    record = {
        "id": next_id(data["listings"]),
        "farmer": farmer,
        "crop": crop,
        "variety": variety,
        "quantity": quantity,
        "unit": unit,
        "price_per_unit": price_per_unit,
        "location": location,
        "phone": phone,
        "status": status,
        "created": date.today().isoformat(),
    }
    data["listings"].append(record)
    save_data(data)
    return record


def list_listings() -> list[dict]:
    """Return all listings, newest first by id."""
    return sorted(load_data()["listings"], key=lambda r: r["id"], reverse=True)


def get_listing(listing_id: int) -> dict | None:
    """Return the listing with ``listing_id``, or ``None``."""
    return find_item(load_data()["listings"], listing_id)


def update_listing(listing_id: int, farmer: str | None = None, crop: str | None = None, variety: str | None = None, quantity: float | None = None, unit: str | None = None, price_per_unit: float | None = None, location: str | None = None, phone: str | None = None, status: str | None = None) -> tuple[dict, list[str]]:
    """Update a listing and return ``(record, changed)``.

    Raises :class:`MarketplaceError` when the listing is missing, nothing
    changes, or a value is invalid.
    """
    data = load_data()
    record = find_item(data["listings"], listing_id)
    if record is None:
        raise MarketplaceError(f"No listing with id {listing_id}.")
    changed: list[str] = []
    if farmer is not None:
        farmer = _req_str(farmer, "Farmer")
        record["farmer"] = farmer
        changed.append("Farmer")
    if crop is not None:
        crop = _req_str(crop, "Crop")
        record["crop"] = crop
        changed.append("Crop")
    if variety is not None:
        variety = _opt_str(variety)
        record["variety"] = variety
        changed.append("Variety")
    if quantity is not None:
        quantity = _to_float(quantity, "Quantity")
        record["quantity"] = quantity
        changed.append("Quantity")
    if unit is not None:
        unit = str(unit or "").strip()
        if unit not in ('kg', 'maund', 'ton', 'crate', 'dozen'):
            raise MarketplaceError(f"Invalid unit {unit!r}: "
                            f"expected one of kg, maund, ton, crate, dozen.")
        record["unit"] = unit
        changed.append("Unit")
    if price_per_unit is not None:
        price_per_unit = _to_float(price_per_unit, "Price / unit (PKR)")
        record["price_per_unit"] = price_per_unit
        changed.append("Price / unit (PKR)")
    if location is not None:
        location = _req_str(location, "Location")
        record["location"] = location
        changed.append("Location")
    if phone is not None:
        phone = _opt_str(phone)
        record["phone"] = phone
        changed.append("Phone")
    if status is not None:
        status = str(status or "").strip()
        if status not in ('available', 'sold', 'reserved'):
            raise MarketplaceError(f"Invalid status {status!r}: "
                            f"expected one of available, sold, reserved.")
        record["status"] = status
        changed.append("Status")
    if not changed:
        raise MarketplaceError("Nothing to change — pass at least one field to update.")
    save_data(data)
    return record, changed


def delete_listing(listing_id: int) -> dict:
    """Delete a listing and return it.

    Raises :class:`MarketplaceError` when the listing is missing.
    """
    data = load_data()
    record = find_item(data["listings"], listing_id)
    if record is None:
        raise MarketplaceError(f"No listing with id {listing_id}.")
    data["listings"].remove(record)
    save_data(data)
    return record



def search_listings(crop: str | None = None,
                    location: str | None = None) -> list[dict]:
    """Return listings matching ``crop`` and/or ``location`` (case-insensitive).

    Either filter may be omitted. Only available listings are returned
    when no filter is given? No — all matching listings are returned;
    buyers can see sold ones too, so nothing is hidden.
    """
    results = list_listings()
    if crop:
        needle = crop.strip().lower()
        results = [r for r in results if needle in r.get("crop", "").lower()]
    if location:
        needle = location.strip().lower()
        results = [r for r in results
                   if needle in r.get("location", "").lower()]
    return results


def dashboard_stats() -> dict:
    """Return ``{"listings", "available", "sold", "total_value"}``."""
    data = load_data()
    total_value = sum(float(r.get("quantity") or 0)
                      * float(r.get("price_per_unit") or 0)
                      for r in data["listings"]
                      if r.get("status") == "available")
    return {
        "listings": len(data["listings"]),
        "available": sum(1 for r in data["listings"] if r.get("status") == "available"),
        "sold": sum(1 for r in data["listings"] if r.get("status") == "sold"),
        "total_value": total_value,
    }



# ---------------------------------------------------------------------------
# Command-line wrappers (thin: arguments -> service -> printed output)
# ---------------------------------------------------------------------------

def cmd_add_listing(args: argparse.Namespace) -> int:
    """Add a listing from parsed CLI arguments."""
    try:
        record = add_listing(farmer=args.farmer, crop=args.crop, variety=args.variety, quantity=args.quantity, unit=args.unit, price_per_unit=args.price_per_unit, location=args.location, phone=args.phone, status=args.status)
    except MarketplaceError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(f"Added Listing [#{record['id']}] {record.get('crop') or ''}")
    return 0


def cmd_list_listings(args: argparse.Namespace) -> int:
    """List listings from parsed CLI arguments."""
    records = list_listings()
    if not records:
        print("No listings found.")
        return 0
    for record in records:
        print(format_listing(record))
    return 0


def cmd_delete_listing(args: argparse.Namespace) -> int:
    """Delete a listing from parsed CLI arguments."""
    try:
        record = delete_listing(args.id)
    except MarketplaceError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(f"Deleted Listing [#{record['id']}].")
    return 0


def cmd_edit_listing(args: argparse.Namespace) -> int:
    """Edit a listing from parsed CLI arguments."""
    try:
        record, changed = update_listing(args.id, farmer=args.farmer, crop=args.crop, variety=args.variety, quantity=args.quantity, unit=args.unit, price_per_unit=args.price_per_unit, location=args.location, phone=args.phone, status=args.status)
    except MarketplaceError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(f"Updated Listing [#{record['id']}]: {', '.join(changed)}.")
    return 0


def format_listing(record: dict) -> str:
    """Render one listing as a line for the command line."""
    return f"[{record['id']}] Farmer: {record.get('farmer') or '-'} | Crop: {record.get('crop') or '-'} | Variety: {record.get('variety') or '-'} | Quantity: {record.get('quantity') or '-'} | Unit: {record.get('unit') or '-'} | Price / unit (PKR): {record.get('price_per_unit') or '-'} | Location: {record.get('location') or '-'} | Phone: {record.get('phone') or '-'} | Status: {record.get('status') or '-'}"



def build_parser() -> argparse.ArgumentParser:
    """Build the command-line argument parser."""
    parser = argparse.ArgumentParser(
        prog="agricultural_marketplace.py",
        description="Agricultural Marketplace — Connect farmers with buyers through crop listings and product information.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_add = sub.add_parser("add-listing", help="Add a new listing.")
    p_add.add_argument("--farmer", required=True, help="Farmer.")
    p_add.add_argument("--crop", required=True, help="Crop.")
    p_add.add_argument("--variety", default="", help="Variety.")
    p_add.add_argument("--quantity", type=float, required=True, help="Quantity.")
    p_add.add_argument("--unit", choices=['kg', 'maund', 'ton', 'crate', 'dozen'], default='kg', help="Unit.")
    p_add.add_argument("--price_per_unit", type=float, required=True, help="Price / unit (PKR).")
    p_add.add_argument("--location", required=True, help="Location.")
    p_add.add_argument("--phone", default="", help="Phone.")
    p_add.add_argument("--status", choices=['available', 'sold', 'reserved'], default='available', help="Status.")
    p_add.set_defaults(func=cmd_add_listing)

    p_list = sub.add_parser("list-listings", help="List listings.")
    p_list.set_defaults(func=cmd_list_listings)

    p_del = sub.add_parser("delete-listing", help="Delete a listing.")
    p_del.add_argument("id", type=int, help="Record id.")
    p_del.set_defaults(func=cmd_delete_listing)

    p_edit = sub.add_parser("edit-listing", help="Edit a listing.")
    p_edit.add_argument("id", type=int, help="Record id.")
    p_edit.add_argument("--farmer", help="New farmer.")
    p_edit.add_argument("--crop", help="New crop.")
    p_edit.add_argument("--variety", help="New variety.")
    p_edit.add_argument("--quantity", type=float, help="New quantity.")
    p_edit.add_argument("--unit", choices=['kg', 'maund', 'ton', 'crate', 'dozen'], help="New unit.")
    p_edit.add_argument("--price_per_unit", type=float, help="New price / unit (pkr).")
    p_edit.add_argument("--location", help="New location.")
    p_edit.add_argument("--phone", help="New phone.")
    p_edit.add_argument("--status", choices=['available', 'sold', 'reserved'], help="New status.")
    p_edit.set_defaults(func=cmd_edit_listing)


    return parser


def main(argv: list[str] | None = None) -> int:
    """Entry point for the command-line app."""
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
