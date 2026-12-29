"""Dashboard page: KPI cards and charts built from live SQL results.

Add to web.py, after `app`, `get_connection` and `login_required` exist:

    from dashboard import register_dashboard
    register_dashboard(app, get_connection, login_required)

get_connection() must return a NEW PyMySQL connection on each call.
"""
from datetime import date

import pymysql.cursors
from flask import current_app, render_template

# A loan's status is worked out from its dates, so a late book counts as
# overdue even if nobody has updated the status column.
LOAN_STATUS_SQL = """
    SELECT CASE
               WHEN returned_on IS NOT NULL OR status = 'Returned' THEN 'Returned'
               WHEN due_on < CURDATE() OR status = 'Overdue' THEN 'Overdue'
               ELSE 'Borrowed'
           END AS loan_status,
           COUNT(*) AS total
    FROM borrowings
    GROUP BY loan_status
"""

KPI_SQL = """
    SELECT
        (SELECT COUNT(*) FROM books) AS total_titles,
        (SELECT COALESCE(SUM(copies_available), 0) FROM books) AS available_copies,
        (SELECT COUNT(*) FROM books WHERE copies_available > 0) AS available_titles,
        (SELECT COUNT(*) FROM members WHERE status = 'Active') AS active_members,
        (SELECT COUNT(*) FROM users) AS registered_users,
        CURDATE() AS today
"""

CATEGORY_SQL = """
    SELECT c.category_name AS label, COUNT(b.book_id) AS total
    FROM categories c
    LEFT JOIN books b ON b.category_id = c.category_id
    GROUP BY c.category_id, c.category_name
    ORDER BY total DESC, c.category_name
"""

TOP_BOOKS_SQL = """
    SELECT b.title AS label, COUNT(*) AS total
    FROM borrowings br
    JOIN books b ON b.book_id = br.book_id
    GROUP BY b.book_id, b.title
    ORDER BY total DESC, b.title
    LIMIT 10
"""

# %% is a literal % because this query also takes parameters.
MONTHLY_SQL = """
    SELECT DATE_FORMAT(borrowed_on, '%%Y-%%m') AS month, COUNT(*) AS total
    FROM borrowings
    WHERE borrowed_on >= %s AND borrowed_on < %s
    GROUP BY month
"""


def month_starts(today, count=12):
    """First day of each of the last `count` months, plus next month's."""
    current = today.year * 12 + today.month - 1
    return [date(m // 12, m % 12 + 1, 1)
            for m in range(current - count + 1, current + 2)]


def to_series(rows):
    return {"labels": [r["label"] for r in rows],
            "values": [int(r["total"]) for r in rows]}


def load_dashboard(conn):
    with conn.cursor(pymysql.cursors.DictCursor) as cur:
        cur.execute(KPI_SQL)
        kpis = cur.fetchone()
        today = kpis.pop("today")

        cur.execute(LOAN_STATUS_SQL)
        by_status = {r["loan_status"]: int(r["total"]) for r in cur.fetchall()}

        cur.execute(CATEGORY_SQL)
        categories = to_series(cur.fetchall())

        cur.execute(TOP_BOOKS_SQL)
        top_books = to_series(cur.fetchall())

        # Months with no borrowings still appear, as zero.
        months = month_starts(today)
        cur.execute(MONTHLY_SQL, (months[0], months[-1]))
        per_month = {r["month"]: int(r["total"]) for r in cur.fetchall()}

    kpis = {name: int(value) for name, value in kpis.items()}
    kpis["returned_books"] = by_status.get("Returned", 0)
    kpis["overdue_books"] = by_status.get("Overdue", 0)

    statuses = ["Borrowed", "Returned", "Overdue"]
    trend = [per_month.get(m.strftime("%Y-%m"), 0) for m in months[:-1]]

    charts = {
        "categories": categories,
        "status": {"labels": statuses,
                   "values": [by_status.get(s, 0) for s in statuses]},
        "topBooks": top_books,
        "monthly": {"labels": [m.strftime("%b %Y") for m in months[:-1]],
                    "values": trend},
    }
    return kpis, charts


def register_dashboard(app, get_connection, login_required):
    @app.route("/dashboard")
    @login_required
    def dashboard():
        conn = get_connection()
        try:
            kpis, charts = load_dashboard(conn)
        finally:
            conn.close()
        return render_template("dashboard.html", kpis=kpis, charts=charts,
                               nav_endpoints=set(current_app.view_functions))


if __name__ == "__main__":
    # Local preview only, with NO login check. The real app uses web.py.
    import os

    from flask import Flask

    def preview_connection():
        return pymysql.connect(
            host=os.environ.get("DB_HOST", "localhost"),
            port=int(os.environ.get("DB_PORT", "3306")),
            user=os.environ.get("DB_USER", "root"),
            password=os.environ.get("DB_PASSWORD", ""),
            database=os.environ.get("DB_NAME", "library_management_db"),
        )

    preview = Flask(__name__)
    register_dashboard(preview, preview_connection, lambda view: view)
    preview.run(host="127.0.0.1", port=5000)
