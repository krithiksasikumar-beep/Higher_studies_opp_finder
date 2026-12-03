from config import DB_PATH
import sqlite3
import os
import secrets

from flask import Flask, abort, render_template, request, redirect, url_for, flash, session

from database import (
    create_tables,
    create_student_tables,
    get_opportunity,
    search_opportunities,
)

from student_profile import (
    register_student,
    get_student_profile,
    update_student_profile,
    update_student_preferences
)
from eligibility import check_eligibility
from recommendations import get_recommendations

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(32)


create_tables(DB_PATH)
create_student_tables(DB_PATH)
from tracking import member3, create_member3_tables
app.config["DB_PATH"] = DB_PATH
create_member3_tables(DB_PATH)
app.register_blueprint(member3)


@app.template_filter("listing_text")
def listing_text(value):
    """Keep sample disclosures in the shared footer instead of each listing."""
    text = str(value)
    for phrase in (
        "DEMO: ", "FICTIONAL CLASSROOM DEMO. ",
        "This is not an actual course or scholarship.",
        "These are classroom demo rules only.",
    ):
        text = text.replace(phrase, "")
    return (text.replace(" Demo University", " University")
            .replace("A sample ", "A ")
            .replace("Fictional award", "Award")
            .replace("in this fictional example", "for this programme")
            .replace("Fictional demo rule: ", "")
            .strip())


@app.route("/")
def welcome():
    return render_template("welcome.html")


@app.route("/search")
def search():
    filters = {
        "keyword": request.args.get("keyword", "").strip(),
        "country": request.args.get("country", "").strip(),
        "subject": request.args.get("subject", "").strip(),
        "degree": request.args.get("degree", "").strip(),
        "funding": request.args.get("funding", "").strip(),
    }

    if any(len(value) > 150 for value in filters.values()):
        abort(400, description="Keep each search field under 151 characters.")

    all_opportunities = search_opportunities(DB_PATH)
    filter_options = {
        field: sorted({row[field] for row in all_opportunities})
        for field in ("country", "subject", "degree", "funding")
    }
    opportunities = search_opportunities(DB_PATH, **filters)

    return render_template(
        "search.html",
        opportunities=opportunities,
        filters=filters,
        filter_options=filter_options,
    )


@app.route("/opportunity/<int:opportunity_id>")
def details(opportunity_id):
    opportunity = get_opportunity(DB_PATH, opportunity_id)

    if opportunity is None:
        abort(404, description="Opportunity not found.")

    return render_template(
        "details.html",
        opportunity=opportunity,
    )


def get_opportunities():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row

    try:
        return connection.execute("""
            SELECT id, title
            FROM opportunities
            ORDER BY title
        """).fetchall()
    finally:
        connection.close()


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        try:
            year = request.form.get("graduation_year", "").strip()
            graduation_year = int(year) if year else None

            preferences = {
                "country": request.form.get("countries", ""),
                "subject": request.form.get("subjects", ""),
                "degree": request.form.get("degrees", ""),
                "funding": request.form.get("funding", "")
            }

            student_id = register_student(
                name=request.form.get("name", ""),
                email=request.form.get("email", ""),
                nationality=request.form.get("nationality", ""),
                qualification=request.form.get("qualification", ""),
                subject=request.form.get("subject", ""),
                grade=request.form.get("grade", ""),
                grade_scale=request.form.get("grade_scale", ""),
                graduation_year=graduation_year,
                preferences=preferences,
                db_path=DB_PATH
            )

            session["student_id"] = student_id
            flash("Registration successful!")
            return redirect(url_for(
                "profile", student_id=student_id
            ))

        except (ValueError, TypeError, sqlite3.Error) as error:
            flash(str(error))

    return render_template("register.html")


@app.route("/profile/<int:student_id>", methods=["GET", "POST"])
def profile(student_id):
    if get_student_profile(student_id, DB_PATH) is None:
        abort(404, description="Student profile not found.")
    session["student_id"] = student_id
    if request.method == "POST":
        try:
            year = request.form.get("graduation_year", "").strip()
            graduation_year = int(year) if year else None

            update_student_profile(
                student_id=student_id,
                name=request.form.get("name", ""),
                nationality=request.form.get("nationality", ""),
                qualification=request.form.get("qualification", ""),
                subject=request.form.get("subject", ""),
                grade=request.form.get("grade", ""),
                grade_scale=request.form.get("grade_scale", ""),
                graduation_year=graduation_year,
                db_path=DB_PATH
            )

            preferences = {
                "country": request.form.get("countries", ""),
                "subject": request.form.get("subjects", ""),
                "degree": request.form.get("degrees", ""),
                "funding": request.form.get("funding", "")
            }

            update_student_preferences(
                student_id, preferences, DB_PATH
            )

            flash("Profile updated successfully!")

        except (ValueError, TypeError, sqlite3.Error) as error:
            flash(str(error))

        return redirect(url_for("profile", student_id=student_id))

    student = get_student_profile(student_id, DB_PATH)

    if student is None:
        return "Student profile not found.", 404

    return render_template("profile.html", student=student)


@app.route("/eligibility/<int:student_id>", methods=["GET", "POST"])
def eligibility(student_id):
    student = get_student_profile(student_id, DB_PATH)

    if student is None:
        return "Student profile not found.", 404

    opportunities = get_opportunities()
    result = None

    if request.method == "POST":
        try:
            opportunity_id = int(
                request.form.get("opportunity_id", "")
            )

            result = check_eligibility(
                student_id, opportunity_id, DB_PATH
            )

        except (ValueError, TypeError, sqlite3.Error) as error:
            flash(str(error))

    return render_template(
        "eligibility.html",
        student=student,
        opportunities=opportunities,
        result=result
    )


@app.route("/recommendations/<int:student_id>")
def recommendations(student_id):
    student = get_student_profile(student_id, DB_PATH)

    if student is None:
        return "Student profile not found.", 404

    results = get_recommendations(student_id, DB_PATH)

    return render_template(
        "recommendations.html",
        student=student,
        recommendations=results
    )



@app.errorhandler(sqlite3.Error)
def database_error(error):
    app.logger.exception("Database operation failed")
    return "Could not load the data. Please try again.", 500


if __name__ == "__main__":
    app.run()
