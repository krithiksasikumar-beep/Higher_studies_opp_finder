import sqlite3 as sq
from datetime import date
from urllib.parse import urlparse
def get_connection(db_path):
    connection=sq.connect(db_path)
    connection.row_factory = sq.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection

def create_tables(db_path):
    connection = get_connection(db_path)

    try:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS institutions (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                country TEXT NOT NULL,
                website TEXT NOT NULL,
                UNIQUE(name, country)
            )
        """)
        connection.execute("""
            CREATE TABLE IF NOT EXISTS opportunities (
                id INTEGER PRIMARY KEY,
                institution_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                subject TEXT NOT NULL,
                degree TEXT NOT NULL,
                funding TEXT NOT NULL,
                description TEXT NOT NULL,
                eligibility TEXT NOT NULL,
                deadline TEXT,
                official_url TEXT NOT NULL,
                FOREIGN KEY (institution_id) REFERENCES institutions(id)
            )
        """)

        connection.commit()

    except sq.Error:
        connection.rollback()
        raise

    finally:
        connection.close()


def validate_institution(name, country, website):
    for value in (name, country, website):
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Institution fields cannot be empty.")

    url = urlparse(website)
    if url.scheme not in ("http", "https") or not url.netloc:
        raise ValueError("Enter a valid institution website URL.")
def add_institution(db_path, name, country, website):
    validate_institution(name, country, website)
    connection = get_connection(db_path)

    try:
        cursor = connection.execute("""
            INSERT INTO institutions (name, country, website)
            VALUES (?, ?, ?)
        """, (name, country, website))

        connection.commit()
        return cursor.lastrowid

    except sq.IntegrityError:
        connection.rollback()
        raise ValueError(
            "Institution could not be added. Check required fields "
            "and whether the name and country already exist."
        )

    except sq.Error:
        connection.rollback()
        raise

    finally:
        connection.close()
def validate_opportunity(title, subject, degree, funding,
                         description, eligibility, deadline,
                         official_url):
    required = (title, subject, degree, funding,
                description, eligibility, official_url)

    for value in required:
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Opportunity fields cannot be empty.")

    url = urlparse(official_url)
    if url.scheme not in ("http", "https") or not url.netloc:
        raise ValueError("Enter a valid opportunity website URL.")

    if deadline is not None and deadline != "":
        if not isinstance(deadline, str):
            raise ValueError("Deadline must be YYYY-MM-DD or None.")
        try:
            parsed_date = date.fromisoformat(deadline)
        except ValueError:
            raise ValueError("Deadline must be a valid date: YYYY-MM-DD.")
        if parsed_date.isoformat() != deadline:
            raise ValueError("Deadline must use YYYY-MM-DD.")


def add_opportunity(db_path, institution_id, title, subject,
                    degree, funding, description, eligibility,
                    deadline, official_url):
    validate_opportunity(
        title, subject, degree, funding,
        description, eligibility, deadline, official_url
    )
    connection = get_connection(db_path)

    try:
        cursor = connection.execute("""
            INSERT INTO opportunities (
                institution_id, title, subject, degree, funding,
                description, eligibility, deadline, official_url
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            institution_id, title, subject, degree, funding,
            description, eligibility, deadline, official_url
        ))

        opportunity_id = cursor.lastrowid
        connection.commit()

        return opportunity_id

    except sq.Error:
        connection.rollback()
        raise

    finally:
        connection.close()


def get_institutions(db_path):
    connection = get_connection(db_path)

    try:
        rows = connection.execute("""
            SELECT * FROM institutions
            ORDER BY name
        """).fetchall()
        return rows

    finally:
        connection.close()


def get_opportunity(db_path, opportunity_id):
    connection = get_connection(db_path)

    try:
        row = connection.execute("""
            SELECT opportunities.*,
                   institutions.name AS institution_name,
                   institutions.country
            FROM opportunities
            JOIN institutions
            ON opportunities.institution_id = institutions.id
            WHERE opportunities.id = ?
        """, (opportunity_id,)).fetchone()

        return row

    finally:
        connection.close()


