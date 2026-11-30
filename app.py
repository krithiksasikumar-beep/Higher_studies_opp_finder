
from flask import Flask, render_template, request, redirect, url_for, flash
import sqlite3

from database import create_tables, create_student_tables
from student_profile import (
    register_student,
    get_student_profile,
    update_student_profile,
    update_student_preferences
)
from eligibility import check_eligibility
from recommendations import get_recommendations


app = Flask(__name__)
app.secret_key = "change-this-to-a-random-secret"

DB_PATH = "opportunities.db"


def initialise_database():
    create_tables(DB_PATH)
    create_student_tables(DB_PATH)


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


@app.route("/")
def home():
    return render_template("register.html")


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

            flash("Registration successful!")
            return redirect(url_for(
                "profile", student_id=student_id
            ))

        except (ValueError, TypeError, sqlite3.Error) as error:
            flash(str(error))

    return render_template("register.html")


@app.route("/profile/<int:student_id>", methods=["GET", "POST"])
def profile(student_id):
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


if __name__ == "__main__":
    initialise_database()
    app.run(debug=True)
