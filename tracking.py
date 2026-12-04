import sqlite3
from datetime import date, datetime
from pathlib import Path

from flask import (
    Blueprint, current_app, render_template,
    redirect, url_for, request, flash, session
)

from database import get_connection, get_opportunity


# --------------------------------------------------
# BLUEPRINT
# --------------------------------------------------

member3 = Blueprint("member3", __name__)

# Temporary student ID for classroom testing.
# Member 2's student login will replace this later.
@member3.before_request
def require_student():
    from student_profile import get_student_profile
    student_id = session.get("student_id")
    if not student_id or get_student_profile(student_id, get_db_path()) is None:
        flash("Register or open a student profile before using tracking.")
        return redirect(url_for("register"))

DOCUMENTS = [
    "Academic transcripts",
    "Degree certificate",
    "Statement of Purpose",
    "Letters of Recommendation",
    "CV / Resume",
    "English proficiency certificate"
]

APPLICATION_STATUSES = [
    "Not Applied",
    "Preparing",
    "Applied",
    "Under Review",
    "Accepted",
    "Rejected"
]


def get_student_id():
    return session["student_id"]


def get_db_path():
    return current_app.config["DB_PATH"]


# --------------------------------------------------
# CREATE MEMBER 3 DATABASE TABLES
# --------------------------------------------------

