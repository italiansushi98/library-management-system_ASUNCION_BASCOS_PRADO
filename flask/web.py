from flask import app, render_template, redirect, url_for, request, session, flash
from datetime import date, parse_date
import pymysql, pymysql.cursors

def get_db():
    return pymysql.connect(
        host="localhost",
        user="root",
        password="",
        database="",
        cursorclass=pymysql.cursors.DictCursor)

@app.route("/books")
def books():
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT category_id, category_name FROM categories ORDER BY category_name")
            categories = cur.fetchall()

            cur.execute("SELECT author_id, author_name FROM authors ORDER BY author_name")
            authors = cur.fetchall()
            cur.execute(
                """
                SELECT b.book_id, b.isbn, b.title, b.publication_year, b.copies_total, b.copies_available, b.category_id, b.author_id,
                c.category_name, a.author_name
                FROM books b
                JOIN categories c ON b.category_id = c.category_id
                JOIN authors a ON b.author_id = a.author_id
                ORDER BY b.book_id DESC
                """
            )
            books = cur.fetchall()
    finally:
        conn.close()

    return render_template("books.html", books=books, categories=categories, authors=authors)
    

@app.route("/books/create", methods=["POST"])
def create_book():
    isbn = request.form.get("isbn")
    title = request.form.get("title")
    category_id = request.form.get("category_id")
    author_id = request.form.get("author_id")
    pub_year = int(request.form.get("publication_year"))
    copies_total = int(request.form.get("copies_total", "0"))
    copies_available = int(request.form.get("copies_available", "0"))

    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO books (isbn, title, category_id, author_id, publication_year, copies_total, copies_available)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (isbn, title, int(category_id), int(author_id), pub_year, copies_total, copies_available),
            )
        conn.commit()
        flash("Book added.", "success")
    except pymysql.IntegrityError:
        conn.rollback()
        flash("Duplicate ISBN, or invalid category or author.", "danger")
    finally:
        conn.close()
    return redirect(url_for("books"))

@app.route("/books/<int:book_id>/edit", methods=["GET", "POST"])
def edit_book(book_id):
    conn = get_db()
    try:
        with conn.cursor() as cur:
            if request.method == "POST":
                isbn = (request.form.get("isbn") or "").strip() or None
                title = (request.form.get("title") or "").strip()
                category_id = request.form.get("category_id")
                author_id = request.form.get("author_id")
                pub_year = int(request.form.get("publication_year"))
                copies_total = int(request.form.get("copies_total", "0"))
                copies_available = int(request.form.get("copies_available", "0"))

                try:
                    cur.execute(
                        """
                        UPDATE books SET isbn=%s, title=%s, category_id=%s, author_id=%s, publication_year=%s, copies_total=%s, copies_available=%s
                        WHERE book_id=%s
                        """,
                        (
                            isbn,
                            title,
                            int(category_id),
                            int(author_id),
                            pub_year,
                            copies_total,
                            copies_available,
                            book_id,
                        ),
                    )
                    conn.commit()
                    flash("Book updated.", "success")
                    return redirect(url_for("books"))
                except pymysql.IntegrityError:
                    conn.rollback()
                    flash("Duplicate ISBN, or invalid category or author.", "danger")

            cur.execute("SELECT * FROM books WHERE book_id = %s", (book_id,))
            book = cur.fetchone()

    finally:
        conn.close()

    if not book:
        flash("Book not found.", "danger")
        return redirect(url_for("books"))

    return render_template("booksedit.html", data=book)

@app.route("/books/<int:book_id>/delete", methods=["POST"])
def remove_book(book_id):
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM books WHERE book_id = %s", (book_id,))
        conn.commit()
        flash("Book deleted.", "success")
    except pymysql.IntegrityError:
        conn.rollback()
        flash("Cannot delete book while being borrowed.", "danger")
    finally:
        conn.close()
    return redirect(url_for("books"))

@app.route("/categories")
def categories():
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT c.category_id, c.category_name, COUNT(b.book_id) AS book_count
                FROM categories c LEFT JOIN books b ON c.category_id = b.category_id
                GROUP BY c.category_id, c.category_name ORDER BY c.category_name
                """
            )
            categories = cur.fetchall()
    finally:
        conn.close()

    return render_template("categories.html", categories=categories)

@app.route("/authors")
def authors():
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT a.author_id, a.author_name, COUNT(b.book_id) AS book_count
                FROM authors a LEFT JOIN books b ON a.author_id = b.author_id
                GROUP BY a.author_id, a.author_name ORDER BY a.author_name
                """
            )
            authors = cur.fetchall()
    finally:
        conn.close()

    return render_template("authors.html", authors=authors)

