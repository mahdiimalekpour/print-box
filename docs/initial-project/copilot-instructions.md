<!-- Copilot instructions for working in the PrintBox project -->

# Quick orientation

This is a small Flask app (app factory pattern) that accepts file uploads from a public form and exposes a simple admin UI. Focus on the following files when you need immediate context:

- `run.py` — entry point for local dev (`create_app()` is called here).
- `create_db.py` — helper that calls `db.create_all()` to create tables.
- `config.py` — central configuration; honors `DATABASE_URL` and `SECRET_KEY` env vars.
- `app/__init__.py` — app factory and `db = SQLAlchemy()` instance.
- `app/models.py` — all SQLAlchemy models and relationships.
- `app/routes.py` — main Blueprint (`main`) that contains public + admin routes.
- `app/static/uploads` — where uploaded files are saved.
- `app/templates` — Jinja templates (note: templates are RTL/Persian; `index.html` uses Tailwind + Alpine).

**Why this structure**: the app uses an app-factory (`create_app`) so components can be created/configured before being imported. Models import `db` from `app` (i.e., `from app import db`) so ensure `db` exists before importing models elsewhere.

**Important conventions & patterns**

- App factory: modify `create_app()` in `app/__init__.py` for app-level changes (register blueprints, extensions).
- Models registration: `app/__init__.py` imports `app.models` inside an `app.app_context()` so SQLAlchemy model metadata is available. When adding new models, follow the pattern in `app/models.py` and keep relationships declared there.
- Blueprint: `app/routes.py` defines `main = Blueprint('main', __name__)` and is registered in `create_app()`; add new routes to this blueprint or create a new blueprint and register it in `create_app()`.
- Uploads: file uploads are saved to `current_app.root_path + '/static/uploads'` in `app/routes.py`. Use `werkzeug.utils.secure_filename()` as done already.
- Tracking codes: order tracking codes are generated with `uuid` in `app/routes.py` (pattern: `PB-<4digits>`). Keep similar logic for uniqueness.
- DB creation: the repo currently uses `create_db.py` to call `db.create_all()` (no migration commands wired). Although `Flask-Migrate` is in `requirements.txt`, migrations are not configured — prefer using `create_db.py` unless you add migration setup.

**Run / dev workflow**

- Install deps: `pip install -r requirements.txt`.
- Run dev server: `python run.py` (this runs Flask with `debug=True` on port 5000).
- Create DB schema locally: set `DATABASE_URL` (if needed) and run:

  ```powershell
  $env:DATABASE_URL='postgresql://postgres:12345678@localhost:5432/printbox_db'; python create_db.py
  ```

- Alternatively set `SECRET_KEY` and `DATABASE_URL` in your environment before running `run.py`.

**Edge cases and gotchas discovered**

- `config.py` contains a default Postgres URL — change it in production or via `DATABASE_URL`.
- Templates are RTL (Persian). UI changes may use Tailwind/Alpine in `index.html` and plain Jinja in `app/templates/admin`.
- `requirements.txt` lists `Flask-Migrate` but the project does not call `Migrate()` or expose migration CLI; if you enable migrations, wire it in `create_app()` and add `migrations/`.
- The `app/utils.py` file exists but is empty — a good place for shared helpers (e.g., upload helpers, tracking-code helpers, auth utilities).

**Making common edits**

- To add a new admin page: add a route to `app/routes.py` under the `/admin/*` path and place the template in `app/templates/admin/`.
- To add a DB model: add class to `app/models.py`, then run `python create_db.py` (or implement and use Flask-Migrate).
- To change how uploads are stored: update the `upload_folder` path in `app/routes.py` and ensure `static/uploads` exists and is writable.

**Safety / security notes**

- Uploaded files are saved with `secure_filename()` but there is no file type or size validation. When adding features, add strict validation and storage isolation.
- Passwords in `Admin` model are stored as `password_hash`. Use a proper hashing utility if adding signup/login flows.

If something above is unclear or you'd like more detail (migrations setup, CI commands, or a coding style guide), tell me which area to expand. I'm ready to merge or update this file with your preferences.
