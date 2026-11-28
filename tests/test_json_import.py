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
    response = client.get('/?country=India&funding=Full+scholarship')
    assert b'Riverbank Demo University' in response.data
    assert b'Westbridge Demo University' not in response.data
    assert b'fictional' in response.data
    assert b'No matches' in client.get('/?keyword=nonexistentxyz').data
    assert client.get('/opportunity/1').status_code == 200
    assert b'covers tuition' in client.get('/opportunity/1').data
    assert client.get('/opportunity/999999').status_code == 404
    assert client.get('/?keyword=' + 'a'*151).status_code == 400
