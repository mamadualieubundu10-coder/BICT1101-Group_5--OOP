"""Database layer for the Feed Salone Crop Yield System (PostgreSQL + psycopg2).

Install the driver in PyCharm's terminal:  pip install psycopg2-binary
Set your own password below (or in the DB_PASSWORD environment variable).
Do not upload your real password to GitHub.
"""
import os

import psycopg2
from psycopg2 import errors
from psycopg2.extras import RealDictCursor

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": os.getenv("DB_PORT", "5432"),
    "dbname": os.getenv("DB_NAME", "feed_salone"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", "123456789"),
}


def connect():
    """Open a connection to PostgreSQL. Returns the connection or None."""
    try:
        return psycopg2.connect(**DB_CONFIG)
    except psycopg2.Error as e:
        print(f"[DB] Could not connect: {e}")
        return None


def _execute(query, params=None, fetch=False):
    """Run one query safely.

    fetch=True  -> returns a list of dict rows
    fetch=False -> returns the number of rows changed
    Returns None if something went wrong.
    """
    conn = connect()
    if conn is None:
        return None
    try:
        with conn:  # commits on success, rolls back on error
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(query, params)
                return cur.fetchall() if fetch else cur.rowcount
    except errors.UniqueViolation:
        print("[DB] That phone number is already registered.")
    except errors.ForeignKeyViolation:
        print("[DB] That farmer or crop id does not exist.")
    except errors.CheckViolation:
        print("[DB] A value is not allowed (yield must be above zero).")
    except psycopg2.Error as e:
        print(f"[DB] Database error: {e}")
    finally:
        conn.close()
    return None


def create_tables():
    """Create the three tables if they do not exist yet."""
    queries = [
        """CREATE TABLE IF NOT EXISTS farmers (
               id SERIAL PRIMARY KEY,
               name VARCHAR(100) NOT NULL,
               district VARCHAR(50) NOT NULL,
               phone VARCHAR(15) NOT NULL UNIQUE)""",
        """CREATE TABLE IF NOT EXISTS crops (
               id SERIAL PRIMARY KEY,
               farmer_id INTEGER NOT NULL
                   REFERENCES farmers(id) ON DELETE CASCADE,
               crop_type VARCHAR(50) NOT NULL,
               planting_date DATE NOT NULL)""",
        """CREATE TABLE IF NOT EXISTS harvests (
               id SERIAL PRIMARY KEY,
               crop_id INTEGER NOT NULL
                   REFERENCES crops(id) ON DELETE CASCADE,
               yield_kg NUMERIC(10,2) NOT NULL CHECK (yield_kg > 0),
               harvest_date DATE NOT NULL)""",
    ]
    for q in queries:
        if _execute(q) is None:
            print("[DB] Table creation failed.")
            return False
    print("[DB] Tables are ready.")
    return True


# ---------------------------- Farmers ----------------------------
def add_farmer(name, district, phone):
    """Insert a farmer. Returns the new farmer id, or None on failure."""
    rows = _execute(
        "INSERT INTO farmers (name, district, phone) "
        "VALUES (%s, %s, %s) RETURNING id",
        (name, district, phone), fetch=True)
    return rows[0]["id"] if rows else None


def get_all_farmers():
    """Return all farmers as a list of dicts (empty list on failure)."""
    rows = _execute(
        "SELECT id, name, district, phone FROM farmers ORDER BY id",
        fetch=True)
    return rows if rows is not None else []


def update_farmer(farmer_id, name, district, phone):
    """Update a farmer. Returns True if a row was changed."""
    changed = _execute(
        "UPDATE farmers SET name = %s, district = %s, phone = %s "
        "WHERE id = %s",
        (name, district, phone, farmer_id))
    return bool(changed)


def delete_farmer(farmer_id):
    """Delete a farmer (their crops and harvests are deleted too)."""
    changed = _execute("DELETE FROM farmers WHERE id = %s", (farmer_id,))
    return bool(changed)


# ---------------------------- Harvests ----------------------------
def add_harvest(crop_id, yield_kg, harvest_date):
    """Insert a harvest (date as 'YYYY-MM-DD'). Returns new id or None."""
    rows = _execute(
        "INSERT INTO harvests (crop_id, yield_kg, harvest_date) "
        "VALUES (%s, %s, %s) RETURNING id",
        (crop_id, yield_kg, harvest_date), fetch=True)
    return rows[0]["id"] if rows else None


def get_all_harvests():
    """Return all harvests with farmer and crop details."""
    rows = _execute(
        """SELECT h.id, f.name AS farmer, f.district, c.crop_type,
                  h.crop_id, h.yield_kg, h.harvest_date
           FROM harvests h
           JOIN crops c   ON c.id = h.crop_id
           JOIN farmers f ON f.id = c.farmer_id
           ORDER BY h.harvest_date DESC, h.id DESC""",
        fetch=True)
    return rows if rows is not None else []


# ------------- Crops and harvest edits (needed by the GUI) -------------
def add_crop(farmer_id, crop_type, planting_date):
    """Insert a crop for a farmer (date as 'YYYY-MM-DD'). Returns id or None."""
    rows = _execute(
        "INSERT INTO crops (farmer_id, crop_type, planting_date) "
        "VALUES (%s, %s, %s) RETURNING id",
        (farmer_id, crop_type, planting_date), fetch=True)
    return rows[0]["id"] if rows else None


def get_all_crops():
    """Return all crops with the farmer's name and district."""
    rows = _execute(
        """SELECT c.id, f.name AS farmer, f.district, c.crop_type,
                  c.planting_date
           FROM crops c
           JOIN farmers f ON f.id = c.farmer_id
           ORDER BY f.name, c.id""",
        fetch=True)
    return rows if rows is not None else []


def update_harvest(harvest_id, yield_kg, harvest_date):
    """Change the yield and date of a harvest. Returns True if updated."""
    changed = _execute(
        "UPDATE harvests SET yield_kg = %s, harvest_date = %s WHERE id = %s",
        (yield_kg, harvest_date, harvest_id))
    return bool(changed)


def delete_harvest(harvest_id):
    """Delete one harvest record. Returns True if a row was removed."""
    changed = _execute("DELETE FROM harvests WHERE id = %s", (harvest_id,))
    return bool(changed)


# ------------- Summary used by the web page -------------
def get_farmer_summary():
    """Return each farmer with their crops (as text) and total harvest in kg."""
    rows = _execute(
        """SELECT f.id, f.name, f.district, f.phone,
                  COALESCE(string_agg(DISTINCT c.crop_type, ', '), '') AS crops,
                  COALESCE(SUM(h.yield_kg), 0) AS total_kg
           FROM farmers f
           LEFT JOIN crops c    ON c.farmer_id = f.id
           LEFT JOIN harvests h ON h.crop_id = c.id
           GROUP BY f.id, f.name, f.district, f.phone
           ORDER BY f.id""",
        fetch=True)
    return rows if rows is not None else []


if __name__ == "__main__":
    # Quick connection test: run this file directly in PyCharm.
    if create_tables():
        print("Farmers in database:", len(get_all_farmers()))
        print("Harvests in database:", len(get_all_harvests()))