@app.route("/categories/create", methods=["POST"])
def create_category():
    name = request.form.get("category_name")

    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("INSERT INTO categories (category_name) VALUES (%s)", (name,))
        conn.commit()
        flash("Category added.", "success")
    except pymysql.IntegrityError:
        conn.rollback()
        flash("Category name already exists.", "danger")
    finally:
        conn.close()
    return redirect(url_for("categories_authors"))

@app.route("/categories/<int:category_id>/edit", methods=["GET", "POST"])
def edit_category(category_id):
    conn = get_db()
    try:
        with conn.cursor() as cur:
            if request.method == "POST":
                name = request.form.get("category_name")
                try:
                    cur.execute(
                        "UPDATE categories SET category_name = %s WHERE category_id = %s",
                        (name, category_id),
                    )
                    conn.commit()
                    flash("Category updated.", "success")
                    return redirect(url_for("categories_authors"))
                except pymysql.IntegrityError:
                    conn.rollback()
                    flash("Category name already exists.", "danger")

            cur.execute(
                "SELECT category_id, category_name FROM categories WHERE category_id = %s",
                (category_id,),
            )
            category = cur.fetchone()
    finally:
        conn.close()

    if not category:
        flash("Category not found.", "danger")
        return redirect(url_for("categories_authors"))

    return render_template("categoriesedit.html", data=category)

@app.route("/categories/<int:category_id>/delete", methods=["POST"])
def remove_category(category_id):
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM categories WHERE category_id = %s", (category_id,))
        conn.commit()
        flash("Category deleted.", "success")
    except pymysql.IntegrityError:
        conn.rollback()
        flash("Cannot delete category while books reference it.", "danger")
    finally:
        conn.close()
    return redirect(url_for("categories_authors"))

@app.route("/authors/create", methods=["POST"])
def create_author():
    name = request.form.get("author_name")
    
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("INSERT INTO authors (author_name) VALUES (%s)", (name,))
        conn.commit()
        flash("Author added.", "success")
    finally:
        conn.close()
    return redirect(url_for("categories_authors"))


@app.route("/authors/<int:author_id>/edit", methods=["GET", "POST"])
def edit_author(author_id):
    conn = get_db()
    try:
        with conn.cursor() as cur:
            if request.method == "POST":
                name = request.form.get("author_name")
                if not name:
                    flash("Author name is required.", "danger")
                    return redirect(url_for("edit_author", author_id=author_id))
                cur.execute(
                    "UPDATE authors SET author_name = %s WHERE author_id = %s",
                    (name, author_id),
                )
                conn.commit()
                flash("Author updated.", "success")
                return redirect(url_for("categories_authors"))

            cur.execute(
                "SELECT author_id, author_name FROM authors WHERE author_id = %s",
                (author_id,),
            )
            author = cur.fetchone()
    finally:
        conn.close()

    if not author:
        flash("Author not found.", "danger")
        return redirect(url_for("categories_authors"))

    return render_template("authorsedit.html", data=author)


@app.route("/authors/<int:author_id>/delete", methods=["POST"])
def remove_author(author_id):
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM authors WHERE author_id = %s", (author_id,))
        conn.commit()
        flash("Author deleted.", "success")
    except pymysql.IntegrityError:
        conn.rollback()
        flash("Cannot delete author while books reference them.", "danger")
    finally:
        conn.close()
    return redirect(url_for("categories_authors"))

@app.route("/members")
def members():
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM members ORDER BY member_id DESC")
            rows = cur.fetchall()
    finally:
        conn.close()
    return render_template("members.html", members=rows)

@app.route("/members/create", methods=["POST"])
def create_member():
    member_no = request.form.get("member_no")
    member_name = request.form.get("member_name")
    email = request.form.get("email")
    member_type = request.form.get("member_type")
    status = request.form.get("status", "Active")

    if status not in ("Active", "Inactive"):
        status = "Active"

    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO members (member_no, member_name, email, member_type, status)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (member_no, member_name, email, member_type, status),
            )
        conn.commit()
        flash("Member added.", "success")
    except pymysql.IntegrityError:
        conn.rollback()
        flash("Member number already exists.", "danger")
    finally:
        conn.close()
    return redirect(url_for("members"))

