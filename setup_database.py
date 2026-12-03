from config import DB_PATH
from database import create_tables, create_student_tables
from collect_data import collect_data
from tracking import create_member3_tables


def setup_database(db_path=DB_PATH):
    """Create all tables and import the fictional sample opportunities."""
    create_tables(db_path)
    create_student_tables(db_path)
    create_member3_tables(db_path)
    return collect_data(db_path=db_path)


if __name__ == "__main__":
    added, updated = setup_database()
    print(f"Database ready: {DB_PATH}")
    print(f"Sample opportunities added: {added}; updated: {updated}")
