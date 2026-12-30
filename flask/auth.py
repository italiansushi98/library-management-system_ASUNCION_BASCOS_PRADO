import secrets
from functools import wraps

from flask import abort, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash


def register_auth(app, get_connection):

    def query(sql, args=()):
        conn = get_connection()
        try:
            with conn.cursor() as cur:
                cur.execute(sql, args)
                rows = cur.fetchall()
            conn.commit()
            return rows
        finally:
            conn.close()

    def check_csrf():
        if request.form.get("csrf") != session.get("csrf"):
            abort(400)

    def login_required(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            if "user_id" not in session:
                return redirect(url_for("login"))
            user = query("SELECT role FROM users WHERE id=%s AND is_active=1",
                         (session["user_id"],))
            if not user:
                session.clear()
                return redirect(url_for("login"))
            session["role"] = user[0]["role"]
            return view(*args, **kwargs)
        return wrapper

    def role_required(*roles):
        def decorator(view):
            @wraps(view)
            @login_required
            def wrapper(*args, **kwargs):
                if session.get("role") not in roles:
                    abort(403)
                return view(*args, **kwargs)
            return wrapper
        return decorator

    def admin_required(view):
        return role_required("admin")(view)

    staff_faculty_admin = role_required("staff", "faculty", "admin")

    @app.context_processor
    def nav_data():
        session.setdefault("csrf", secrets.token_hex(16))

        def has_role(*roles):
            return session.get("role") in roles

        current_user = None
        if "user_id" in session:
            current_user = {
                "id": session.get("user_id"),
                "name": session.get("name"),
                "role": session.get("role"),
            }

        return {
            "routes": app.view_functions,
            "current_user": current_user,
            "has_role": has_role,
            "csrf_token": session["csrf"],
        }

    @app.route("/")
    def index():
        return render_template("landing.html")

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            check_csrf()
            user = query("SELECT * FROM users WHERE username=%s AND is_active=1",
                         (request.form.get("username", ""),))
            password = request.form.get("password", "")
            if user and check_password_hash(user[0]["password_hash"], password):
                session.clear()
                session["user_id"] = user[0]["id"]
                session["name"] = user[0]["full_name"]
                session["role"] = user[0]["role"]
                session["csrf"] = secrets.token_hex(16)
                if user[0]["role"] == "student":
                    return redirect(url_for("search"))
                return redirect(url_for("dashboard"))
            flash("Invalid username or password.", "danger")
        return render_template("login.html")

    @app.route("/logout")
    def logout():
        session.clear()
        return redirect(url_for("index"))

    @app.route("/search")
    @login_required
    def search():
        return render_template("search.html")

    @app.route("/dashboard")
    @staff_faculty_admin
    def dashboard():
        return render_template("dashboard.html")

    @app.route("/reports")
    @staff_faculty_admin
    def reports():
        return render_template("reports.html")

    @app.route("/borrowings")
    @staff_faculty_admin
    def borrowings():
        return render_template("borrowings.html")

    @app.route("/books")
    @staff_faculty_admin
    def books():
        return render_template("books.html")

    @app.route("/authors")
    @staff_faculty_admin
    def authors():
        return render_template("authors.html")

    @app.route("/categories")
    @staff_faculty_admin
    def categories():
        return render_template("categories.html")

    @app.route("/users", methods=["GET", "POST"])
    @admin_required
    def users():
        if request.method == "POST":
            check_csrf()
            form = request.form
            username = form.get("username", "").strip()
            full_name = form.get("full_name", "").strip()
            password = form.get("password", "")
            role = form.get("role")
            if not (username and full_name and password and role in ("admin", "staff", "faculty")):
                flash("Please complete all fields.", "danger")
            elif query("SELECT id FROM users WHERE username=%s", (username,)):
                flash("Username already exists.", "danger")
            else:
                query("INSERT INTO users (username, password_hash, full_name, role) "
                      "VALUES (%s, %s, %s, %s)",
                      (username, generate_password_hash(password), full_name, role))
                flash("User added.", "success")
            return redirect(url_for("users"))
        return render_template("users.html", users=query("SELECT * FROM users"))

    return login_required, role_required, admin_required