@app.route("/members/<int:member_id>/edit", methods=["GET", "POST"])
def edit_member(member_id):
    conn = get_db()
    try:
        with conn.cursor() as cur:
            if request.method == "POST":
                member_no = request.form.get("member_no")
                member_name = request.form.get("member_name")
                email = request.form.get("email")
                member_type = request.form.get("member_type")
                status = request.form.get("status", "Active")

                if status not in ("Active", "Inactive"):
                    status = "Active"

                try:
                    cur.execute(
                        """
                        UPDATE members SET member_no=%s, member_name=%s, email=%s, member_type=%s, status=%s
                        WHERE member_id=%s
                        """,
                        (member_no, member_name, email, member_type, status, member_id),
                    )
                    conn.commit()
                    flash("Member updated.", "success")
                    return redirect(url_for("members"))
                except pymysql.IntegrityError:
                    conn.rollback()
                    flash("Member number already exists.", "danger")

            cur.execute("SELECT * FROM members WHERE member_id = %s", (member_id,))
            member = cur.fetchone()
    finally:
        conn.close()

    if not member:
        flash("Member not found.", "danger")
        return redirect(url_for("members"))

    return render_template("membersedit.html", data=member)


@app.route("/members/<int:member_id>/delete", methods=["POST"])
def remove_member(member_id):
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM members WHERE member_id = %s", (member_id,))
        conn.commit()
        flash("Member deleted.", "success")
    except pymysql.IntegrityError:
        conn.rollback()
        flash("Cannot delete member with existing borrowing history.", "danger")
    finally:
        conn.close()
    return redirect(url_for("members"))

@app.route("/borrowings")
def borrowings():
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT book_id, title, copies_available, copies_total "
                "FROM books ORDER BY title"
            )
            books = cur.fetchall()

            cur.execute(
                "SELECT member_id, member_no, member_name, status "
                "FROM members WHERE status = 'Active' ORDER BY member_name"
            )
            members_list = cur.fetchall()

            cur.execute(
                "SELECT br.*, b.title, m.member_no, m.member_name "
                "FROM borrowings br "
                "JOIN books b ON br.book_id = b.book_id "
                "JOIN members m ON br.member_id = m.member_id "
                "ORDER BY br.borrowing_id DESC"
            )
            rows = cur.fetchall()
    finally:
        conn.close()

    return render_template(
        "borrowings.html", borrowings=rows, books=books, members=members_list, today=date.today().isoformat(),
    )

@app.route("/borrowings/create", methods=["POST"])
def create_borrowing():
    book_id = request.form.get("book_id")
    member_id = request.form.get("member_id")
    borrowed_on_raw = request.form.get("borrowed_on")
    due_on_raw = request.form.get("due_on")
    returned_on_raw = request.form.get("returned_on")
    status = request.form.get("status", "Borrowed")

    try:
        borrowed_on = parse_date(borrowed_on_raw)
        due_on = parse_date(due_on_raw)
        returned_on = parse_date(returned_on_raw)
    except ValueError:
        flash("Invalid date format.", "danger")
        return redirect(url_for("borrowings"))

    if due_on < borrowed_on:
        flash("Due date cannot be earlier than borrowed date.", "danger")
        return redirect(url_for("borrowings"))
    if status not in ("Borrowed", "Returned", "Overdue"):
        status = "Borrowed"

    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT status FROM members WHERE member_id = %s", (int(member_id),))
            member = cur.fetchone()
            if not member or member["status"] != "Active":
                flash("Only active members can borrow books.", "danger")
                return redirect(url_for("borrowings"))

            cur.execute(
                "SELECT copies_available, copies_total FROM books WHERE book_id = %s FOR UPDATE",
                (int(book_id),),
            )
            book = cur.fetchone()

            is_borrowed = status in ("Borrowed", "Overdue") and returned_on is None
            if is_borrowed:
                if book["copies_available"] <= 0:
                    conn.rollback()
                    flash("No available copies left for this book.", "danger")
                    return redirect(url_for("borrowings"))
                cur.execute(
                    "UPDATE books SET copies_available = copies_available - 1 WHERE book_id = %s",
                    (int(book_id),),
                )

            if status == "Returned" and returned_on is None:
                returned_on = date.today()

            cur.execute(
                "INSERT INTO borrowings (book_id, member_id, borrowed_on, due_on, returned_on, status) "
                "VALUES (%s, %s, %s, %s, %s, %s)",
                (int(book_id), int(member_id), borrowed_on, due_on, returned_on, status),
            )
        conn.commit()
        flash("Borrowing transaction recorded.", "success")
    except Exception:
        conn.rollback()
        flash("Failed to record transaction.", "danger")
    finally:
        conn.close()
    return redirect(url_for("borrowings"))

