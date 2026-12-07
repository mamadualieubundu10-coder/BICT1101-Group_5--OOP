"""Small web server for the Feed Salone landing page.

It connects the web page (web/index.html) to PostgreSQL by reusing
database.py, so the web page and the PyQt6 app share the same data.

Install:  pip install flask
Run:      python server.py
Open:     http://127.0.0.1:5000   (do not double-click index.html)

For local demos only: there is no login, so do not put it on the internet.
"""
import os
from datetime import date, datetime
from decimal import Decimal

from flask import Flask, jsonify, request, send_from_directory

import database
import web_auth
from models.farmer import Farmer

WEB_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web")
app = Flask(__name__, static_folder=WEB_DIR, static_url_path="")
web_auth.install(app)  # login, roles and the admin API


# ---------------------------- helpers ----------------------------
def clean(value):
    """Make database values safe for JSON."""
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    return value


def clean_rows(rows):
    return [{key: clean(val) for key, val in row.items()} for row in rows]


def fail(message, code=400):
    return jsonify({"error": message}), code


def read_json():
    return request.get_json(silent=True) or {}


def valid_date(text):
    try:
        date.fromisoformat(str(text))
        return True
    except ValueError:
        return False


def read_yield(data):
    """Return the yield as a positive float, or None if it is not valid."""
    try:
        value = float(data.get("yield_kg"))
    except (TypeError, ValueError):
        return None
    return value if value > 0 else None


# ---------------------------- pages ----------------------------
@app.get("/")
def home():
    return send_from_directory(WEB_DIR, "index.html")


# ---------------------------- stats ----------------------------
@app.get("/api/stats")
def stats():
    farmers = database.get_all_farmers()
    crops = database.get_all_crops()
    harvests = database.get_all_harvests()
    return jsonify({
        "farmers": len(farmers),
        "districts": len({f["district"] for f in farmers}),
        "total_kg": round(sum(float(h["yield_kg"]) for h in harvests), 2),
        "crop_types": len({c["crop_type"] for c in crops}),
        "harvest_records": len(harvests),
    })


# ---------------------------- farmers ----------------------------
@app.get("/api/farmers")
def list_farmers():
    return jsonify(clean_rows(database.get_farmer_summary()))


@app.post("/api/farmers")
def create_farmer():
    data = read_json()
    name = str(data.get("name", "")).strip()
    district = str(data.get("district", "")).strip()
    crop = str(data.get("crop", "")).strip()
    planting = data.get("planting_date") or date.today().isoformat()
    if not name or not district:
        return fail("Name and district are required.")
    if crop and not valid_date(planting):
        return fail("Planting date must look like 2026-06-01.")
    try:  # the Farmer model checks the phone number
        farmer = Farmer(name, district, data.get("phone", ""))
    except ValueError as error:
        return fail(str(error))

    farmer_id = database.add_farmer(farmer.name, farmer.district, farmer.phone)
    if farmer_id is None:
        return fail("Could not save the farmer. The phone number may already "
                    "be registered.")
    if crop and database.add_crop(farmer_id, crop, planting) is None:
        return fail("Farmer saved, but the crop could not be saved.", 500)
    return jsonify({"id": farmer_id}), 201


@app.put("/api/farmers/<int:farmer_id>")
def change_farmer(farmer_id):
    data = read_json()
    name = str(data.get("name", "")).strip()
    district = str(data.get("district", "")).strip()
    if not name or not district:
        return fail("Name and district are required.")
    try:
        farmer = Farmer(name, district, data.get("phone", ""))
    except ValueError as error:
        return fail(str(error))
    if not database.update_farmer(farmer_id, farmer.name, farmer.district,
                                  farmer.phone):
        return fail("Farmer not found, or that phone number is already used.")
    return jsonify({"ok": True})


@app.delete("/api/farmers/<int:farmer_id>")
def remove_farmer(farmer_id):
    if not database.delete_farmer(farmer_id):
        return fail("Farmer not found.", 404)
    return jsonify({"ok": True})


# ---------------------------- crops ----------------------------
@app.get("/api/crops")
def list_crops():
    return jsonify(clean_rows(database.get_all_crops()))


# ---------------------------- harvests ----------------------------
@app.get("/api/harvests")
def list_harvests():
    return jsonify(clean_rows(database.get_all_harvests()))


@app.post("/api/harvests")
def create_harvest():
    data = read_json()
    yield_kg = read_yield(data)
    if yield_kg is None:
        return fail("Yield must be a number above zero.")
    if not valid_date(data.get("harvest_date")):
        return fail("Harvest date must look like 2026-11-15.")
    try:
        crop_id = int(data.get("crop_id"))
    except (TypeError, ValueError):
        return fail("Please choose a crop.")
    new_id = database.add_harvest(crop_id, yield_kg, data["harvest_date"])
    if new_id is None:
        return fail("Could not save the harvest. Check that the crop exists.")
    return jsonify({"id": new_id}), 201


@app.put("/api/harvests/<int:harvest_id>")
def change_harvest(harvest_id):
    data = read_json()
    yield_kg = read_yield(data)
    if yield_kg is None:
        return fail("Yield must be a number above zero.")
    if not valid_date(data.get("harvest_date")):
        return fail("Harvest date must look like 2026-11-15.")
    if not database.update_harvest(harvest_id, yield_kg, data["harvest_date"]):
        return fail("Harvest not found.", 404)
    return jsonify({"ok": True})


@app.delete("/api/harvests/<int:harvest_id>")
def remove_harvest(harvest_id):
    if not database.delete_harvest(harvest_id):
        return fail("Harvest not found.", 404)
    return jsonify({"ok": True})


if __name__ == "__main__":
    print("Feed Salone web server: open http://127.0.0.1:5000")
    app.run(host="127.0.0.1", port=5000, debug=False)
