
import sqlite3

DB_PATH = "opportunities.db"


def get_recommendations(student_id, db_path=DB_PATH):
    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row

    try:
        student = connection.execute("""
            SELECT * FROM students WHERE id = ?
        """, (student_id,)).fetchone()

        if student is None:
            raise ValueError("Student not found.")

        preferences = connection.execute("""
            SELECT preference_type, preference_value
            FROM student_preferences
            WHERE student_id = ?
        """, (student_id,)).fetchall()

        preference_map = {}

        for row in preferences:
            preference_map.setdefault(
                row["preference_type"], []
            ).append(row["preference_value"].casefold())

        opportunities = connection.execute("""
            SELECT opportunities.*,
                   institutions.name AS institution_name,
                   institutions.country
            FROM opportunities
            JOIN institutions
            ON opportunities.institution_id = institutions.id
        """).fetchall()

        results = []

        for opportunity in opportunities:
            score = 0
            matched_preferences = []

            checks = {
                "country": opportunity["country"],
                "subject": opportunity["subject"],
                "degree": opportunity["degree"],
                "funding": opportunity["funding"]
            }

            for kind, opportunity_value in checks.items():
                wanted = preference_map.get(kind, [])

                if wanted and any(
                    value in opportunity_value.casefold()
                    for value in wanted
                ):
                    score += 1
                    matched_preferences.append(kind)

            # Only include matching opportunities when
            # the student has saved preferences.
            if not preference_map or score > 0:
                item = dict(opportunity)
                item["match_score"] = score
                item["matched_preferences"] = matched_preferences
                results.append(item)

        results.sort(
            key=lambda item: item["match_score"],
            reverse=True
        )

        return results

    finally:
        connection.close()