def search_opportunities(db_path, keyword="", country="",
                         subject="", degree="", funding=""):
    connection = get_connection(db_path)

    try:
        pattern = f"%{keyword}%"

        rows = connection.execute("""
            SELECT opportunities.*,
                   institutions.name AS institution_name,
                   institutions.country
            FROM opportunities
            JOIN institutions
            ON opportunities.institution_id = institutions.id
            WHERE (
                opportunities.title LIKE ?
                OR opportunities.subject LIKE ?
                OR institutions.name LIKE ?
            )
            AND (? = '' OR institutions.country = ? COLLATE NOCASE)
            AND (? = '' OR opportunities.subject = ? COLLATE NOCASE)
            AND (? = '' OR opportunities.degree = ? COLLATE NOCASE)
            AND (? = '' OR opportunities.funding = ? COLLATE NOCASE)
        """, (
            pattern, pattern, pattern,
            country, country,
            subject, subject,
            degree, degree,
            funding, funding
        )).fetchall()

        return rows

    finally:
        connection.close()


def delete_opportunity(db_path, opportunity_id):
    connection = get_connection(db_path)

    try:
        cursor = connection.execute("""
            DELETE FROM opportunities
            WHERE id = ?
        """, (opportunity_id,))

        deleted = cursor.rowcount
        connection.commit()

        return deleted

    except sq.Error:
        connection.rollback()
        raise

    finally:
        connection.close()


def update_opportunity(db_path, opportunity_id, title, subject,
                       degree, funding, description, eligibility,
                       deadline, official_url):
    validate_opportunity(
        title, subject, degree, funding,
        description, eligibility, deadline, official_url
    )
    connection = get_connection(db_path)

    try:
        cursor = connection.execute("""
            UPDATE opportunities
            SET title = ?, subject = ?, degree = ?, funding = ?,
                description = ?, eligibility = ?, deadline = ?,
                official_url = ?
            WHERE id = ?
        """, (
            title, subject, degree, funding,
            description, eligibility, deadline,
            official_url, opportunity_id
        ))

        updated = cursor.rowcount
        connection.commit()

        return updated

    except sq.Error:
        connection.rollback()
        raise

    finally:
        connection.close()

def create_student_tables(db_path):
    connection = get_connection(db_path)

    try:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                nationality TEXT NOT NULL,
                highest_qualification TEXT NOT NULL,
                field_of_study TEXT NOT NULL,
                grade_value REAL NOT NULL,
                grade_scale REAL NOT NULL,
                graduation_year INTEGER,
                CHECK (grade_value >= 0),
                CHECK (grade_scale > 0),
                CHECK (grade_value <= grade_scale)
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS student_preferences (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL,
                preference_type TEXT NOT NULL
                    CHECK (preference_type IN
                    ('country', 'subject', 'degree', 'funding')),
                preference_value TEXT NOT NULL,
                FOREIGN KEY (student_id)
                    REFERENCES students(id) ON DELETE CASCADE,
                UNIQUE(student_id, preference_type, preference_value)
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS opportunity_requirements (
                opportunity_id INTEGER PRIMARY KEY,
                minimum_percentage REAL,
                required_qualification TEXT,
                required_subject TEXT,
                FOREIGN KEY (opportunity_id)
                    REFERENCES opportunities(id) ON DELETE CASCADE,
                CHECK (
                    minimum_percentage IS NULL OR
                    (minimum_percentage >= 0 AND
                     minimum_percentage <= 100)
                )
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS opportunity_nationalities (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                opportunity_id INTEGER NOT NULL,
                nationality TEXT NOT NULL,
                FOREIGN KEY (opportunity_id)
                    REFERENCES opportunities(id) ON DELETE CASCADE,
                UNIQUE(opportunity_id, nationality)
            )
        """)

        connection.commit()

    except sq.Error:
        connection.rollback()
        raise

    finally:
        connection.close()


if __name__ == "__main__":
    from config import DB_PATH
    create_tables(DB_PATH)
    create_student_tables(DB_PATH)
    print("Database tables ready!")
    print("Database:", DB_PATH)
