# Applied AI Engineering Academy — SQLite edition
[Self Assessment](self-assessment/README.md) · January–March 2027 · 90 minutes a day. Start the app and select **Self Assessment** or open http://127.0.0.1:8000/self-assessment.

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


## Architecture (V4)

```mermaid
flowchart TD
    UI[Learning dashboard] --> API[FastAPI localhost:8000]
    API --> DB[(SQLite lessons and progress)]
    API --> OL[Ollama localhost:11434]
    OL --> LLM[Qwen 2.5 3B]
```

## Tutor request flow

```mermaid
sequenceDiagram
    participant U as Learner
    participant D as Dashboard
    participant A as FastAPI
    participant S as SQLite
    participant O as Ollama
    U->>D: Select lesson, mode and question
    D->>A: POST /api/tutor/chat
    A->>S: Retrieve lesson context
    S-->>A: Lesson theory and code
    A->>O: Chat request with recent history
    O-->>A: Generated answer
    A-->>D: Answer and model
    D-->>U: Display response
```

## Quick start (Windows, PowerShell)

For a fresh checkout:

```powershell
git clone https://github.com/praguru14/Copilot-AI.git
cd Copilot-AI
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
ollama pull qwen2.5:3b
.\.venv\Scripts\python.exe app.py
```

Install Python 3.10+ and Ollama first. Keep Ollama running; if needed, run `ollama serve` in a separate terminal. Open http://127.0.0.1:8000 and scroll to the tutor. For an existing checkout, use `git pull origin main` instead of cloning.

## Troubleshooting

- Tutor unavailable: check Ollama is running and the selected model is installed with `ollama list`.
- Database unavailable: start FastAPI from the project directory and open the localhost URL, not the HTML file directly.
- Slow inference: use a smaller installed model by setting OLLAMA_MODEL before starting the app.
- API documentation: http://127.0.0.1:8000/docs

## Version roadmap

| Version | Scope | Status |
| --- | --- | --- |
| V1–V3 | Curriculum, dashboard, SQLite persistence | Implemented |
| V4 | Local Ollama tutor | Implemented; live inference not yet tested |
| V5 | RAG and document retrieval | Implemented; runtime testing pending |
| V6 | Personalized agents | Implemented; runtime testing pending |
| V7 | Interviews and assessments | Implemented; runtime testing pending |
| V8 | Production deployment | Deployment scaffolding implemented; validation pending |

## Documentation policy for future releases

Every version should update this README with prerequisites, installation and upgrade commands, run instructions, architecture and request-flow Mermaid diagrams, configuration, troubleshooting, migration or backup requirements, and known limitations/testing status. Keep previous capabilities documented and distinguish planned features from implemented ones.


## V5 — Local RAG and knowledge library

V5 adds semantic retrieval over the 24-week curriculum and uploaded PDF, TXT and Markdown files. The tutor displays retrieved passages with source labels, chunk numbers and cosine similarity. PDF labels include page numbers. Model-generated citations are not independently validated.

### Upgrade and run (Windows PowerShell)

Stop the application and back up academy.sqlite3 first.

```powershell
git pull origin main
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
ollama pull qwen2.5:3b
ollama pull nomic-embed-text
.\.venv\Scripts\python.exe app.py
```

For a fresh install follow the V4 quick start first, also pulling nomic-embed-text before using retrieval. On macOS/Linux replace the Python executable with .venv/bin/python. Keep Ollama running. Open http://127.0.0.1:8000. Click Index curriculum, optionally upload documents, and ask the tutor a question with retrieval enabled. First retrieval also indexes the curriculum automatically. Disable retrieval to use V4 chat without embeddings.

### V5 architecture

```mermaid
flowchart TD
    UI[Dashboard and knowledge library] --> API[FastAPI]
    API --> P[PDF or text extraction]
    C[Curriculum JSON] --> CH[Overlapping chunks]
    P --> CH
    CH --> E[Ollama embedding model]
    E --> V[(SQLite vector storage)]
    API --> Q[Question embedding]
    Q --> E
    Q --> R[Cosine similarity search]
    V --> R
    R --> G[Top five passages and lesson context]
    G --> L[Ollama chat model]
    L --> API
    API --> UI
```

### Retrieval sequence

