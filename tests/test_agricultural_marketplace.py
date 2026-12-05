"""Agricultural Marketplace — unit tests for the service layer (agricultural_marketplace.py).

Run from the project folder with:

    pip install -r requirements-dev.txt
    pytest

Tests use a temporary data file (``agricultural_marketplace.DATA_FILE`` is pointed at
``tmp_path``), so they never touch the real data file.
"""

from __future__ import annotations

import json

import pytest

import agricultural_marketplace


@pytest.fixture(autouse=True)
def isolated_data_file(tmp_path, monkeypatch):
    """Point the service at a fresh temporary data file per test."""
    monkeypatch.setattr(agricultural_marketplace, "DATA_FILE", str(tmp_path / "marketplace.json"))


def test_add_listing_happy_path():
    """Adding a listing stores it with an id."""
    record = agricultural_marketplace.add_listing(farmer="Ahmed Raza", crop="Wheat", variety="Galaxy-2013", quantity=100.0, unit="maund", price_per_unit=4200.0, location="Chakwal", phone="03001234567", status="available")
    assert record["id"] == 1
    assert len(agricultural_marketplace.list_listings()) == 1


def test_add_listing_rejects_bad_input():
    """Invalid listing input is refused with a clear error."""
    with pytest.raises(agricultural_marketplace.MarketplaceError):
        agricultural_marketplace.add_listing(farmer="Ahmed Raza", crop="", quantity=100.0, unit="maund", price_per_unit=4200.0, location="Chakwal", status="available")


def test_delete_listing_removes_and_missing_raises():
    """Deleting removes the listing; a missing id is an error."""
    agricultural_marketplace.add_listing(farmer="Ahmed Raza", crop="Wheat", variety="Galaxy-2013", quantity=100.0, unit="maund", price_per_unit=4200.0, location="Chakwal", phone="03001234567", status="available")
    deleted = agricultural_marketplace.delete_listing(1)
    assert deleted["id"] == 1
    assert agricultural_marketplace.list_listings() == []
    with pytest.raises(agricultural_marketplace.MarketplaceError, match="No listing with id 9"):
        agricultural_marketplace.delete_listing(9)


def test_update_listing_changes_fields():
    """Updating changes the given fields and reports them."""
    agricultural_marketplace.add_listing(farmer="Ahmed Raza", crop="Wheat", variety="Galaxy-2013", quantity=100.0, unit="maund", price_per_unit=4200.0, location="Chakwal", phone="03001234567", status="available")
    record, changed = agricultural_marketplace.update_listing(1, price_per_unit=4300.0)
    assert changed
    assert agricultural_marketplace.get_listing(1)['id'] == 1


def test_update_listing_nothing_to_change_raises():
    """Updating with no fields is an error, not a silent no-op."""
    agricultural_marketplace.add_listing(farmer="Ahmed Raza", crop="Wheat", variety="Galaxy-2013", quantity=100.0, unit="maund", price_per_unit=4200.0, location="Chakwal", phone="03001234567", status="available")
    with pytest.raises(agricultural_marketplace.MarketplaceError, match="Nothing to change"):
        agricultural_marketplace.update_listing(1)


def test_get_listing_missing_returns_none():
    """Looking up a missing listing returns None."""
    assert agricultural_marketplace.get_listing(99) is None



def test_search_listings_filters_by_crop_and_location():
    """Search matches crop and location case-insensitively."""
    agricultural_marketplace.add_listing(farmer="A", crop="Wheat", quantity=10.0, unit="maund", price_per_unit=4200.0, location="Chakwal", status="available")
    agricultural_marketplace.add_listing(farmer="B", crop="Rice", quantity=5.0, unit="maund", price_per_unit=6000.0, location="Lahore", status="available")
    assert len(agricultural_marketplace.search_listings(crop="wheat")) == 1
    assert len(agricultural_marketplace.search_listings(location="lahore")) == 1
    assert len(agricultural_marketplace.search_listings(crop="wheat", location="lahore")) == 0
    assert len(agricultural_marketplace.search_listings()) == 2



def test_load_data_survives_corrupted_file(tmp_path, monkeypatch):
    """A corrupted data file starts empty instead of crashing."""
    bad_file = tmp_path / "marketplace.json"
    bad_file.write_text("{not json", encoding="utf-8")
    monkeypatch.setattr(agricultural_marketplace, "DATA_FILE", str(bad_file))
    assert agricultural_marketplace.load_data() == {} or all(v == [] for v in agricultural_marketplace.load_data().values())


def test_save_and_load_round_trip():
    """Saved records load back exactly."""
    agricultural_marketplace.add_listing(farmer="Ahmed Raza", crop="Wheat", variety="Galaxy-2013", quantity=100.0, unit="maund", price_per_unit=4200.0, location="Chakwal", phone="03001234567", status="available")
    stored = json.loads(open(agricultural_marketplace.DATA_FILE, encoding='utf-8').read())
    assert len(stored['listings']) == 1
    assert agricultural_marketplace.load_data()['listings'][0]['id'] == 1
