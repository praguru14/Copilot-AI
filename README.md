# Personal learning edition (V4 Lite)

A simple local study app: 24 weeks, 144 sessions, SQLite progress, notes, revision flags, project gates and optional Ollama tutor. No Docker, PostgreSQL, login, RAG or agent dependencies. Main branch retains V8.1.

## One-click Windows start

After cloning or extracting the branch ZIP, double-click `start.bat`. It creates the virtual environment and installs dependencies on first launch. Open http://127.0.0.1:8000. Python must already be installed.

## Windows quick start

Install Python 3.10+ and Git. Clone into a separate folder:

```powershell
git clone -b local-learning https://github.com/praguru14/Copilot-AI.git Copilot-AI-Learning
cd Copilot-AI-Learning
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

Open http://127.0.0.1:8000. No AI model is required for ordinary study. On subsequent days just run the last command from the folder. Stop with Ctrl+C.

## Optional AI tutor

Install Ollama from https://ollama.com/download and run ollama pull qwen2.5:3b. Keep Ollama running. The tutor is optional and does not prevent normal study if unavailable.

```mermaid
flowchart LR
    B[Browser] --> F[FastAPI localhost]
    F --> S[(SQLite progress)]
    F --> C[Curriculum]
    F -->|Optional tutor| O[Ollama]
```

## Daily study

Resume the next lesson, read theory, try the example, complete the lab and DSA practice, answer recall questions, save notes and mark confidence. Export progress regularly. Stop the app before copying academy.sqlite3. Separate clones have separate databases; import an exported progress JSON if needed. Initial packages and optional model downloads need internet. Keep the app on localhost; no authentication. Runtime testing of this branch is pending.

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


## Career mastery upgrade

24 weeks, 144 days: 90 minutes AI, 60 minutes DSA, 30 minutes backend/career. Five named DSA problems per week (120 distinct problems), plus 24 revision days. Start with Java arrays and hashing, progress through graphs and DP, then mixed timed problems. Search the named problems on your preferred coding platform; no paid subscription is required by the academy itself (individual platform problems may be restricted). Hints are pattern-level, not full solutions. Record independent solutions, complexity and edge cases. The revision queue lists attempted and assisted problems.

Daily backend/career tasks cover Java, Spring, SQL, security, testing, distributed systems, system design, AI architecture, portfolio, resume, applications and follow-ups. Separate SQLite career_progress table preserves existing AI progress. Save practice explicitly before changing days. The practice JSON export is a record only; for full restorable backups stop the server and copy academy.sqlite3. No automatic code execution, job applications or readiness guarantee.

```mermaid
flowchart LR
    D[Daily lesson] --> A[90 min AI]
    D --> S[60 min DSA]
    D --> C[30 min career]
    S --> R[Revision queue]
    A --> DB[(SQLite)]
    S --> DB
    C --> DB
```

Upgrade: stop app, back up SQLite, git pull origin local-learning, double-click start.bat. No new dependencies. Runtime and browser tests pending.