@app.route("/borrowings/return", methods=["POST"])
def return_borrowing():
    borrowing_id = request.form.get("borrowing_id")
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT book_id, status FROM borrowings WHERE borrowing_id = %s FOR UPDATE",
                (int(borrowing_id),),
            )
            br = cur.fetchone()

            if br["status"] == "Returned":
                flash("This borrowing is already marked as Returned.", "info")
                return redirect(url_for("borrowings"))

            cur.execute(
                "UPDATE borrowings SET status = 'Returned', returned_on = %s WHERE borrowing_id = %s",
                (date.today(), int(borrowing_id)),
            )
            cur.execute(
                """
                UPDATE books SET copies_available = LEAST(copies_total, copies_available + 1)
                WHERE book_id = %s
                """,
                (br["book_id"],),
            )
        conn.commit()
        flash("Book returned and available copies updated.", "success")
    except Exception:
        conn.rollback()
        flash("Could not process return.", "danger")
    finally:
        conn.close()
    return redirect(url_for("borrowings"))

@app.route("/borrowings/<int:borrowing_id>/delete", methods=["POST"])
def delete_borrowing(borrowing_id):
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT book_id, status FROM borrowings WHERE borrowing_id = %s FOR UPDATE",
                (borrowing_id,),
            )
            br = cur.fetchone()
            if br:
                if br["status"] in ("Borrowed", "Overdue"):
                    cur.execute(
                        "UPDATE books SET copies_available = LEAST(copies_total, copies_available + 1) "
                        "WHERE book_id = %s",
                        (br["book_id"],),
                    )
                cur.execute("DELETE FROM borrowings WHERE borrowing_id = %s", (borrowing_id,))
        conn.commit()
        flash("Borrowing record deleted.", "success")
    except Exception:
        conn.rollback()
        flash("Failed to delete borrowing record.", "danger")
    finally:
        conn.close()
    return redirect(url_for("borrowings"))

@app.route("/search_title")
def search_title():
    search = request.args.get("title_search")
    category_id = request.args.get("category_id") or ""
    member_type = request.args.get("member_type") or ""
    status = request.args.get("status") or ""

    sql = (
        "SELECT br.borrowing_id, b.isbn, b.title, a.author_name, c.category_name, "
        "m.member_no, m.member_name, m.member_type, br.borrowed_on, br.due_on, "
        "br.returned_on, br.status "
        "FROM borrowings br "
        "JOIN books b ON br.book_id = b.book_id "
        "JOIN authors a ON b.author_id = a.author_id "
        "JOIN categories c ON b.category_id = c.category_id "
        "JOIN members m ON br.member_id = m.member_id "
        "WHERE 1=1"
    )
    filter = []

    sql += " AND (b.title LIKE %s)"
    filter.append(f"%{search}%")
    if category_id:
        sql += " AND b.category_id = %s"
        filter.append(int(category_id))
    if member_type in ("Student", "Faculty", "Staff"):
        sql += " AND m.member_type = %s"
        filter.append(member_type)
    if status in ("Borrowed", "Returned", "Overdue"):
        sql += " AND br.status = %s"
        filter.append(status)

    sql += " ORDER BY br.borrowed_on DESC, br.borrowing_id DESC"

    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT category_id, category_name FROM categories ORDER BY category_name")
            categories = cur.fetchall()
            cur.execute(sql, filter)
            results = cur.fetchall()
    finally:
        conn.close()

    return render_template(
        "search.html",
        results=results,
        categories=categories,
        filters={"search": search, "category_id": category_id, "member_type": member_type, "status": status},
    )

