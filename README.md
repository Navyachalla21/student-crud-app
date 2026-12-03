# Student CRUD App

A Flask + SQLite web app for managing student records: add, view, edit, search (with match highlighting), star and delete.

## Run locally
```bash
python -m venv venv
venv\Scripts\activate      # Windows  (macOS/Linux: source venv/bin/activate)
pip install -r requirements.txt
python app.py
```
Open http://127.0.0.1:5000. The SQLite database (`students.db`) is created automatically on first run.

## Structure
```
app.py            routes, validation, database
templates/        base.html, index.html, form.html
static/           style.css, app.js
requirements.txt  .gitignore  README.md
```
