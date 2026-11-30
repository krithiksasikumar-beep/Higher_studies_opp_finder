
import pytest

from database import create_tables, create_student_tables
from student_profile import register_student
from eligibility import (
    check_eligibility,
    save_opportunity_requirements
)


@pytest.fixture
def eligibility_db(tmp_path):
    db_path = str(tmp_path / "eligibility.db")

    create_tables(db_path)
    create_student_tables(db_path)

    import sqlite3

    connection = sqlite3.connect(db_path)

    connection.execute("""
        INSERT INTO institutions (name, country, website)
        VALUES ('Test University', 'UK', 'https://example.com')
    """)

    connection.execute("""
        INSERT INTO opportunities (
            institution_id, title, subject, degree, funding,
            description, eligibility, deadline, official_url
        )
        VALUES (
            1, 'Test Scholarship', 'Computer Science',
            'Masters', 'Fully Funded', 'Test',
            'Minimum 75%', '2027-01-01',
            'https://example.com/scholarship'
        )
    """)

    connection.commit()
    connection.close()

    return db_path


def test_eligible_student(eligibility_db):
    student_id = register_student(
        "Alex", "alex@example.com", "Indian",
        "Bachelor's degree", "Computer Science",
        8.5, 10, db_path=eligibility_db
    )

    save_opportunity_requirements(
        1, minimum_percentage=75,
        required_qualification="Bachelor's degree",
        required_subject="Computer Science",
        accepted_nationalities=["Indian"],
        db_path=eligibility_db
    )

    result = check_eligibility(
        student_id, 1, eligibility_db
    )

    assert result["status"] == "Meets the entered criteria"


def test_not_eligible_student(eligibility_db):
    student_id = register_student(
        "Alex", "alex@example.com", "Indian",
        "Bachelor's degree", "Computer Science",
        6, 10, db_path=eligibility_db
    )

    save_opportunity_requirements(
        1, minimum_percentage=75,
        db_path=eligibility_db
    )

    result = check_eligibility(
        student_id, 1, eligibility_db
    )

    assert result["status"] == "Not eligible based on entered criteria"


def test_missing_requirements(eligibility_db):
    student_id = register_student(
        "Alex", "alex@example.com", "Indian",
        "Bachelor's degree", "Computer Science",
        8, 10, db_path=eligibility_db
    )

    result = check_eligibility(
        student_id, 1, eligibility_db
    )

    assert result["status"] == "Manual verification required"
