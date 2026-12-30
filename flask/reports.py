"""Reports page: most borrowed, unreturned and overdue books.

Add to web.py, after `app`, `get_connection` and `login_required` exist:

    from reports import register_reports
    register_reports(app, get_connection, login_required)
"""
from datetime import date, datetime

import pymysql.cursors
from flask import current_app, flash, render_template, request

DETAIL_SQL = """
    SELECT b.title, m.member_name, br.borrowed_on, br.due_on
    FROM borrowings br
    JOIN books b ON b.book_id = br.book_id
    JOIN members m ON m.member_id = br.member_id
    WHERE br.returned_on IS NULL AND br.status <> 'Returned'
      AND br.borrowed_on BETWEEN %s AND %s
"""
DETAIL_COLUMNS = [("title", "Title"), ("member_name", "Member"),
                  ("borrowed_on", "Borrowed on"), ("due_on", "Due on")]

# key: (heading, columns, SQL)
REPORTS = {
    "most": ("Most borrowed books", [("title", "Title"), ("total", "Times borrowed")], """
        SELECT b.title, COUNT(*) AS total
        FROM borrowings br
        JOIN books b ON b.book_id = br.book_id
        WHERE br.borrowed_on BETWEEN %s AND %s
        GROUP BY b.book_id, b.title
        ORDER BY total DESC, b.title
    """),
    "unreturned": ("Unreturned books", DETAIL_COLUMNS,
                   DETAIL_SQL + " ORDER BY br.due_on"),
    # Same overdue rule as the dashboard
    "overdue": ("Overdue books", DETAIL_COLUMNS,
                DETAIL_SQL + " AND (br.due_on < CURDATE() OR br.status = 'Overdue') ORDER BY br.due_on"),
}


def read_date(name, default):
    text = request.args.get(name)
    if not text:
        return default
    try:
        return date.fromisoformat(text)
    except ValueError:
        flash("Enter a valid date.", "warning")
        return default


def register_reports(app, get_connection, login_required):
    @app.route("/reports")
    @login_required
    def reports():
        kind = request.args.get("type", "most")
        if kind not in REPORTS:
            kind = "most"
        start = read_date("from", date(1000, 1, 1))
        end = read_date("to", date(9999, 12, 31))
        rows = []
        if start > end:
            flash("The From date must not be after the To date.", "warning")
        else:
            conn = get_connection()
            try:
                with conn.cursor(pymysql.cursors.DictCursor) as cur:
                    cur.execute(REPORTS[kind][2], (start, end))
                    rows = cur.fetchall()
            finally:
                conn.close()
        return render_template("reports.html", kind=kind, reports=REPORTS, rows=rows,
                               generated=datetime.now().strftime("%B %d, %Y %I:%M %p"),
                               nav_endpoints=set(current_app.view_functions))
