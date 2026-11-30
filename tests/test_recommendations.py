
import sqlite3
import pytest

from database import create_tables, create_student_tables
from student_profile import register_student
from recommendations import get_recommendations


@pytest.fixture
def recommendation_db(tmp_path):
    db_path = str(tmp_path / "recommendations.db")

    create_tables(db_path)
    create_student_tables(db_path)

    connection = sqlite3.connect(db_path)

    connection.execute("""
        INSERT INTO institutions (name, country, website)
        VALUES ('University A', 'UK', 'https://example.com')
    """)

    connection.execute("""
        INSERT INTO opportunities (
            institution_id, title, subject, degree, funding,
            description, eligibility, deadline, official_url
        )
        VALUES (
            1, 'Computer Science Masters', 'Computer Science',
            'Masters', 'Fully Funded', 'Test opportunity',
            'Test eligibility', '2027-01-01',
            'https://example.com/course'
        )
    """)

    connection.commit()
    connection.close()

    return db_path


def test_matching_recommendation(recommendation_db):
    student_id = register_student(
        "Alex", "alex@example.com", "Indian",
        "Bachelor's degree", "Computer Science",
        8, 10,
        preferences={
            "country": ["UK"],
            "subject": ["Computer Science"],
            "degree": ["Masters"],
            "funding": ["Fully Funded"]
        },
        db_path=recommendation_db
    )

    results = get_recommendations(
        student_id, recommendation_db
    )

    assert len(results) == 1
    assert results[0]["title"] == "Computer Science Masters"
    assert results[0]["match_score"] == 4


def test_no_matching_recommendations(recommendation_db):
    student_id = register_student(
        "Alex", "alex@example.com", "Indian",
        "Bachelor's degree", "Computer Science",
        8, 10,
        preferences={"country": ["Japan"]},
        db_path=recommendation_db
    )

    results = get_recommendations(
        student_id, recommendation_db
    )

    assert results == []
