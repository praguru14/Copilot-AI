# Applied AI Engineering Academy — SQLite edition
Single-user local app. Python 3.10+ required. From this folder:

    python -m venv .venv

Windows: `.venv\Scripts\python -m pip install -r requirements.txt` then `.venv\Scripts\python app.py`.
macOS/Linux: `.venv/bin/python -m pip install -r requirements.txt` then `.venv/bin/python app.py`.

Open http://127.0.0.1:8000. Initial dependency installation requires internet; the dashboard then works offline. Stop with Ctrl+C. The database is created automatically. Keep the folder writable.

Migration: export progress from the old HTML app, then import that JSON using the new dashboard. Export regular backups or stop the server and copy academy.sqlite3. Use one browser tab at a time: saves replace the single user's progress snapshot. No authentication; do not expose this server to a network. API docs: http://127.0.0.1:8000/docs. Curriculum is seeded into SQLite; the frontend retains its original embedded lesson content. Local AI tutor and adaptive exams are not implemented. External models and course dependencies still require setup.