```mermaid
sequenceDiagram
    participant U as Learner
    participant A as FastAPI
    participant E as Ollama embeddings
    participant S as SQLite
    participant L as Ollama chat
    U->>A: Upload document or index curriculum
    A->>A: Extract text and split chunks
    A->>E: Embed chunks
    E-->>A: Vectors
    A->>S: Store text and vectors
    U->>A: Ask question with RAG enabled
    A->>E: Embed question
    E-->>A: Query vector
    A->>S: Read indexed vectors
    A->>A: Rank by cosine similarity
    A->>L: Question and retrieved passages
    L-->>A: Answer
    A-->>U: Answer and source excerpts
```

### API and configuration

- POST /api/rag/index: index curriculum (idempotent for unchanged curriculum and model).
- GET /api/rag/documents: list indexed sources.
- POST /api/rag/documents: multipart file upload.
- DELETE /api/rag/documents/{doc}: delete uploaded source for current embedding model.
- POST /api/rag/search: JSON question, returns ranked excerpts.
- POST /api/tutor/chat: set rag=true to retrieve passages.
- OLLAMA_MODEL defaults to qwen2.5:3b; OLLAMA_EMBED_MODEL defaults to nomic-embed-text. Changing embedding models requires reindexing and reuploading documents.

### Storage, troubleshooting and limitations

SQLite automatically creates rag_chunks without replacing existing progress. Back up the database to preserve indexed documents; progress JSON alone does not include them. Original uploaded files are not retained, only extracted text and vectors. Keep your own originals. Limits: 5 MB per file, 100 PDF pages, 500 chunks per indexing operation. Scanned PDFs need external OCR. Retrieval uses exact cosine ranking over SQLite JSON vectors, not an approximate nearest-neighbor index; intended for small local libraries. Similarity is not a calibrated confidence score. Retrieved content is untrusted; prompt instructions reduce but do not eliminate injection risk. No authentication; keep services local. If embedding fails, check ollama list and install the embedding model. Initial model and package downloads require internet. Live model, browser and migration testing remain pending. Old ZIP remains V3; use current repository files.


## V6 — Personal learning agent and MCP

The bounded LangGraph workflow assesses saved progress, prioritizes weak lessons, schedules revision and unfinished lessons, and optionally asks Ollama for coaching and a coding challenge. Default plan: six calendar days, 180 minutes per day, 40% coding/DSA, 20% revision when weak topics exist, remainder learning. Regenerate after saving progress. No automatic notifications or background scheduling. Plans are generated on demand and not persisted.

### Upgrade and run

Stop the server and back up academy.sqlite3. Python 3.10+ is required.

```powershell
git pull origin main
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

Fresh installation: follow V4/V5 setup including both Ollama models. macOS/Linux use .venv/bin/python. Open http://127.0.0.1:8000 and find Personal learning agent. Choose minutes and days, optionally enable AI coaching, and generate. Rule-based planning does not require Ollama.

### Agent architecture

```mermaid
flowchart TD
    UI[Learning dashboard] --> API[FastAPI agent endpoint]
    API --> A[LangGraph assess]
    DB[(SQLite progress and lessons)] --> A
    A --> P[Prioritize and schedule]
    P --> C[Coaching node]
    C -->|Optional| O[Local Ollama]
    O --> C
    C --> R[Plan and workflow trace]
    R --> UI
    MCP[MCP stdio server] --> DB
    MCP --> P
```

### Request flow

```mermaid
sequenceDiagram
    participant U as Learner
    participant A as FastAPI
    participant G as LangGraph
    participant S as SQLite
    participant O as Ollama
    U->>A: POST agent plan
    A->>G: Invoke workflow
    G->>S: Read progress and confidence
    S-->>G: Lesson records
    G->>G: Prioritize weak topics and allocate time
    opt AI coaching enabled
        G->>O: Request coaching
        O-->>G: Advice
    end
    G-->>A: Plan, summary, trace
    A-->>U: Display plan
