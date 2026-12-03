
import pytest

from database import create_tables, create_student_tables
from student_profile import (
    register_student,
    get_student_profile,
    update_student_profile
)


@pytest.fixture
def test_db(tmp_path):
    db_path = str(tmp_path / "test.db")
    create_tables(db_path)
    create_student_tables(db_path)
    return db_path


def test_register_student(test_db):
    student_id = register_student(
        "Alex", "alex@example.com", "Indian",
        "Bachelor's degree", "Computer Science",
        8.5, 10,
        preferences={"country": ["UK", "Canada"]},
        db_path=test_db
    )

    profile = get_student_profile(student_id, test_db)

    assert profile["full_name"] == "Alex"
    assert profile["email"] == "alex@example.com"
    assert "UK" in profile["preferences"]["country"]


def test_duplicate_email(test_db):
    details = (
        "Alex", "alex@example.com", "Indian",
        "Bachelor's degree", "Computer Science", 8, 10
    )

    register_student(*details, db_path=test_db)

    with pytest.raises(ValueError):
        register_student(*details, db_path=test_db)


def test_invalid_grade(test_db):
    with pytest.raises(ValueError):
        register_student(
            "Alex", "alex@example.com", "Indian",
            "Bachelor's degree", "Computer Science",
            12, 10, db_path=test_db
        )


def test_update_profile(test_db):
    student_id = register_student(
        "Alex", "alex@example.com", "Indian",
        "Bachelor's degree", "Computer Science",
        8, 10, db_path=test_db
    )

    updated = update_student_profile(
        student_id, "Alex Smith", "Indian",
        "Bachelor's degree", "Computer Science",
        9, 10, db_path=test_db
    )

    profile = get_student_profile(student_id, test_db)

    assert updated == 1
    assert profile["full_name"] == "Alex Smith"
    assert profile["grade_value"] == 9
