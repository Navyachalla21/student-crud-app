import os
import re
import sqlite3
from markupsafe import Markup, escape
from flask import (Flask, flash, g, redirect, render_template, request,
                   url_for)

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DATABASE = os.path.join(BASE_DIR, "students.db")
PER_PAGE = 8
SORTS = {"name": "name", "roll": "roll_no", "course": "course", "year": "year", "recent": "id"}
COURSES = ["Computer Science", "Information Technology", "Electronics", "Mechanical",
           "Civil", "Electrical", "Business Administration", "Data Science"]

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-in-production")


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_exc):
    db = g.pop("db", None)
    if db:
        db.close()


def init_db():
    with sqlite3.connect(DATABASE) as db:
        db.execute("""CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            roll_no TEXT NOT NULL UNIQUE,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            phone TEXT,
            course TEXT NOT NULL,
            year INTEGER NOT NULL,
            highlighted INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""")


@app.template_filter("hl")
def highlight(text, query):
    """Wrap search matches in <mark>, safely escaped."""
    text = str(text or "")
    if not query:
        return escape(text)
    parts, last = [], 0
    for m in re.finditer(re.escape(query), text, re.I):
        parts += [escape(text[last:m.start()]), Markup("<mark>"), escape(m.group()), Markup("</mark>")]
        last = m.end()
    parts.append(escape(text[last:]))
    return Markup("").join(parts)


@app.template_filter("initials")
def initials(name):
    bits = (name or "?").split()
    return (bits[0][0] + (bits[-1][0] if len(bits) > 1 else "")).upper()


def validate(form, student_id=None):
    data = {k: form.get(k, "").strip() for k in ("roll_no", "name", "email", "phone", "course", "year")}
    errors = {}
    if not data["roll_no"]:
        errors["roll_no"] = "Enter a roll number."
    else:
        dup = get_db().execute("SELECT id FROM students WHERE roll_no = ? AND id IS NOT ?",
                               (data["roll_no"], student_id)).fetchone()
        if dup:
            errors["roll_no"] = "This roll number is already in use."
    if len(data["name"]) < 2:
        errors["name"] = "Enter the student's full name."
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", data["email"]):
        errors["email"] = "Enter a valid email address, like name@college.edu."
    if data["phone"] and not re.fullmatch(r"\+?\d{7,15}", data["phone"]):
        errors["phone"] = "Use 7 to 15 digits, with an optional leading +."
    if not data["course"]:
        errors["course"] = "Choose a course."
    if data["year"] not in {"1", "2", "3", "4"}:
        errors["year"] = "Choose a year between 1 and 4."
    return data, errors


@app.route("/")
def index():
    q = request.args.get("q", "").strip()
    sort = request.args.get("sort", "recent")
    sort = sort if sort in SORTS else "recent"
    page = max(request.args.get("page", 1, type=int), 1)
    direction = "DESC" if sort == "recent" else "ASC"

    where, params = "", []
    if q:
        where = "WHERE roll_no LIKE ? OR name LIKE ? OR email LIKE ? OR course LIKE ? OR phone LIKE ?"
        params = [f"%{q}%"] * 5

    db = get_db()
    total = db.execute(f"SELECT COUNT(*) FROM students {where}", params).fetchone()[0]
    pages = max((total + PER_PAGE - 1) // PER_PAGE, 1)
    page = min(page, pages)
    rows = db.execute(
        f"SELECT * FROM students {where} ORDER BY highlighted DESC, {SORTS[sort]} {direction} LIMIT ? OFFSET ?",
        params + [PER_PAGE, (page - 1) * PER_PAGE]).fetchall()
    stats = db.execute("SELECT COUNT(*) AS total, COUNT(DISTINCT course) AS courses, "
                       "COALESCE(SUM(highlighted),0) AS starred FROM students").fetchone()
    return render_template("index.html", students=rows, q=q, sort=sort, page=page,
                           pages=pages, total=total, stats=stats)


@app.route("/students/new", methods=["GET", "POST"])
def add_student():
    data, errors = {}, {}
    if request.method == "POST":
        data, errors = validate(request.form)
        if not errors:
            get_db().execute(
                "INSERT INTO students (roll_no, name, email, phone, course, year) VALUES (?,?,?,?,?,?)",
                (data["roll_no"], data["name"], data["email"], data["phone"], data["course"], int(data["year"])))
            get_db().commit()
            flash(f"Added {data['name']}.", "success")
            return redirect(url_for("index"))
    return render_template("form.html", data=data, errors=errors, courses=COURSES, student=None)


@app.route("/students/<int:sid>/edit", methods=["GET", "POST"])
def edit_student(sid):
    db = get_db()
    student = db.execute("SELECT * FROM students WHERE id = ?", (sid,)).fetchone()
    if not student:
        flash("That student no longer exists.", "error")
        return redirect(url_for("index"))
    data, errors = dict(student), {}
    if request.method == "POST":
        data, errors = validate(request.form, sid)
        if not errors:
            db.execute("UPDATE students SET roll_no=?, name=?, email=?, phone=?, course=?, year=? WHERE id=?",
                       (data["roll_no"], data["name"], data["email"], data["phone"],
                        data["course"], int(data["year"]), sid))
            db.commit()
            flash(f"Saved changes to {data['name']}.", "success")
            return redirect(url_for("index"))
    return render_template("form.html", data=data, errors=errors, courses=COURSES, student=student)


@app.post("/students/<int:sid>/highlight")
def toggle_highlight(sid):
    db = get_db()
    db.execute("UPDATE students SET highlighted = 1 - highlighted WHERE id = ?", (sid,))
    db.commit()
    return redirect(request.referrer or url_for("index"))


@app.post("/students/<int:sid>/delete")
def delete_student(sid):
    db = get_db()
    row = db.execute("SELECT name FROM students WHERE id = ?", (sid,)).fetchone()
    if row:
        db.execute("DELETE FROM students WHERE id = ?", (sid,))
        db.commit()
        flash(f"Deleted {row['name']}.", "success")
    return redirect(request.referrer or url_for("index"))


init_db()

if __name__ == "__main__":
    app.run(debug=True)
