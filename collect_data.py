import json
import sqlite3
from pathlib import Path

from database import (
    create_tables, get_connection,
    validate_institution, validate_opportunity,
)

FOLDER = Path(__file__).parent
DB_PATH = FOLDER / "demo_opportunities.db"
DATA_PATH = FOLDER / "data" / "opportunities.json"
FIELDS = (
    "title", "subject", "degree", "funding", "description",
    "eligibility", "deadline", "official_url",
)


def load_data(data_path):
    with open(data_path, encoding="utf-8") as file:
        records = json.load(file)
    if not isinstance(records, list) or not records:
        raise ValueError("Dataset must be a nonempty list of opportunities.")
    seen = set()
    for record in records:
        if not isinstance(record, dict):
            raise ValueError("Each opportunity must be an object.")
        required = ("institution", "country", "website") + FIELDS
        if any(field not in record for field in required):
            raise ValueError("An opportunity is missing required fields.")
        validate_institution(record["institution"], record["country"], record["website"])
        validate_opportunity(*(record[field] for field in FIELDS))
        if record.get("data_type") != "fictional_demo":
            raise ValueError("This demo importer requires data_type: fictional_demo.")
        if not record["title"].startswith("DEMO: "):
            raise ValueError("Fictional opportunity titles must start with DEMO: .")
        key = record["official_url"].rstrip("/")
        if key in seen:
            raise ValueError("Duplicate opportunity URL in JSON dataset.")
        seen.add(key)
    return records


def collect_data(data_path=DATA_PATH, db_path=DB_PATH):
    records = load_data(data_path)
    create_tables(db_path)
    connection = get_connection(db_path)
    added = 0
    updated = 0
    try:
        for record in records:
            connection.execute("""
                INSERT INTO institutions (name, country, website)
                VALUES (?, ?, ?)
                ON CONFLICT(name, country)
                DO UPDATE SET website = excluded.website
            """, (record["institution"], record["country"], record["website"]))
            institution_id = connection.execute("""
                SELECT id FROM institutions WHERE name = ? AND country = ?
            """, (record["institution"], record["country"])).fetchone()["id"]
            existing = connection.execute("""
                SELECT id FROM opportunities WHERE RTRIM(official_url, '/') = ?
            """, (record["official_url"].rstrip("/"),)).fetchone()
            values = (institution_id,) + tuple(record[field] for field in FIELDS)
            if existing:
                connection.execute("""
                    UPDATE opportunities SET institution_id=?, title=?, subject=?,
                    degree=?, funding=?, description=?, eligibility=?, deadline=?,
                    official_url=? WHERE id=?
                """, values + (existing["id"],))
                updated += 1
            else:
                connection.execute("""
                    INSERT INTO opportunities (institution_id, title, subject,
                    degree, funding, description, eligibility, deadline, official_url)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, values)
                added += 1
        connection.commit()
    except sqlite3.Error:
        connection.rollback()
        raise
    finally:
        connection.close()
    return added, updated


if __name__ == "__main__":
    try:
        added, updated = collect_data()
        print(f"Added: {added}; Updated: {updated}")
        print("Fictional classroom demo data only.")
        print("Database:", DB_PATH)
    except (OSError, ValueError, sqlite3.Error) as error:
        print("Import failed:", error)
        raise SystemExit(1)
