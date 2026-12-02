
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


@pytest.mark.parametrize('grade,qualification,subject,expected', [
    (7, "Bachelor", 'Computer Science', 'Meets the entered criteria'),
    (6.9, "Bachelor's degree", 'Computer Science', 'Not eligible based on entered criteria'),
    (8, "Bachelor's degree", 'Law', 'Not eligible based on entered criteria'),
    (8, 'High school', 'Computer Science', 'Not eligible based on entered criteria'),
])
def test_imported_demo_criteria(tmp_path, grade, qualification, subject, expected):
    from setup_database import setup_database
    from database import get_connection

    db = tmp_path / 'demo.db'
    setup_database(db)
    student_id = register_student('Demo', 'demo@example.com', 'Indian',
                                  qualification, subject, grade, 10, db_path=db)
    with get_connection(db) as connection:
        opportunity_id = connection.execute(
            "SELECT id FROM opportunities WHERE official_url = ?",
            ('https://example.com/demo/opportunity-1',)
        ).fetchone()['id']
        assert connection.execute('SELECT COUNT(*) FROM opportunity_requirements').fetchone()[0] == 10
    assert check_eligibility(student_id, opportunity_id, db)['status'] == expected
    setup_database(db)
    assert check_eligibility(student_id, opportunity_id, db)['status'] == expected


def test_invalid_demo_requirements_preserve_existing_rules(tmp_path):
    import json
    from collect_data import collect_data, DATA_PATH
    from database import get_connection

    db = tmp_path / 'demo.db'
    collect_data(db_path=db)
    records = json.loads(DATA_PATH.read_text())
    records[-1]['requirements']['minimum_percentage'] = 101
    invalid = tmp_path / 'invalid.json'
    invalid.write_text(json.dumps(records))
    with pytest.raises(ValueError, match='Minimum percentage'):
        collect_data(invalid, db)
    with get_connection(db) as connection:
        assert connection.execute(
            'SELECT COUNT(*) FROM opportunity_requirements WHERE minimum_percentage = 70'
        ).fetchone()[0] == 10