def create_member3_tables(db_path):

    connection = get_connection(db_path)

    try:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS shortlisted_opportunities (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL,
                opportunity_id INTEGER NOT NULL,
                saved_date TEXT NOT NULL,
                UNIQUE(student_id, opportunity_id),
                FOREIGN KEY (opportunity_id)
                    REFERENCES opportunities(id)
                    ON DELETE CASCADE
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS applications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL,
                opportunity_id INTEGER NOT NULL,
                status TEXT NOT NULL DEFAULT 'Not Applied',
                application_date TEXT,
                updated_date TEXT NOT NULL,
                UNIQUE(student_id, opportunity_id),
                FOREIGN KEY (opportunity_id)
                    REFERENCES opportunities(id)
                    ON DELETE CASCADE
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS application_documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                application_id INTEGER NOT NULL,
                document_name TEXT NOT NULL,
                is_completed INTEGER NOT NULL DEFAULT 0,
                UNIQUE(application_id, document_name),
                FOREIGN KEY (application_id)
                    REFERENCES applications(id)
                    ON DELETE CASCADE
            )
        """)

        connection.commit()

    except sqlite3.Error:
        connection.rollback()
        raise

    finally:
        connection.close()


# --------------------------------------------------
# DEADLINE STATUS
# --------------------------------------------------

def get_deadline_status(deadline):

    if not deadline:
        return {
            "status": "Not specified",
            "days_left": None
        }

    try:
        deadline_date = date.fromisoformat(deadline)
    except (ValueError, TypeError):
        return {
            "status": "Invalid date",
            "days_left": None
        }

    days_left = (deadline_date - date.today()).days

    if days_left < 0:
        status = "Expired"

    elif days_left == 0:
        status = "Due Today"

    elif days_left <= 7:
        status = "Due Soon"

    else:
        status = "Upcoming"

    return {
        "status": status,
        "days_left": days_left
    }


# --------------------------------------------------
# SAVE OPPORTUNITY
# --------------------------------------------------

@member3.route("/shortlist/save/<int:opportunity_id>",
               methods=["POST"])
def save_opportunity(opportunity_id):

    student_id = get_student_id()
    connection = get_connection(get_db_path())

    try:

        opportunity = connection.execute("""
            SELECT id FROM opportunities
            WHERE id = ?
        """, (opportunity_id,)).fetchone()

        if opportunity is None:
            flash("Opportunity not found.", "error")
            return redirect(url_for("search"))

        connection.execute("""
            INSERT OR IGNORE INTO shortlisted_opportunities
            (student_id, opportunity_id, saved_date)
            VALUES (?, ?, ?)
        """, (
            student_id,
            opportunity_id,
            date.today().isoformat()
        ))

        connection.commit()
        flash("Opportunity saved successfully!", "success")

    except sqlite3.Error:
        connection.rollback()
        raise

    finally:
        connection.close()

    return redirect(url_for("member3.shortlist"))


# --------------------------------------------------
# DISPLAY SAVED OPPORTUNITIES
# --------------------------------------------------

@member3.route("/shortlist")
def shortlist():

    student_id = get_student_id()
    connection = get_connection(get_db_path())

    try:

        rows = connection.execute("""
            SELECT
                opportunities.*,
                institutions.name AS institution_name,
                institutions.country,
                shortlisted_opportunities.saved_date
            FROM shortlisted_opportunities

            JOIN opportunities
                ON shortlisted_opportunities.opportunity_id =
                   opportunities.id

            JOIN institutions
                ON opportunities.institution_id = institutions.id

            WHERE shortlisted_opportunities.student_id = ?

            ORDER BY 
                CASE
                    WHEN date(opportunities.deadline) >= date('now') THEN 0
                    WHEN date(opportunities.deadline) < date('now') THEN 1
                    ELSE 2
                END,
                date(opportunities.deadline) ASC
        """, (student_id,)).fetchall()

        opportunities = []

        for row in rows:
            item = dict(row)
            item["deadline_info"] = get_deadline_status(
                item["deadline"]
            )
            opportunities.append(item)

    finally:
        connection.close()

    return render_template(
        "shortlist.html",
        opportunities=opportunities
    )


# --------------------------------------------------
# REMOVE SAVED OPPORTUNITY
# --------------------------------------------------

@member3.route("/shortlist/remove/<int:opportunity_id>",
               methods=["POST"])
def remove_opportunity(opportunity_id):

    connection = get_connection(get_db_path())

    try:

        connection.execute("""
            DELETE FROM shortlisted_opportunities
            WHERE student_id = ?
            AND opportunity_id = ?
        """, (get_student_id(), opportunity_id))

        connection.commit()
        flash("Opportunity removed from shortlist.", "success")

    except sqlite3.Error:
        connection.rollback()
        raise

    finally:
        connection.close()

    return redirect(url_for("member3.shortlist"))


# --------------------------------------------------
# COMPARE SAVED OPPORTUNITIES
# --------------------------------------------------

@member3.route("/compare")
def compare():

    selected_ids = request.args.getlist("id", type=int)

    # Only compare opportunities actually saved by this student.
    selected_ids = list(dict.fromkeys(selected_ids))[:5]

    opportunities = []

    if selected_ids:

        placeholders = ",".join("?" for _ in selected_ids)

        connection = get_connection(get_db_path())

        try:

            rows = connection.execute(f"""
                SELECT
                    opportunities.*,
                    institutions.name AS institution_name,
                    institutions.country

                FROM shortlisted_opportunities

                JOIN opportunities
                    ON shortlisted_opportunities.opportunity_id =
                       opportunities.id

                JOIN institutions
                    ON opportunities.institution_id = institutions.id

                WHERE shortlisted_opportunities.student_id = ?
                AND opportunities.id IN ({placeholders})

            """, (get_student_id(), *selected_ids)).fetchall()

            for row in rows:
                item = dict(row)
                item["deadline_info"] = get_deadline_status(
                    item["deadline"]
                )
                opportunities.append(item)

        finally:
            connection.close()

    return render_template(
        "compare.html",
        opportunities=opportunities
    )


# --------------------------------------------------
# START APPLICATION TRACKING
# --------------------------------------------------

@member3.route("/applications/start/<int:opportunity_id>",
               methods=["POST"])
def start_application(opportunity_id):

    student_id = get_student_id()
    connection = get_connection(get_db_path())

    try:

        saved = connection.execute("""
            SELECT id FROM shortlisted_opportunities
            WHERE student_id = ?
            AND opportunity_id = ?
        """, (student_id, opportunity_id)).fetchone()

        if saved is None:
            flash("Save this opportunity before tracking it.", "error")
            return redirect(url_for("member3.shortlist"))

        connection.execute("""
            INSERT OR IGNORE INTO applications
            (student_id, opportunity_id, status, updated_date)
            VALUES (?, ?, 'Not Applied', ?)
        """, (
            student_id,
            opportunity_id,
            date.today().isoformat()
        ))

        application = connection.execute("""
            SELECT id FROM applications
            WHERE student_id = ?
            AND opportunity_id = ?
        """, (student_id, opportunity_id)).fetchone()

        # Add the default document checklist.
        for document in DOCUMENTS:
            connection.execute("""
                INSERT OR IGNORE INTO application_documents
                (application_id, document_name)
                VALUES (?, ?)
            """, (application["id"], document))

        connection.commit()
        flash("Application tracking started!", "success")

    except sqlite3.Error:
        connection.rollback()
        raise

    finally:
        connection.close()

    return redirect(url_for("member3.applications"))


# --------------------------------------------------
# VIEW APPLICATIONS
# --------------------------------------------------

@member3.route("/applications")
def applications():

    connection = get_connection(get_db_path())

    try:

        rows = connection.execute("""
            SELECT
                applications.id AS application_id,
                applications.status,
                applications.application_date,
                applications.updated_date,
                opportunities.id AS opportunity_id,
                opportunities.title,
                opportunities.deadline,
                institutions.name AS institution_name,
                institutions.country

            FROM applications

            JOIN opportunities
                ON applications.opportunity_id = opportunities.id

            JOIN institutions
                ON opportunities.institution_id = institutions.id

            WHERE applications.student_id = ?

            ORDER BY applications.updated_date DESC

        """, (get_student_id(),)).fetchall()

        application_list = []

        for row in rows:
            item = dict(row)
            item["deadline_info"] = get_deadline_status(
                item["deadline"]
            )
            application_list.append(item)

    finally:
        connection.close()

    return render_template(
        "applications.html",
        applications=application_list,
        statuses=APPLICATION_STATUSES
    )


# --------------------------------------------------
# UPDATE APPLICATION STATUS
# --------------------------------------------------

@member3.route("/applications/update/<int:application_id>",
               methods=["POST"])
def update_application(application_id):

    new_status = request.form.get("status", "")

    if new_status not in APPLICATION_STATUSES:
        flash("Invalid application status.", "error")
        return redirect(url_for("member3.applications"))

    connection = get_connection(get_db_path())

    try:

        application = connection.execute("""
            SELECT id FROM applications
            WHERE id = ? AND student_id = ?
        """, (application_id, get_student_id())).fetchone()

        if application is None:
            flash("Application not found.", "error")
            return redirect(url_for("member3.applications"))

        application_date = (
            date.today().isoformat()
            if new_status == "Applied"
            else None
        )

        if new_status == "Applied":
            connection.execute("""
                UPDATE applications
                SET status = ?,
                    application_date = COALESCE(
                        application_date, ?
                    ),
                    updated_date = ?
                WHERE id = ?
            """, (
                new_status,
                application_date,
                date.today().isoformat(),
                application_id
            ))

        else:
            connection.execute("""
                UPDATE applications
                SET status = ?, updated_date = ?
                WHERE id = ?
            """, (
                new_status,
                date.today().isoformat(),
                application_id
            ))

        connection.commit()
        flash("Application status updated!", "success")

    except sqlite3.Error:
        connection.rollback()
        raise

    finally:
        connection.close()

    return redirect(url_for("member3.applications"))


# --------------------------------------------------
# DOCUMENT CHECKLIST
# --------------------------------------------------

@member3.route("/applications/<int:application_id>/documents")
def documents(application_id):

    connection = get_connection(get_db_path())

    try:

        application = connection.execute("""
            SELECT
                applications.id,
                opportunities.title

            FROM applications

            JOIN opportunities
                ON applications.opportunity_id = opportunities.id

            WHERE applications.id = ?
            AND applications.student_id = ?

        """, (application_id, get_student_id())).fetchone()

        if application is None:
            return "Application not found.", 404

        document_list = connection.execute("""
            SELECT * FROM application_documents
            WHERE application_id = ?
            ORDER BY id
        """, (application_id,)).fetchall()

    finally:
        connection.close()

    return render_template(
        "documents.html",
        application=application,
        documents=document_list
    )


# --------------------------------------------------
# UPDATE DOCUMENT CHECKLIST
# --------------------------------------------------

@member3.route("/documents/toggle/<int:document_id>",
               methods=["POST"])
def toggle_document(document_id):

    connection = get_connection(get_db_path())

    try:

        document = connection.execute("""
            SELECT application_documents.id
            FROM application_documents

            JOIN applications
                ON application_documents.application_id =
                   applications.id

            WHERE application_documents.id = ?
            AND applications.student_id = ?

        """, (document_id, get_student_id())).fetchone()

        if document is None:
            return "Document not found.", 404

        connection.execute("""
            UPDATE application_documents
            SET is_completed = 1 - is_completed
            WHERE id = ?
        """, (document_id,))

        connection.commit()

    except sqlite3.Error:
        connection.rollback()
        raise

    finally:
        connection.close()

    return redirect(url_for("member3.applications"))