```

### MCP setup

The read-only MCP server exposes learning_progress, weak_topics and study_plan. It runs over stdio, separately from the web app. Configure a compatible MCP client with the absolute paths for your installation:

```json
{
  "mcpServers": {
    "academy": {
      "command": "C:/path/to/Copilot-AI/.venv/Scripts/python.exe",
      "args": ["C:/path/to/Copilot-AI/mcp_server.py"]
    }
  }
}
```

The client starts the process. For macOS/Linux use the absolute .venv/bin/python path. MCP is not an external network service and the dashboard does not call MCP; both interfaces share the same scheduling functions.

### APIs and limitations

- GET /api/agent/weak returns flagged or low-confidence lessons.
- POST /api/agent/plan accepts minutes (30–360), days (1–14), use_ai (boolean).
- No schema migration is required for V6; existing SQLite progress is reused.
- Scheduling is deterministic, not autonomous LLM tool selection. Weak topics cycle through the plan; plans may repeat lessons and do not account for holidays or prerequisites beyond curriculum order.
- If AI coaching fails, disable it and regenerate. Check Ollama and model installation for AI mode.
- MCP tools expose study progress to the configured client, which may transmit it externally; use a trusted client.
- Runtime, browser, live Ollama and MCP client tests remain pending. Old ZIP remains V3.


## V7 — Interview and assessment studio

Six tracks: Java, Spring Boot, DSA, SQL, GenAI/LLM and system design. Each starts with two curated questions. Submit a written answer or code explanation to the local Ollama evaluator. Four rubric dimensions (correctness, depth, clarity, tradeoffs) each score 0–5; sum multiplied by five yields a score out of 100. Feedback and reference points are displayed. Attempts persist in SQLite. The overall practice score is the unweighted mean of attempted category averages; coverage is reported separately. It is not a validated job-readiness or hiring prediction.

### Upgrade and run (Windows PowerShell)

Stop the app and back up academy.sqlite3.

```powershell
git pull origin main
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

For a fresh installation follow V4/V5 prerequisites and model downloads. On macOS/Linux use .venv/bin/python. Keep Ollama running. Open http://127.0.0.1:8000, find Interview and assessment studio, select a track, click New question, enter an answer and click Evaluate answer. No new model or dependencies are required beyond V6.

### Architecture

```mermaid
flowchart TD
    U[Interview studio] --> A[FastAPI]
    A --> B[Curated question bank]
    A --> E[Rubric evaluator]
    B --> E
    E --> O[Local Ollama JSON response]
    O --> V[Validate rubric scores]
    V --> S[(SQLite interview attempts)]
    S --> H[Category averages and coverage]
    V --> U
    H --> U
```

### Assessment request flow

```mermaid
sequenceDiagram
    participant U as Learner
    participant A as FastAPI
    participant B as Question bank
    participant O as Ollama
    participant S as SQLite
    U->>A: GET interview question
    A->>B: Select question
    A-->>U: Question and ID
    U->>A: POST answer and question ID
    A->>B: Resolve reference points
    A->>O: Evaluate answer with rubric
    O-->>A: JSON scores and feedback
    A->>A: Validate and calculate score
    A->>S: Save attempt
    A-->>U: Score and feedback
    U->>A: GET interview history
    A->>S: Aggregate category scores
    A-->>U: History and coverage
```

### API, storage and troubleshooting

- GET /api/interview/question?category=ai: random curated question in selected track.
- POST /api/interview/evaluate: JSON question_id and answer (up to 12000 characters).
- GET /api/interview/history: recent 100 attempts and all-time category aggregates.
- The interview_attempts table is created automatically; existing progress is retained. Database backups include answers and evaluations; progress JSON does not.
- If evaluation fails, check Ollama and retry. Invalid model JSON is rejected without storing a score.
- Coding submissions are reviewed as text, not executed or sandbox-tested. No timed exam, dynamic question generation or calibrated readiness score yet. Scores can be inconsistent or manipulated by prompt injection; verify feedback independently.
- Runtime, browser and live inference tests remain pending. Keep the server local; answers are stored unencrypted in SQLite. Old ZIP remains V3.


## V8 — Deployment and operations

Optional PostgreSQL 16 backend, Docker Compose, single-owner HTTP Basic authentication, request logging, Prometheus metrics, health endpoints, migration utility and GitHub Actions smoke-test workflow. SQLite remains the default for offline local use. This is a deployment foundation, not a certified production or multi-user system.

### Local upgrade

Stop the app, back up academy.sqlite3, then:

