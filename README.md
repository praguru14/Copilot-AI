# Applied AI Engineering Academy — SQLite edition
Single-user local app. Python 3.10+ required. From this folder:

    python -m venv .venv

Windows: `.venv\Scripts\python -m pip install -r requirements.txt` then `.venv\Scripts\python app.py`.
macOS/Linux: `.venv/bin/python -m pip install -r requirements.txt` then `.venv/bin/python app.py`.

Open http://127.0.0.1:8000. Initial dependency installation requires internet; the dashboard then works offline. Stop with Ctrl+C. The database is created automatically. Keep the folder writable.

Migration: export progress from the old HTML app, then import that JSON using the new dashboard. Export regular backups or stop the server and copy academy.sqlite3. Use one browser tab at a time: saves replace the single user's progress snapshot. No authentication; do not expose this server to a network. API docs: http://127.0.0.1:8000/docs. Curriculum is seeded into SQLite; the frontend retains its original embedded lesson content. Adaptive exams are not implemented. External models and course dependencies still require setup.


## V4 — Local AI tutor

Install Ollama from https://ollama.com/download and run:

```sh
ollama pull qwen2.5:3b
```

Keep Ollama running (use `ollama serve` if it is not already running). Start the academy as above, then open the tutor panel at the bottom of the dashboard. The default model is qwen2.5:3b; set the OLLAMA_MODEL environment variable before starting Python to use another installed model. Initial model download requires internet; inference uses localhost. The tutor receives the selected lesson and recent chat messages, not personal notes. Chat history is temporary and clears on reload. Model output can be incorrect; verify code and technical claims. No paid API key is required. The old ZIP in this repository is V3; use the current source files instead.

API: GET /api/tutor/status and POST /api/tutor/chat. No authentication; keep both services local.
