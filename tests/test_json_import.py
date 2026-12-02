import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from collect_data import collect_data, DATA_PATH
from database import get_connection, search_opportunities
import app as web


def test_import_repeat_and_update(tmp_path):
    db = tmp_path / 'test.db'
    assert collect_data(DATA_PATH, db) == (10, 0)
    connection = get_connection(db)
    before = [tuple(row) for row in connection.execute('SELECT id, official_url FROM opportunities')]
    connection.close()
    assert collect_data(DATA_PATH, db) == (0, 10)
    connection = get_connection(db)
    assert [tuple(row) for row in connection.execute('SELECT id, official_url FROM opportunities')] == before
    assert not connection.execute('PRAGMA foreign_key_check').fetchall()
    connection.close()
    assert len(search_opportunities(db, country='india', subject='Computer Science', degree='Master', funding='Full scholarship')) == 1


def test_invalid_file_preserves_data(tmp_path):
    db = tmp_path / 'test.db'
    collect_data(DATA_PATH, db)
    rows = json.loads(DATA_PATH.read_text())
    rows[-1]['deadline'] = '2027-02-30'
    bad = tmp_path / 'bad.json'
    bad.write_text(json.dumps(rows))
    with pytest.raises(ValueError):
        collect_data(bad, db)
    assert len(search_opportunities(db)) == 10


def test_pages_and_filters(tmp_path, monkeypatch):
    db = tmp_path / 'test.db'
    collect_data(DATA_PATH, db)
    monkeypatch.setattr(web, 'DB_PATH', db)
    client = web.app.test_client()
    assert client.get('/').status_code == 200
    response = client.get('/search?country=India&funding=Full+scholarship')
    assert b'Riverbank Demo University' in response.data
    assert b'Westbridge Demo University' not in response.data
    assert b'fictional' in response.data
    assert b'No matches' in client.get('/search?keyword=nonexistentxyz').data
    assert client.get('/opportunity/1').status_code == 200
    assert b'covers tuition' in client.get('/opportunity/1').data
    assert client.get('/opportunity/999999').status_code == 404
    assert client.get('/search?keyword=' + 'a'*151).status_code == 400


@pytest.mark.parametrize('field', ['keyword', 'country', 'subject', 'degree', 'funding'])
def test_search_length_boundary(tmp_path, monkeypatch, field):
    db = tmp_path / 'test.db'
    collect_data(DATA_PATH, db)
    monkeypatch.setattr(web, 'DB_PATH', db)
    client = web.app.test_client()
    assert client.get('/search', query_string={field: 'a' * 150}).status_code == 200
    assert client.get('/search', query_string={field: 'a' * 151}).status_code == 400


@pytest.mark.parametrize('contents', ['{broken', '{}', '[]', '[null]'])
def test_bad_json_file_preserves_database(tmp_path, contents):
    db = tmp_path / 'test.db'
    collect_data(DATA_PATH, db)
    bad = tmp_path / 'bad.json'
    bad.write_text(contents, encoding='utf-8')
    with pytest.raises(ValueError):
        collect_data(bad, db)
    assert len(search_opportunities(db)) == 10


def test_missing_file(tmp_path):
    with pytest.raises(OSError):
        collect_data(tmp_path / 'missing.json', tmp_path / 'test.db')


def test_setup_from_scratch_and_repeat(tmp_path):
    from setup_database import setup_database

    db = tmp_path / 'fresh.db'
    assert setup_database(db) == (10, 0)
    assert setup_database(db) == (0, 10)
    connection = get_connection(db)
    try:
        tables = {row[0] for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        )}
        assert {'institutions', 'opportunities', 'students', 'student_preferences',
                'opportunity_requirements', 'opportunity_nationalities'} <= tables
        assert connection.execute('PRAGMA foreign_keys').fetchone()[0] == 1
        assert not connection.execute('PRAGMA foreign_key_check').fetchall()
    finally:
        connection.close()


def test_search_treats_sql_as_input(tmp_path):
    db = tmp_path / 'test.db'
    collect_data(DATA_PATH, db)
    assert not search_opportunities(db, keyword="' OR 1=1 --")
    assert len(search_opportunities(db)) == 10
