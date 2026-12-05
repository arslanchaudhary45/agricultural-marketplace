#!/usr/bin/env python3
"""Agricultural Marketplace — web UI (Flask).

Thin routes only: each handler parses and validates its HTTP input,
calls one service function from :mod:`agricultural_marketplace`, then renders a page or
redirects. All rules (validation, ids, sorting, statuses) live in
``agricultural_marketplace.py``; nothing about records is decided here.

Run it with:

    pip install -r requirements.txt
    python app.py

Then open http://127.0.0.1:5000 in your browser.
Set the PORT environment variable to use a different port.
The command-line app still works exactly as before: python3 agricultural_marketplace.py --help
"""

import os
import sys
from datetime import date

from flask import Flask, flash, redirect, render_template, request, url_for

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import agricultural_marketplace as service

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-key")

APP_NAME = "Agricultural Marketplace"
APP_TAGLINE = "Crop listings connecting farmers and buyers"


def parse_date_field(value: str | None) -> date | None:
    """Parse a ``YYYY-MM-DD`` form value; ``None`` when blank.

    Raises :class:`service.MarketplaceError` on a malformed date.
    """
    value = (value or "").strip()
    if not value:
        return None
    return service.parse_date(value)


def parse_number_field(value: str | None, label: str, kind: str = "float") -> float | int | None:
    """Parse a numeric form value; ``None`` when blank."""
    value = (value or "").strip()
    if not value:
        return None
    try:
        return float(value) if kind == "float" else int(value)
    except ValueError:
        raise service.MarketplaceError(f"{label} must be a number, got {value!r}.")


@app.context_processor
def inject_globals() -> dict:
    """Make the app name and tagline available to every template."""
    return {"app_name": APP_NAME, "app_tagline": APP_TAGLINE}


@app.route("/")
def index() -> str:
    """Dashboard: stat cards, forms and tables for every record type."""
    listings = service.list_listings()
    try:
        stats = service.dashboard_stats()
    except service.MarketplaceError as exc:
        flash(str(exc), "error")
        stats = {}
    return render_template("index.html", stats=stats, listings=listings)


@app.route("/add-listing", methods=["POST"])
def add_listing() -> str:
    """Add a listing from the dashboard form, then go back."""
    try:
        farmer = request.form.get("farmer", "")
        crop = request.form.get("crop", "")
        variety = request.form.get("variety", "")
        quantity = parse_number_field(request.form.get("quantity"), "Quantity", "float")
        unit = request.form.get("unit", "")
        price_per_unit = parse_number_field(request.form.get("price_per_unit"), "Price / unit (PKR)", "float")
        location = request.form.get("location", "")
        phone = request.form.get("phone", "")
        status = request.form.get("status", "")
        record = service.add_listing(farmer=farmer, crop=crop, variety=variety, quantity=quantity, unit=unit, price_per_unit=price_per_unit, location=location, phone=phone, status=status)
    except service.MarketplaceError as exc:
        flash(str(exc), "error")
        return redirect(url_for("index"))
    flash(f"Added listing [#{record['id']}].", "success")
    return redirect(url_for("index"))


@app.route("/delete-listing/<int:record_id>", methods=["POST"])
def delete_listing(record_id: int) -> str:
    """Delete a listing, then go back to the list."""
    try:
        record = service.delete_listing(record_id)
    except service.MarketplaceError as exc:
        flash(str(exc), "error")
        return redirect(url_for("index"))
    flash(f"Deleted listing [#{record['id']}].", "success")
    return redirect(url_for("index"))


@app.route("/edit-listing/<int:record_id>")
def edit_listing_form(record_id: int) -> str:
    """Show the edit form for one listing."""
    record = service.get_listing(record_id)
    if record is None:
        flash(f"No listing with id {record_id}.", "error")
        return redirect(url_for("index"))
    return render_template("edit_listing.html", record=record)


@app.route("/edit-listing/<int:record_id>", methods=["POST"])
def edit_listing(record_id: int) -> str:
    """Save an edited listing, then go back to the list."""
    current = service.get_listing(record_id)
    if current is None:
        flash(f"No listing with id {record_id}.", "error")
        return redirect(url_for("index"))
    try:
        farmer = request.form.get("farmer", "")
        crop = request.form.get("crop", "")
        variety = request.form.get("variety", "")
        quantity = parse_number_field(request.form.get("quantity"), "Quantity", "float")
        unit = request.form.get("unit", "")
        price_per_unit = parse_number_field(request.form.get("price_per_unit"), "Price / unit (PKR)", "float")
        location = request.form.get("location", "")
        phone = request.form.get("phone", "")
        status = request.form.get("status", "")
        record, changed = service.update_listing(record_id, farmer=farmer.strip() if farmer.strip() != (current.get("farmer") or '') else None, crop=crop.strip() if crop.strip() != (current.get("crop") or '') else None, variety=variety.strip() if variety.strip() != (current.get("variety") or '') else None, quantity=quantity if quantity != current.get("quantity") else None, unit=unit if unit != current.get("unit") else None, price_per_unit=price_per_unit if price_per_unit != current.get("price_per_unit") else None, location=location.strip() if location.strip() != (current.get("location") or '') else None, phone=phone.strip() if phone.strip() != (current.get("phone") or '') else None, status=status if status != current.get("status") else None)
    except service.MarketplaceError as exc:
        flash(str(exc), "error")
        return redirect(url_for("edit_listing_form", record_id=record_id))
    flash(f"Updated listing [#{record['id']}]: {', '.join(changed)}.", "success")
    return redirect(url_for("index"))



@app.route("/search")
def search() -> str:
    """Search listings by crop and/or location, shown on the dashboard."""
    query = request.args.get("q", "").strip() or None
    location = request.args.get("location", "").strip() or None
    listings = service.search_listings(query, location)
    try:
        stats = service.dashboard_stats()
    except service.MarketplaceError as exc:
        flash(str(exc), "error")
        stats = {}
    return render_template("index.html", stats=stats, listings=listings)


@app.route("/mark-sold/<int:record_id>", methods=["POST"])
def mark_sold(record_id: int) -> str:
    """Mark a listing sold, then go back to the list."""
    try:
        service.update_listing(record_id, status="sold")
    except service.MarketplaceError as exc:
        flash(str(exc), "error")
        return redirect(url_for("index"))
    flash(f"Marked listing [{record_id}] as sold.", "success")
    return redirect(url_for("index"))



if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="127.0.0.1", port=port)
