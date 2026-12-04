import os
import re
import sqlite3
from datetime import date
from markupsafe import Markup, escape
from flask import (Flask, flash, g, redirect, render_template, request,
                   url_for)

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DATABASE = os.path.join(BASE_DIR, "students.db")
PER_PAGE = 8
SORTS = {"name": "name", "roll": "roll_no", "course": "course", "year": "year", "recent": "id"}
COURSES = {  # course -> duration in years
    "BCA": 3, "MCA": 2, "B.Com": 3, "M.Com": 2, "BBA": 3, "MBA": 2,
    "B.Sc": 3, "M.Sc": 2, "BA": 3, "MA": 2, "M.Tech": 2,
    "B.Tech - Computer Science Engineering": 4,
    "B.Tech - Information Technology": 4,
    "B.Tech - Electronics & Communication Engineering": 4,
    "B.Tech - Electrical Engineering": 4,
    "B.Tech - Mechanical Engineering": 4,
    "B.Tech - Civil Engineering": 4,
    "B.Tech - Artificial Intelligence & Data Science": 4,
}
GENDERS = ["Female", "Male", "Other"]
STATUSES = ["Active", "Passed out", "Discontinued"]
FIELDS = ("roll_no", "name", "email", "phone", "course", "year", "semester", "dob", "gender",
          "address", "guardian_name", "guardian_phone", "admission_year", "passed_out_year", "status")
INSERT_SQL = f"INSERT INTO students ({','.join(FIELDS)}) VALUES ({','.join('?' * len(FIELDS))})"
UPDATE_SQL = f"UPDATE students SET {','.join(f + '=?' for f in FIELDS)} WHERE id=?"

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
        # Safe migration: add new columns to an existing database, keeping all records.
        have = {r[1] for r in db.execute("PRAGMA table_info(students)")}
        for col, ddl in [("semester", "INTEGER"), ("dob", "TEXT DEFAULT ''"), ("gender", "TEXT DEFAULT ''"),
                         ("address", "TEXT DEFAULT ''"), ("guardian_name", "TEXT DEFAULT ''"),
                         ("guardian_phone", "TEXT DEFAULT ''"), ("admission_year", "TEXT DEFAULT ''"), ("passed_out_year", "TEXT DEFAULT ''"),
                         ("status", "TEXT NOT NULL DEFAULT 'Active'")]:
            if col not in have:
                db.execute(f"ALTER TABLE students ADD COLUMN {col} {ddl}")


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
    data = {k: form.get(k, "").strip() for k in FIELDS}
    data["status"] = data["status"] or "Active"
    errors = {}
    phone_re = r"\+?\d{7,15}"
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
    if data["phone"] and not re.fullmatch(phone_re, data["phone"]):
        errors["phone"] = "Use 7 to 15 digits, with an optional leading +."
    if data["guardian_phone"] and not re.fullmatch(phone_re, data["guardian_phone"]):
        errors["guardian_phone"] = "Use 7 to 15 digits, with an optional leading +."
    if data["course"] not in COURSES:
        errors["course"] = "Choose a course from the list."
    else:
        years = COURSES[data["course"]]
        if not data["year"].isdigit() or not 1 <= int(data["year"]) <= years:
            errors["year"] = f"{data['course']} runs for {years} years. Choose a year from 1 to {years}."
        elif not data["semester"].isdigit() or int(data["semester"]) not in (2 * int(data["year"]) - 1, 2 * int(data["year"])):
            errors["semester"] = "Choose a semester that belongs to the selected year."
    if data["dob"]:
        try:
            if date.fromisoformat(data["dob"]) >= date.today():
                errors["dob"] = "Date of birth must be in the past."
        except ValueError:
            errors["dob"] = "Enter a valid date."
    if data["gender"] and data["gender"] not in GENDERS:
        errors["gender"] = "Choose a gender from the list."
    if data["admission_year"] and not (data["admission_year"].isdigit() and 1990 <= int(data["admission_year"]) <= date.today().year + 1):
        errors["admission_year"] = "Enter a four-digit year, like 2024."
    if data["passed_out_year"] and not (data["passed_out_year"].isdigit() and 1990 <= int(data["passed_out_year"]) <= date.today().year + 10):
        errors["passed_out_year"] = "Enter a four-digit year, like 2027."
    elif data["passed_out_year"] and data["admission_year"].isdigit() and int(data["passed_out_year"]) < int(data["admission_year"]):
        errors["passed_out_year"] = "Passed out year can't be earlier than the admission year."
    if data["status"] not in STATUSES:
        errors["status"] = "Choose a status from the list."
    elif data["status"] == "Passed out" and not data["passed_out_year"]:
        errors["passed_out_year"] = "Enter the passed out year for a student with status Passed out."
    return data, errors


def row_values(d):
    return tuple(int(d[f]) if f in ("year", "semester") else d[f] for f in FIELDS)


@app.route("/")
def index():
    q = request.args.get("q", "").strip()
    sort = request.args.get("sort", "recent")
    sort = sort if sort in SORTS else "recent"
    page = max(request.args.get("page", 1, type=int), 1)
    direction = "DESC" if sort == "recent" else "ASC"

    where, params = "", []
    if q:
        where = "WHERE roll_no LIKE ? OR name LIKE ? OR email LIKE ? OR course LIKE ? OR phone LIKE ? OR guardian_name LIKE ?"
        params = [f"%{q}%"] * 6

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
            get_db().execute(INSERT_SQL, row_values(data))
            get_db().commit()
            flash(f"Added {data['name']}.", "success")
            return redirect(url_for("index"))
    return render_template("form.html", data=data, errors=errors, courses=COURSES, genders=GENDERS, statuses=STATUSES, student=None)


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
            db.execute(UPDATE_SQL, row_values(data) + (sid,))
            db.commit()
            flash(f"Saved changes to {data['name']}.", "success")
            return redirect(url_for("index"))
    return render_template("form.html", data=data, errors=errors, courses=COURSES, genders=GENDERS, statuses=STATUSES, student=student)


@app.route("/students/<int:sid>")
def view_student(sid):
    student = get_db().execute("SELECT * FROM students WHERE id = ?", (sid,)).fetchone()
    if not student:
        flash("That student no longer exists.", "error")
        return redirect(url_for("index"))
    return render_template("detail.html", s=student)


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
