# Student CRUD App

A Flask + SQLite web app for managing student records: admin login, add, view, edit, delete, search with match highlighting, filters, starring and CSV export.

## Run locally
```bash
python -m venv venv
venv\Scripts\activate      # Windows  (macOS/Linux: source venv/bin/activate)
pip install -r requirements.txt
python app.py
```
Open http://127.0.0.1:5000 and sign in. The default login is `admin` / `admin123`.

## Set your own admin login (recommended)
```powershell
$env:ADMIN_USERNAME="yourname"
$env:ADMIN_PASSWORD="a-strong-password"
python app.py
```
(macOS/Linux: `export ADMIN_PASSWORD=...`.) For deployment also set `FLASK_DEBUG=0` and `SECRET_KEY`.

## Structure
```
app.py            routes, auth, CSRF, validation, database
templates/        base, index, form, detail, login
static/           style.css, app.js
```
