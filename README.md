# Higher Studies & Scholarship Opportunity Finder

Member 1's Flask and SQLite module provides keyword and institution search,
country/subject/degree/funding filters, and opportunity details.
The included dataset contains 10 fictional classroom examples, not real offers.

## Local setup

Use Python 3.12. Run these commands from the project folder:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python setup_database.py
.venv/bin/python app.py
```

Open http://127.0.0.1:5000 in your browser.
On Windows, use `.venv\Scripts\python` instead of `.venv/bin/python`.

## Database and sample data

`config.py` defines the shared database path. By default all modules use
`demo_opportunities.db` beside the source files. Set the `DATABASE_PATH`
environment variable before running setup and the app to use another location.
Its parent directory must already exist and be writable.

`setup_database.py` creates institutions, opportunities, students,
student_preferences, opportunity_requirements and opportunity_nationalities,
then imports `data/opportunities.json`. Repeating setup updates matching sample
opportunities by URL instead of duplicating them. It does not delete student
records. It may overwrite edits to the bundled sample opportunities.

SQLite files are generated locally and excluded from Git. The schema code and
JSON dataset in this repository recreate the sample database after cloning.
Existing records in a different database file are not migrated automatically.

The student and eligibility tables are included for teammate integration;
profile forms, eligibility matching and application tracking are separate work.
Teammate modules should use `from config import DB_PATH` and the database
connection helper, which enables foreign keys.

## Tests (run later)

```sh
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m pytest -q
```

## Hosting handoff

Install requirements and run `setup_database.py` before starting the app.
The Flask development server command above is for local development.
Hosting still requires a production server and persistent database storage.
For SQLite hosting, set `DATABASE_PATH` to a file on that persistent storage
and run setup where that storage is mounted. Keep the same value for the app.
Do not use the generated database file in Git as storage for live student data.

## Integrated team demo

The integration branch combines opportunity search with student registration,
profiles, eligibility checks, recommendations, shortlists, comparison, application
tracking and document checklists. Run `python setup_database.py` before starting
`python app.py`. Register a student, or open an existing profile, to select the
profile used for tracking in that browser session.

This is a classroom demo: profile URLs are not protected by authentication.
Selecting a profile is not a login. Add authentication and authorization before
using real student data or launching a public service. Set a stable `SECRET_KEY`
environment variable when running across restarts or multiple processes.
The fictional demo listings include structured eligibility requirements: at least
70%, a Bachelor’s degree for Master programmes or a Master’s degree for PhD
programmes, and a matching subject. All nationalities are accepted in these
demo rules. Grades are converted using grade / scale × 100 for demonstration.
Run `python setup_database.py` after pulling to import these rules into an
existing database without removing student profiles or tracking records.
Listings without structured requirements still request manual verification.

Member 3's route implementation was adapted from
`origin/shortlisting-application-tracking:tests/member3.py` into `tracking.py`.
Integration tests cover the combined workflow and separation between the currently
selected profiles.
