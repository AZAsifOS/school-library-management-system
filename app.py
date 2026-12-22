from flask import Flask, render_template, request, redirect, url_for, flash, session
from functools import wraps
from datetime import date, timedelta
import sqlite3
from pathlib import Path

app = Flask(__name__)
app.secret_key = "replace-this-secret-key-before-deployment"
DB_PATH = Path(__file__).with_name("library.db")

def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    with db() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            author TEXT NOT NULL,
            category TEXT NOT NULL DEFAULT 'General',
            isbn TEXT UNIQUE,
            shelf TEXT DEFAULT 'A-01',
            copies INTEGER NOT NULL DEFAULT 1 CHECK(copies >= 0),
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_code TEXT NOT NULL UNIQUE,
            full_name TEXT NOT NULL,
            class_name TEXT NOT NULL,
            phone TEXT DEFAULT '',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS loans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            book_id INTEGER NOT NULL REFERENCES books(id),
            student_id INTEGER NOT NULL REFERENCES students(id),
            issue_date TEXT NOT NULL,
            due_date TEXT NOT NULL,
            return_date TEXT DEFAULT NULL,
            status TEXT NOT NULL DEFAULT 'Issued'
        );
        """)
        if con.execute("SELECT COUNT(*) FROM books").fetchone()[0] == 0:
            con.executemany("INSERT INTO books(title,author,category,isbn,shelf,copies) VALUES(?,?,?,?,?,?)", [
                ("The Secret Garden", "Frances Hodgson Burnett", "Fiction", "9780141321061", "F-02", 4),
                ("A Brief History of Time", "Stephen Hawking", "Science", "9780553380163", "S-04", 3),
                ("Pather Panchali", "Bibhutibhushan Bandyopadhyay", "Literature", "9788171674934", "L-01", 5),
                ("The Little Prince", "Antoine de Saint-Exupéry", "Fiction", "9780156012195", "F-05", 2),
                ("Mathematics for Class 8", "School Editorial Board", "Textbook", "SCH-MTH-008", "T-08", 8),
            ])
            con.executemany("INSERT INTO students(student_code,full_name,class_name,phone) VALUES(?,?,?,?)", [
                ("ST-2401", "Ayesha Rahman", "Class 8 • Section A", "01700000001"),
                ("ST-2402", "Rafi Hasan", "Class 7 • Section B", "01700000002"),
                ("ST-2403", "Nusrat Jahan", "Class 9 • Section A", "01700000003"),
                ("ST-2404", "Tanvir Ahmed", "Class 6 • Section C", "01700000004"),
            ])
            today = date.today()
            con.execute("INSERT INTO loans(book_id,student_id,issue_date,due_date,status) VALUES(1,1,?,?,?)",
                        ((today-timedelta(days=5)).isoformat(), (today+timedelta(days=9)).isoformat(), "Issued"))
            con.execute("INSERT INTO loans(book_id,student_id,issue_date,due_date,status) VALUES(2,2,?,?,?)",
                        ((today-timedelta(days=18)).isoformat(), (today-timedelta(days=4)).isoformat(), "Issued"))

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("logged_in"):
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        # Demo credentials. Replace with hashed user accounts for production.
        if username == "librarian" and password == "library123":
            session["logged_in"] = True
            session["user_name"] = "Library Admin"
            return redirect(url_for("dashboard"))
        flash("Login details don't match. Try the demo credentials.", "error")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/")
@login_required
def dashboard():
    with db() as con:
        stats = {
            "books": con.execute("SELECT COALESCE(SUM(copies),0) FROM books").fetchone()[0],
            "titles": con.execute("SELECT COUNT(*) FROM books").fetchone()[0],
            "students": con.execute("SELECT COUNT(*) FROM students").fetchone()[0],
            "issued": con.execute("SELECT COUNT(*) FROM loans WHERE status='Issued'").fetchone()[0],
            "overdue": con.execute("SELECT COUNT(*) FROM loans WHERE status='Issued' AND due_date < ?", (date.today().isoformat(),)).fetchone()[0],
        }
        recent = con.execute("""SELECT l.id,l.issue_date,l.due_date,b.title,s.full_name,s.student_code,l.status
            FROM loans l JOIN books b ON b.id=l.book_id JOIN students s ON s.id=l.student_id
            ORDER BY l.id DESC LIMIT 6""").fetchall()
        categories = con.execute("SELECT category,COUNT(*) AS total FROM books GROUP BY category ORDER BY total DESC").fetchall()
    return render_template("dashboard.html", stats=stats, recent=recent, categories=categories, today=date.today())

@app.route("/books")
@login_required
def books():
    q = request.args.get("q", "").strip()
    with db() as con:
        rows = con.execute("""SELECT b.*,
            (SELECT COUNT(*) FROM loans l WHERE l.book_id=b.id AND l.status='Issued') AS out_now
            FROM books b WHERE title LIKE ? OR author LIKE ? OR category LIKE ? OR isbn LIKE ?
            ORDER BY title""", (f"%{q}%",)*4).fetchall()
    return render_template("books.html", books=rows, q=q)

@app.route("/books/add", methods=["POST"])
@login_required
def add_book():
    title, author = request.form.get("title","").strip(), request.form.get("author","").strip()
    if not title or not author:
        flash("Book title and author are required.", "error")
        return redirect(url_for("books"))
    try:
        with db() as con:
            con.execute("INSERT INTO books(title,author,category,isbn,shelf,copies) VALUES(?,?,?,?,?,?)",
                (title, author, request.form.get("category","General"), request.form.get("isbn","").strip() or None,
                 request.form.get("shelf","A-01"), max(0, int(request.form.get("copies",1)))))
        flash("Book added to the catalogue.", "success")
    except sqlite3.IntegrityError:
        flash("That ISBN is already in the catalogue.", "error")
    return redirect(url_for("books"))

@app.route("/books/<int:book_id>/delete", methods=["POST"])
@login_required
def delete_book(book_id):
    with db() as con:
        active = con.execute("SELECT COUNT(*) FROM loans WHERE book_id=? AND status='Issued'", (book_id,)).fetchone()[0]
        if active:
            flash("This book has an active loan, so it cannot be removed yet.", "error")
        else:
            con.execute("DELETE FROM books WHERE id=?", (book_id,))
            flash("Book removed.", "success")
    return redirect(url_for("books"))

@app.route("/students")
@login_required
def students():
    q = request.args.get("q", "").strip()
    with db() as con:
        rows = con.execute("""SELECT s.*,
            (SELECT COUNT(*) FROM loans l WHERE l.student_id=s.id AND l.status='Issued') AS active_loans
            FROM students s WHERE full_name LIKE ? OR student_code LIKE ? OR class_name LIKE ?
            ORDER BY full_name""", (f"%{q}%",)*3).fetchall()
    return render_template("students.html", students=rows, q=q)

@app.route("/students/add", methods=["POST"])
@login_required
def add_student():
    code, name, cls = (request.form.get(k,"").strip() for k in ("student_code","full_name","class_name"))
    if not code or not name or not cls:
        flash("Student ID, name and class are required.", "error")
        return redirect(url_for("students"))
    try:
        with db() as con:
            con.execute("INSERT INTO students(student_code,full_name,class_name,phone) VALUES(?,?,?,?)",
                        (code,name,cls,request.form.get("phone","").strip()))
        flash("Student profile created.", "success")
    except sqlite3.IntegrityError:
        flash("That student ID already exists.", "error")
    return redirect(url_for("students"))

@app.route("/circulation")
@login_required
def circulation():
    with db() as con:
        available = con.execute("""SELECT b.id,b.title,b.author,b.copies-
            (SELECT COUNT(*) FROM loans l WHERE l.book_id=b.id AND l.status='Issued') AS available
            FROM books b ORDER BY b.title""").fetchall()
        student_list = con.execute("SELECT id,student_code,full_name,class_name FROM students ORDER BY full_name").fetchall()
        loans = con.execute("""SELECT l.*,b.title,s.full_name,s.student_code,
            CASE WHEN l.status='Issued' AND l.due_date < ? THEN 1 ELSE 0 END AS is_overdue
            FROM loans l JOIN books b ON b.id=l.book_id JOIN students s ON s.id=l.student_id
            ORDER BY CASE WHEN l.status='Issued' THEN 0 ELSE 1 END, l.id DESC""", (date.today().isoformat(),)).fetchall()
    return render_template("circulation.html", books=available, students=student_list, loans=loans, today=date.today())

@app.route("/circulation/issue", methods=["POST"])
@login_required
def issue_book():
    book_id, student_id = request.form.get("book_id"), request.form.get("student_id")
    due = request.form.get("due_date")
    if not book_id or not student_id or not due:
        flash("Choose a book, student and due date.", "error")
        return redirect(url_for("circulation"))
    with db() as con:
        book = con.execute("""SELECT copies-(SELECT COUNT(*) FROM loans WHERE book_id=? AND status='Issued') AS available
                            FROM books WHERE id=?""", (book_id,book_id)).fetchone()
        if not book or book["available"] < 1:
            flash("No copy is currently available for this title.", "error")
        else:
            con.execute("INSERT INTO loans(book_id,student_id,issue_date,due_date,status) VALUES(?,?,?,?,?)",
                        (book_id,student_id,date.today().isoformat(),due,"Issued"))
            flash("Book issued successfully.", "success")
    return redirect(url_for("circulation"))

@app.route("/circulation/<int:loan_id>/return", methods=["POST"])
@login_required
def return_book(loan_id):
    with db() as con:
        con.execute("UPDATE loans SET status='Returned',return_date=? WHERE id=? AND status='Issued'",
                    (date.today().isoformat(),loan_id))
    flash("Return recorded. Book is available again.", "success")
    return redirect(url_for("circulation"))

@app.route("/reports")
@login_required
def reports():
    with db() as con:
        overdue = con.execute("""SELECT l.id,b.title,s.full_name,s.student_code,l.due_date
            FROM loans l JOIN books b ON b.id=l.book_id JOIN students s ON s.id=l.student_id
            WHERE l.status='Issued' AND l.due_date < ? ORDER BY l.due_date""", (date.today().isoformat(),)).fetchall()
        popular = con.execute("""SELECT b.title,b.author,COUNT(l.id) AS loan_count
            FROM books b LEFT JOIN loans l ON l.book_id=b.id GROUP BY b.id ORDER BY loan_count DESC LIMIT 8""").fetchall()
        history = con.execute("""SELECT COUNT(*) AS total,
            SUM(CASE WHEN status='Issued' THEN 1 ELSE 0 END) AS active,
            SUM(CASE WHEN status='Returned' THEN 1 ELSE 0 END) AS returned FROM loans""").fetchone()
    return render_template("reports.html", overdue=overdue, popular=popular, history=history)

@app.route("/health")
def health():
    return {"status": "ok", "app": "School Library Desk"}

init_db()

if __name__ == "__main__":
    app.run(debug=True)