```powershell
git pull origin main
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

Use the V5 Ollama model setup. No database migration is needed to stay on SQLite.

### Docker deployment

Install Docker with Compose. Copy .env.example to .env and fill in unique passwords (PostgreSQL password must be URL-safe alphanumeric; owner password at least 12 characters). Never commit .env.

```powershell
Copy-Item .env.example .env
# Edit .env before continuing
docker compose up -d --build
docker compose exec ollama ollama pull qwen2.5:3b
docker compose exec ollama ollama pull nomic-embed-text
docker compose logs -f academy
```

Open http://localhost:8000 and sign in using the configured owner credentials. Docker uses fresh PostgreSQL storage by default. Models and database persist in named volumes. Stop with docker compose down (do not use -v unless intentionally deleting data). Docker Ollama defaults to CPU; GPU configuration is host-specific.

### Architecture

```mermaid
flowchart TD
    B[Browser] --> A[FastAPI owner authentication]
    A --> D[(PostgreSQL or SQLite)]
    A --> O[Ollama chat and embeddings]
    A --> L[Request logs and Prometheus metrics]
    A --> H[Health endpoints]
    CI[GitHub Actions] --> T[SQLite and PostgreSQL smoke tests]
    CI --> I[Docker build]
```

### Request flow

```mermaid
sequenceDiagram
    participant B as Browser
    participant A as FastAPI middleware
    participant D as Database
    participant O as Ollama
    B->>A: Request with owner credentials
    A->>A: Authenticate and check origin
    alt Unauthorized
        A-->>B: 401 or 403
    else Authorized
        A->>D: Read or write application data
        opt AI request
            A->>O: Local model request
            O-->>A: Model response
        end
        A->>A: Record latency and status
        A-->>B: Response
    end
```

### SQLite to PostgreSQL migration

Keep an untouched backup. Start with a fresh target database and stop concurrent application writes. Set DATABASE_URL to the target PostgreSQL connection string in a trusted environment, then run python migrate_sqlite.py /absolute/path/to/academy.sqlite3. The script initializes curriculum and copies progress, projects, RAG chunks and interview attempts transactionally; it refuses nonempty target tables. The target must be reachable from the migration process (Compose does not publish the DB port by default; use a trusted process on its network or a separately reachable database). Verify counts and application behavior before switching. Migration has not yet been executed in this environment.

### Configuration and monitoring

DATABASE_URL selects PostgreSQL; ACADEMY_DB selects SQLite path. ACADEMY_HOST defaults to loopback; non-loopback requires ACADEMY_PASSWORD. ACADEMY_USER defaults to owner. ACADEMY_ORIGIN controls browser write-origin checks. OLLAMA_URL defaults to local Ollama. GET /health/live is public, /health/ready checks the DB, /metrics exposes request counters and latency (owner authentication when enabled). CI runs smoke tests and Docker builds; it does not deploy.

### Cloud deployment checklist

Use a private VM or managed container host, persistent database and model volumes, HTTPS reverse proxy, firewall and restricted access. Keep the Compose port loopback-bound; configure ACADEMY_ORIGIN to the public HTTPS origin and proxy to localhost:8000. Do not expose Ollama or PostgreSQL directly. HTTP Basic is single-owner only, not role-based access or tenant isolation. TLS termination, rate limiting, secret rotation, backup scheduling, external monitoring and actual cloud provisioning remain operator responsibilities. MCP is a separate trusted local process and does not use HTTP authentication. No cloud resources have been provisioned. CI, migration, Docker and live model tests are pending verification. Old ZIP remains V3.


## V8.1 — Stabilization

Fixed repeated new lessons in adaptive plans, database-neutral dashboard status, malformed progress import handling, and read-only migration source validation. Expanded automated regression coverage for mocked embeddings and interview evaluation, invalid progress, origin checks, metrics and scheduling. V8 CI reported success before these changes; V8.1 results must be checked separately.

### Upgrade and test

Stop the application, back up the database, then run:

```powershell
git pull origin main
.\.venv\Scripts\python.exe -m pip install -r requirements.txt httpx
.\.venv\Scripts\python.exe -m unittest discover -s tests
.\.venv\Scripts\python.exe app.py
```

Run tests only against a disposable database; unset DATABASE_URL for isolated SQLite tests. CI uses disposable PostgreSQL. Docker users rebuild with docker compose up -d --build.

```mermaid
flowchart TD
    C[Commit] --> T[SQLite and PostgreSQL regression tests]
    T --> B[Docker build]
    B --> M[Manual browser and live Ollama checks]
    M --> R[Release readiness review]
```

Manual gates: verify progress survives restart, tutor answers with and without RAG, document upload and deletion, agent plan, interview scoring, MCP client connection, database migration on a copy, and Docker restart persistence. Live model and browser tests are not replaced by mocked tests. No multi-user isolation or public cloud deployment is claimed.