@app.route("/search_isbn")
def search_isbn():
    search = request.args.get("isbn_search")
    category_id = request.args.get("category_id") or ""
    member_type = request.args.get("member_type") or ""
    status = request.args.get("status") or ""

    sql = (
        "SELECT br.borrowing_id, b.isbn, b.title, a.author_name, c.category_name, "
        "m.member_no, m.member_name, m.member_type, br.borrowed_on, br.due_on, "
        "br.returned_on, br.status "
        "FROM borrowings br "
        "JOIN books b ON br.book_id = b.book_id "
        "JOIN authors a ON b.author_id = a.author_id "
        "JOIN categories c ON b.category_id = c.category_id "
        "JOIN members m ON br.member_id = m.member_id "
        "WHERE 1=1"
    )
    filter = []

    sql += " AND (b.isbn LIKE %s)"
    filter.append(f"%{search}%")
    if category_id:
        sql += " AND b.category_id = %s"
        filter.append(int(category_id))
    if member_type in ("Student", "Faculty", "Staff"):
        sql += " AND m.member_type = %s"
        filter.append(member_type)
    if status in ("Borrowed", "Returned", "Overdue"):
        sql += " AND br.status = %s"
        filter.append(status)

    sql += " ORDER BY br.borrowed_on DESC, br.borrowing_id DESC"

    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT category_id, category_name FROM categories ORDER BY category_name")
            categories = cur.fetchall()
            cur.execute(sql, filter)
            results = cur.fetchall()
    finally:
        conn.close()

    return render_template(
        "search.html",
        results=results,
        categories=categories,
        filters={"search": search, "category_id": category_id, "member_type": member_type, "status": status},
    )

@app.route("/search_author")
def search_author():
    search = request.args.get("author_search")
    category_id = request.args.get("category_id") or ""
    member_type = request.args.get("member_type") or ""
    status = request.args.get("status") or ""

    sql = (
        "SELECT br.borrowing_id, b.isbn, b.title, a.author_name, c.category_name, "
        "m.member_no, m.member_name, m.member_type, br.borrowed_on, br.due_on, "
        "br.returned_on, br.status "
        "FROM borrowings br "
        "JOIN books b ON br.book_id = b.book_id "
        "JOIN authors a ON b.author_id = a.author_id "
        "JOIN categories c ON b.category_id = c.category_id "
        "JOIN members m ON br.member_id = m.member_id "
        "WHERE 1=1"
    )
    filter = []

    sql += " AND (a.author_name LIKE %s)"
    filter.append(f"%{search}%")
    if category_id:
        sql += " AND b.category_id = %s"
        filter.append(int(category_id))
    if member_type in ("Student", "Faculty", "Staff"):
        sql += " AND m.member_type = %s"
        filter.append(member_type)
    if status in ("Borrowed", "Returned", "Overdue"):
        sql += " AND br.status = %s"
        filter.append(status)

    sql += " ORDER BY br.borrowed_on DESC, br.borrowing_id DESC"

    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT category_id, category_name FROM categories ORDER BY category_name")
            categories = cur.fetchall()
            cur.execute(sql, filter)
            results = cur.fetchall()
    finally:
        conn.close()

    return render_template(
        "search.html",
        results=results,
        categories=categories,
        filters={"search": search, "category_id": category_id, "member_type": member_type, "status": status},
    )

@app.route("/search_member")
def search_member():
    search = request.args.get("member_search")
    category_id = request.args.get("category_id") or ""
    member_type = request.args.get("member_type") or ""
    status = request.args.get("status") or ""

    sql = (
        "SELECT br.borrowing_id, b.isbn, b.title, a.author_name, c.category_name, "
        "m.member_no, m.member_name, m.member_type, br.borrowed_on, br.due_on, "
        "br.returned_on, br.status "
        "FROM borrowings br "
        "JOIN books b ON br.book_id = b.book_id "
        "JOIN authors a ON b.author_id = a.author_id "
        "JOIN categories c ON b.category_id = c.category_id "
        "JOIN members m ON br.member_id = m.member_id "
        "WHERE 1=1"
    )
    filter = []

    sql += " AND (m.member_name LIKE %s)"
    filter.append(f"%{search}%")
    if category_id:
        sql += " AND b.category_id = %s"
        filter.append(int(category_id))
    if member_type in ("Student", "Faculty", "Staff"):
        sql += " AND m.member_type = %s"
        filter.append(member_type)
    if status in ("Borrowed", "Returned", "Overdue"):
        sql += " AND br.status = %s"
        filter.append(status)

    sql += " ORDER BY br.borrowed_on DESC, br.borrowing_id DESC"

    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT category_id, category_name FROM categories ORDER BY category_name")
            categories = cur.fetchall()
            cur.execute(sql, filter)
            results = cur.fetchall()
    finally:
        conn.close()

    return render_template(
        "search.html",
        results=results,
        categories=categories,
        filters={"search": search, "category_id": category_id, "member_type": member_type, "status": status},
    )