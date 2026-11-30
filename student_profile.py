
import sqlite3


DB_PATH = "opportunities.db"


def validate_student(name, email, nationality, qualification,
                     subject, grade, grade_scale):
    required = [name, email, nationality, qualification, subject]

    if not all(isinstance(value, str) and value.strip()
               for value in required):
        raise ValueError("All student details are required.")

    if "@" not in email or "." not in email.split("@")[-1]:
        raise ValueError("Enter a valid email address.")

    try:
        grade = float(grade)
        grade_scale = float(grade_scale)
    except (ValueError, TypeError):
        raise ValueError("Grade and grade scale must be numbers.")

    if grade_scale <= 0 or grade < 0 or grade > grade_scale:
        raise ValueError("Enter a valid grade and grade scale.")

    return grade, grade_scale


def register_student(name, email, nationality, qualification,
                     subject, grade, grade_scale, graduation_year=None,
                     preferences=None, db_path=DB_PATH):

    grade, grade_scale = validate_student(
        name, email, nationality, qualification,
        subject, grade, grade_scale
    )

    connection = sqlite3.connect(db_path)

    try:
        cursor = connection.execute("""
            INSERT INTO students (
                full_name, email, nationality,
                highest_qualification, field_of_study,
                grade_value, grade_scale, graduation_year
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            name.strip(), email.strip().lower(),
            nationality.strip(), qualification.strip(),
            subject.strip(), grade, grade_scale,
            graduation_year
        ))

        student_id = cursor.lastrowid

        if preferences:
            for preference_type, values in preferences.items():
                if preference_type not in (
                    "country", "subject", "degree", "funding"
                ):
                    raise ValueError("Invalid preference type.")

                if isinstance(values, str):
                    values = values.split(",")

                for value in values:
                    if value and value.strip():
                        connection.execute("""
                            INSERT OR IGNORE INTO student_preferences (
                                student_id, preference_type,
                                preference_value
                            )
                            VALUES (?, ?, ?)
                        """, (
                            student_id, preference_type, value.strip()
                        ))

        connection.commit()
        return student_id

    except sqlite3.IntegrityError as error:
        connection.rollback()
        raise ValueError(
            "This email may already be registered."
        ) from error

    except (sqlite3.Error, ValueError):
        connection.rollback()
        raise

    finally:
        connection.close()


def get_student_profile(student_id, db_path=DB_PATH):
    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row

    try:
        student = connection.execute("""
            SELECT * FROM students WHERE id = ?
        """, (student_id,)).fetchone()

        if student is None:
            return None

        preferences = connection.execute("""
            SELECT preference_type, preference_value
            FROM student_preferences
            WHERE student_id = ?
            ORDER BY preference_type, preference_value
        """, (student_id,)).fetchall()

        profile = dict(student)
        profile["preferences"] = {}

        for preference in preferences:
            kind = preference["preference_type"]
            profile["preferences"].setdefault(kind, [])
            profile["preferences"][kind].append(
                preference["preference_value"]
            )

        return profile

    finally:
        connection.close()


def update_student_profile(student_id, name, nationality,
                           qualification, subject, grade,
                           grade_scale, graduation_year=None,
                           db_path=DB_PATH):

    grade, grade_scale = validate_student(
        name, "student@example.com", nationality,
        qualification, subject, grade, grade_scale
    )

    connection = sqlite3.connect(db_path)

    try:
        cursor = connection.execute("""
            UPDATE students
            SET full_name = ?,
                nationality = ?,
                highest_qualification = ?,
                field_of_study = ?,
                grade_value = ?,
                grade_scale = ?,
                graduation_year = ?
            WHERE id = ?
        """, (
            name.strip(), nationality.strip(),
            qualification.strip(), subject.strip(),
            grade, grade_scale, graduation_year, student_id
        ))

        connection.commit()
        return cursor.rowcount

    except sqlite3.Error:
        connection.rollback()
        raise

    finally:
        connection.close()


def update_student_preferences(student_id, preferences,
                               db_path=DB_PATH):
    connection = sqlite3.connect(db_path)

    try:
        exists = connection.execute("""
            SELECT id FROM students WHERE id = ?
        """, (student_id,)).fetchone()

        if exists is None:
            raise ValueError("Student not found.")

        connection.execute("""
            DELETE FROM student_preferences
            WHERE student_id = ?
        """, (student_id,))

        for preference_type, values in preferences.items():
            if preference_type not in (
                "country", "subject", "degree", "funding"
            ):
                raise ValueError("Invalid preference type.")

            if isinstance(values, str):
                values = values.split(",")

            for value in values:
                if value and value.strip():
                    connection.execute("""
                        INSERT OR IGNORE INTO student_preferences (
                            student_id, preference_type,
                            preference_value
                        )
                        VALUES (?, ?, ?)
                    """, (
                        student_id, preference_type, value.strip()
                    ))

        connection.commit()

    except (sqlite3.Error, ValueError):
        connection.rollback()
        raise

    finally:
        connection.close()
