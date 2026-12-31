from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import check_password_hash
import pymysql
from dashboard import register_dashboard
from reports import register_reports

app = Flask(__name__)
app.config['SECRET_KEY'] = 'change_this_secret_key'

def get_db_connection():
    return pymysql.connect(
        host="localhost",
        user="root",
        password="",
        database="library_management_db",
        cursorclass=pymysql.cursors.DictCursor)

# needed by dashboard.py and reports.py
def login_required(view):
    def check():
        if 'user_id' not in session:
            flash('Please log in first.', 'error')
            return redirect(url_for('login'))
        return view()
    check.__name__ = view.__name__
    return check

@app.route('/')
def landing():
    return render_template('landing.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE username=%s AND is_active=1", (username,))
        user = cursor.fetchone()
        cursor.close()
        conn.close()
        if user and check_password_hash(user['password_hash'], password):
            session['user_id'] = user['id']
            session['name'] = user['full_name']
            session['role'] = user['role']
            return redirect(url_for('home'))
        flash('Invalid username or password.', 'error')
    return render_template('login.html')

@app.route('/home')
def home():
    if 'user_id' not in session:
        flash('Please log in first.', 'error')
        return redirect(url_for('login'))
    return render_template('home.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('landing'))

register_dashboard(app, get_db_connection, login_required)
register_reports(app, get_db_connection, login_required)

# pages (tables stay empty until the database code is added)
@app.route('/search')
@login_required
def search():
    return render_template('search.html', filters=request.args, categories=[], results=[])

@app.route('/borrowings')
@login_required
def borrowings():
    return render_template('borrowings.html')

@app.route('/books')
@login_required
def books():
    return render_template('books.html')

@app.route('/authors')
@login_required
def authors():
    return render_template('authors.html')

@app.route('/categories')
@login_required
def categories():
    return render_template('categories.html')

@app.route('/members')
@login_required
def members():
    return render_template('members.html')

# temporary routes for the form buttons on those pages
@app.route('/books/save', methods=['POST'])
def cu_book():
    return redirect(url_for('books'))

@app.route('/authors/save', methods=['POST'])
def cu_author():
    return redirect(url_for('authors'))

@app.route('/categories/save', methods=['POST'])
def cu_category():
    return redirect(url_for('categories'))

@app.route('/members/save', methods=['POST'])
def save_member():
    return redirect(url_for('members'))

if __name__ == '__main__':
    app.run(debug=True, port=5010)