from config import DB_PATH
import sqlite3

from flask import Flask, abort, render_template, request

from database import (
    create_tables,
    create_student_tables,
    get_opportunity,
    search_opportunities,
)

app = Flask(__name__)


create_tables(DB_PATH)
create_student_tables(DB_PATH)


@app.route("/")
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


@app.errorhandler(sqlite3.Error)
def database_error(error):
    app.logger.exception("Database operation failed")
    return "Could not load the data. Please try again.", 500


if __name__ == "__main__":
    app.run()
