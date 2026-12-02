
import sqlite3

from config import DB_PATH


def normalize_qualification(value):
    """Treat common names for the same qualification consistently."""
    normalized = value.strip().casefold().replace("’", "'")
    aliases = {
        "bachelor": "bachelor", "bachelors": "bachelor",
        "bachelor's": "bachelor", "bachelor degree": "bachelor",
        "bachelor's degree": "bachelor",
        "master": "master", "masters": "master", "master's": "master",
        "master degree": "master", "master's degree": "master",
    }
    return aliases.get(normalized, normalized)


def check_eligibility(student_id, opportunity_id,
                      db_path=DB_PATH):

    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row

    try:
        student = connection.execute("""
            SELECT * FROM students WHERE id = ?
        """, (student_id,)).fetchone()

        opportunity = connection.execute("""
            SELECT * FROM opportunities WHERE id = ?
        """, (opportunity_id,)).fetchone()

        if student is None:
            raise ValueError("Student not found.")

        if opportunity is None:
            raise ValueError("Opportunity not found.")

        requirements = connection.execute("""
            SELECT * FROM opportunity_requirements
            WHERE opportunity_id = ?
        """, (opportunity_id,)).fetchone()

        if requirements is None:
            return {
                "status": "Manual verification required",
                "reasons": [
                    "Structured eligibility requirements "
                    "have not been entered."
                ]
            }

        reasons = []

        student_percentage = (
            student["grade_value"] /
            student["grade_scale"]
        ) * 100

        minimum = requirements["minimum_percentage"]

        if minimum is not None and student_percentage < minimum:
            reasons.append(
                f"Your percentage is {student_percentage:.2f}%, "
                f"but the minimum required is {minimum}%."
            )

        required_qualification = requirements[
            "required_qualification"
        ]

        if (
            required_qualification and
            normalize_qualification(required_qualification)
            != normalize_qualification(student["highest_qualification"])
        ):
            reasons.append(
                "Your qualification does not match "
                "the required qualification."
            )

        required_subject = requirements["required_subject"]

        if (
            required_subject and
            required_subject.casefold()
            not in student["field_of_study"].casefold()
        ):
            reasons.append(
                "Your field of study does not match "
                "the required subject."
            )

        accepted_nationalities = connection.execute("""
            SELECT nationality
            FROM opportunity_nationalities
            WHERE opportunity_id = ?
        """, (opportunity_id,)).fetchall()

        accepted = [
            row["nationality"].casefold()
            for row in accepted_nationalities
        ]

        if accepted and student["nationality"].casefold() not in accepted:
            reasons.append(
                "Your nationality is not in the listed "
                "accepted nationalities."
            )

        if reasons:
            return {
                "status": "Not eligible based on entered criteria",
                "reasons": reasons
            }

        return {
            "status": "Meets the entered criteria",
            "reasons": [
                "No mismatch was found in the structured "
                "requirements. Check the official listing "
                "before applying."
            ]
        }

    finally:
        connection.close()
def save_opportunity_requirements(
    opportunity_id,
    minimum_percentage=None,
    required_qualification=None,
    required_subject=None,
    accepted_nationalities=None,
    db_path=DB_PATH
):
    conn = sqlite3.connect(db_path)

    try:
        conn.execute("PRAGMA foreign_keys = ON")

        conn.execute("""
            INSERT INTO opportunity_requirements (
                opportunity_id,
                minimum_percentage,
                required_qualification,
                required_subject
            )
            VALUES (?, ?, ?, ?)
            ON CONFLICT(opportunity_id) DO UPDATE SET
                minimum_percentage = excluded.minimum_percentage,
                required_qualification = excluded.required_qualification,
                required_subject = excluded.required_subject
        """, (
            opportunity_id,
            minimum_percentage,
            required_qualification,
            required_subject
        ))

        conn.execute("""
            DELETE FROM opportunity_nationalities
            WHERE opportunity_id = ?
        """, (opportunity_id,))

        if accepted_nationalities:
            for nationality in accepted_nationalities:
                nationality = nationality.strip()

                if nationality:
                    conn.execute("""
                        INSERT INTO opportunity_nationalities
                        (opportunity_id, nationality)
                        VALUES (?, ?)
                    """, (opportunity_id, nationality))

        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()