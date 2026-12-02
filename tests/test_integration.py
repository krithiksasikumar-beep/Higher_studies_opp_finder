import pytest
import app as web
from setup_database import setup_database
from database import get_connection


@pytest.fixture
def client(tmp_path, monkeypatch):
    db = tmp_path / 'integrated.db'
    setup_database(db)
    monkeypatch.setattr(web, 'DB_PATH', db)
    monkeypatch.setitem(web.app.config, 'DB_PATH', db)
    monkeypatch.setitem(web.app.config, 'TESTING', True)
    return web.app.test_client(), db


def register(client, email='alex@example.com'):
    return client.post('/register', data={
        'name': 'Alex', 'email': email, 'nationality': 'Indian',
        'qualification': "Bachelor's degree", 'subject': 'Computer Science',
        'grade': '8', 'grade_scale': '10', 'countries': 'India',
    }, follow_redirects=True)


def test_complete_student_tracking_flow(client):
    browser, db = client
    assert register(browser).status_code == 200
    for path in ['/', '/search', '/profile/1', '/eligibility/1', '/recommendations/1', '/opportunity/1']:
        assert browser.get(path).status_code == 200
    result = browser.post('/eligibility/1', data={'opportunity_id': 1})
    assert b'Manual verification required' in result.data
    result = browser.post('/shortlist/save/1', follow_redirects=True)
    assert b'DEMO: Master in Computer Science' in result.data
    assert b'Compare selected' in result.data
    result = browser.get('/compare?id=1')
    assert b'Riverbank Demo University' in result.data
    result = browser.post('/applications/start/1', follow_redirects=True)
    assert b'/applications/update/1' in result.data
    assert b'/applications/1/documents' in result.data
    assert browser.post('/applications/update/1', data={'status': 'Applied'}).status_code == 302
    assert browser.get('/applications/1/documents').status_code == 200
    assert browser.post('/documents/toggle/1').status_code == 302
    with get_connection(db) as connection:
        assert connection.execute('SELECT status FROM applications').fetchone()[0] == 'Applied'
        assert connection.execute('SELECT is_completed FROM application_documents WHERE id=1').fetchone()[0] == 1
        assert not connection.execute('PRAGMA foreign_key_check').fetchall()
    browser.post('/shortlist/remove/1')
    assert b'Compare selected' not in browser.get('/shortlist').data


def test_tracking_requires_selected_student(client):
    browser, db = client
    assert browser.post('/shortlist/save/1').location.endswith('/register')
    with get_connection(db) as connection:
        assert connection.execute('SELECT COUNT(*) FROM shortlisted_opportunities').fetchone()[0] == 0


def test_tracking_separates_selected_profiles(client):
    browser, db = client
    register(browser)
    browser.post('/shortlist/save/1')
    browser.post('/applications/start/1')
    register(browser, 'second@example.com')
    assert b'DEMO: Master in Computer Science' not in browser.get('/shortlist').data
    assert b'Riverbank' not in browser.get('/compare?id=1').data
    assert browser.get('/applications/1/documents').status_code == 404
    assert browser.post('/documents/toggle/1').status_code == 404
    browser.post('/applications/update/1', data={'status': 'Accepted'})
    with get_connection(db) as connection:
        assert connection.execute('SELECT status FROM applications WHERE id=1').fetchone()[0] == 'Not Applied'


def test_welcome_links_to_working_search(client):
    browser, _ = client
    response = browser.get('/')
    assert response.status_code == 200
    assert b'Your pathway to higher education.' in response.data
    assert b'href="/search"' in response.data
    assert browser.get('/static/welcome.css').status_code == 200
    results = browser.get('/search?keyword=Computer')
    assert results.status_code == 200
    assert b'DEMO: Master in Computer Science' in results.data
