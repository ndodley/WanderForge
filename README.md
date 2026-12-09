# 🧭 WanderForge

[![CI](https://github.com/ndodley/WanderForge/actions/workflows/ci.yml/badge.svg)](https://github.com/ndodley/WanderForge/actions/workflows/ci.yml)
![Python 3.14](https://img.shields.io/badge/Python-3.14-3776AB?logo=python&logoColor=white)
![Django 6.1](https://img.shields.io/badge/Django-6.1-092E20?logo=django&logoColor=white)
![React 19](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)
![LangGraph](https://img.shields.io/badge/LangGraph-1.2-1C3C3C?logo=langchain&logoColor=white)
![PostgreSQL 18 + pgvector](https://img.shields.io/badge/PostgreSQL-18%20%2B%20pgvector-4169E1?logo=postgresql&logoColor=white)

An agentic AI travel planner. Describe a trip, for example *"4 days in Kyoto for 2 people, $1,500, we love temples and street food"*, and an AI agent researches it with real tools (weather forecast, your own travel guides, a budget calculator), writes a day-by-day itinerary that fits your budget, and saves it. Then change it in plain English: *"make day 2 cheaper"*.

> Click any section below to expand it.

<details open>
<summary><h2>✨ Highlights</h2></summary>

| | |
|---|---|
| 🤖 **Real agent, not one prompt** | A LangGraph loop: the model calls tools, the plan is validated and budget-checked, and it loops back to fix problems |
| 📚 **RAG over your own guides** | Upload a PDF travel guide; it's chunked, embedded locally (Hugging Face) and searched with pgvector. Plans cite their sources |
| 🔁 **Edit in plain English** | "Swap the museum on day 1 for something outdoors" revises only what you asked |
| ⚡ **Live progress** | Server-Sent Events stream each agent step to the UI as it happens |
| 🛡️ **Guardrails** | Input checks, prompt-injection detection, an off-topic classifier for edits and output checks. 10/10 attack cases blocked |
| 💰 **Cost control** | Every AI run is metered in tokens and dollars, with hourly and daily limits per user |
| 🔍 **Tracing** | Optional LangSmith traces of every run, linked from Django admin |
| ✅ **Tested** | 100 backend + 15 frontend tests, an eval suite (96–98% of checks pass) and CI with a Docker build on every PR |
| 🐳 **One command** | `docker compose up --build` runs the database, API and web app |

</details>

<details open>
<summary><h2>📸 Screenshots</h2></summary>

Click a page to see its screenshot.

<details open>
<summary><b>🏠 1. Home (signed out)</b></summary>
<br>

The landing page explains the idea in three steps (tell us your trip → the agent plans it → save and share), with **Get started** and **Log in** buttons.

<p align="center">
  <img width="820" alt="Home page when signed out, with Get started and Log in buttons" src="https://github.com/user-attachments/assets/4f954300-cb1a-4040-b922-8ef5fbdbba90" />
</p>

</details>

<details>
<summary><b>👋 2. Home (signed in)</b></summary>
<br>

The buttons change to **Plan a trip** and **Explore trips**, and the menu adds Explore, Plan a trip, My Trips, Favorites and My Guides.

<p align="center">
  <img width="820" alt="Home page when signed in, with Plan a trip and Explore trips buttons" src="https://github.com/user-attachments/assets/3aa2dcd3-3375-4ec6-8d84-f4d84f27c329" />
</p>

</details>

<details>
<summary><b>🔐 3. Log in</b></summary>
<br>

Email and password. The access token is kept in memory and the refresh token in an httpOnly cookie, so you stay logged in after a page refresh.

<p align="center">
  <img width="820" alt="Log in page with email and password fields" src="https://github.com/user-attachments/assets/49b5d49d-8061-419c-aa0c-970e065b29bb" />
</p>

</details>

<details>
<summary><b>📝 4. Create your account</b></summary>
<br>

Username (shown on your public trips and reviews), email and password.

<p align="center">
  <img width="820" alt="Create your account page" src="https://github.com/user-attachments/assets/06495834-62d8-4164-96be-2f7ec964820a" />
</p>

</details>

<details>
<summary><b>❤️ 5. Favorites</b></summary>
<br>

Trips you saved with ♥, your own or other travelers' public trips.

<p align="center">
  <img width="820" alt="Favorites page listing saved trips" src="https://github.com/user-attachments/assets/f4e59246-3c6f-408d-969f-c105ee09a123" />
</p>

</details>

<details>
<summary><b>📚 6. My Guides (RAG)</b></summary>
<br>

Upload a PDF travel guide (up to 10 MB) with its title, destination, source link and license. Each one is split into passages and embedded locally; here the Kyoto Wikivoyage guide has 23 pages and 90 passages. The agent searches them while planning and cites the pages it used.

<p align="center">
  <img width="820" alt="My Guides page with uploaded PDF travel guides" src="https://github.com/user-attachments/assets/9a5c8525-16ab-4633-a071-f8e73705a2d6" />
</p>

</details>

<details>
<summary><b>🧳 7. My Trips</b></summary>
<br>

Every trip you've planned, newest first, with its budget and whether it's public or private.

<p align="center">
  <img width="820" alt="My Trips page showing a grid of planned trips" src="https://github.com/user-attachments/assets/0f5f1d13-508b-4c33-8cc8-03d0705ef2f5" /><br>
  <img width="820" alt="More trips on the My Trips page" src="https://github.com/user-attachments/assets/1d12a499-1574-47f6-9035-4390a0512039" />
</p>

</details>

<details>
<summary><b>🌍 8. Explore</b></summary>
<br>

Public trips shared by all WanderForge travelers, with who shared them and their average rating.

<p align="center">
  <img width="820" alt="Explore page with public trips from other travelers" src="https://github.com/user-attachments/assets/16bd6427-75d9-4a8d-99e5-2892c45d028b" />
</p>

</details>

<details>
<summary><b>🗺️ 9. Plan a trip</b></summary>
<br>

Destination, days, travelers, budget, optional start date, interests (type them or click the quick-add chips) and the AI model to use. If the chosen model is busy, a backup model takes over. The note under the button shows your AI allowance: today's spend and the plans left this hour.

<p align="center">
  <img width="820" alt="Empty Plan a trip form" src="https://github.com/user-attachments/assets/1820dcff-1ce8-403e-8e1c-8b2993ad4d70" />
</p>

</details>

<details>
<summary><b>✍️ 10. Plan a trip (filled in)</b></summary>
<br>

Ready to send to the agent: 4 days in Hyderabad for 4 travelers, $5,000, starting January 13, 2027.

<p align="center">
  <img width="820" alt="Plan a trip form filled in" src="https://github.com/user-attachments/assets/7a1acd8d-7389-4762-9161-5254e2850aa5" />
</p>

</details>

<details open>
<summary><b>🤖 11. Planning in progress</b></summary>
<br>

While the agent works, the page streams each step live (Server-Sent Events). Here it asks the model, checks the Hyderabad forecast, adds up the costs ($3,240 of $5,000, within budget) and asks the model again to finish and submit the plan. If you've uploaded a guide for the destination, guide searches show up here too.

<p align="center">
  <img width="820" alt="Live progress while the agent plans the trip" src="https://github.com/user-attachments/assets/97a50f96-fef5-4770-aa11-9646aeb8ff28" />
</p>

</details>

<details>
<summary><b>📅 12. Trip detail</b></summary>
<br>

The finished trip, saved automatically. From top to bottom:

- **Title and actions:** Favorite, Make public / Make private and Delete, plus the model that planned it (gpt-6-luna)
- **Summary** written by the agent, with your interests as tags
- **Budget:** $3,390 estimated of $5,000, $1,610 left, and whether the trip is private or public
- **Change this trip:** plain-English edits like "Make day 2 cheaper", with one-click suggestions and the edits left this hour
- **Itinerary:** each day has a theme, date, daily cost, weather forecast and a practical tip, then morning, afternoon and evening activities with category, neighborhood, cost and description

<p align="center">
  <img width="820" alt="Trip detail: summary and budget" src="https://github.com/user-attachments/assets/d7269091-a2d2-42df-a78b-ebb3c6578d37" /><br>
  <img width="820" alt="Trip detail: itinerary" src="https://github.com/user-attachments/assets/f69ba8fc-bb46-4f7a-944b-f5d5a15ba7ca" /><br>
  <img width="820" alt="Trip detail: itinerary continued" src="https://github.com/user-attachments/assets/70c65455-9a53-476a-83cb-209a1d67c61b" /><br>
  <img width="820" alt="Trip detail: more days" src="https://github.com/user-attachments/assets/e18cf842-ee2c-4c43-8622-e69aa62c1cdb" /><br>
  <img width="820" alt="Trip detail: end of the itinerary" src="https://github.com/user-attachments/assets/508624f6-4d51-4583-a16e-5a616ca79dc4" />
</p>

</details>

<details>
<summary><b>⭐ 13. Reviews and sources</b></summary>
<br>

A Kyoto trip planned with an uploaded Wikivoyage guide. Activities cite the page they came from ("Kyoto Wikivoyage, p. 19"), and **Sources** lists each guide with its page, link and license. Below it, other travelers can rate a public trip 1–5 ★ and leave a comment.

<p align="center">
  <img width="820" alt="Trip detail with Sources and Reviews sections" src="https://github.com/user-attachments/assets/4d191189-55fc-4746-8513-f0d745fbd798" />
</p>

</details>

</details>

<details>
<summary><h2>🧩 Features</h2></summary>

| Feature | Description |
|---|---|
| **Plan a trip** | Destination, days (1–14), travelers, budget, start date, interests and the AI model to use |
| **Live agent progress** | See each step (model call, weather lookup, guide search, budget check) while the plan is built |
| **Itinerary** | Days with morning, afternoon and evening activities, locations, estimated costs and the weather forecast |
| **Budget tracking** | Estimated total vs your budget: "$474 of $1,200" or "$50 over budget" |
| **Change this trip** | Plain-English edits to a saved trip, with the same live progress |
| **My guides (RAG)** | Upload PDF travel guides; the agent searches them and shows which passages it used |
| **Model choice + fallback** | OpenAI or Gemini; if the chosen model fails, the next one in the list takes over |
| **AI usage note** | Shows how many plans and edits you have left today, turning yellow near the limit and red at it |
| **Share, explore, favorite, review** | Trips are private by default; public trips can be browsed, favorited and rated 1–5 ★ |
| **Secure login** | Email + password with hybrid JWT (see Design decisions) |

</details>

<details open>
<summary><h2>⚙️ How it works</h2></summary>

```mermaid
flowchart LR
    UI["React app<br/>(TypeScript + Tailwind)"] -- "REST + SSE" --> API["Django REST API"]
    API --> G["LangGraph agent"]
    G --> LLM["OpenAI / Gemini<br/>(with fallback)"]
    G --> T1["get_weather<br/>(Open-Meteo)"]
    G --> T2["search_my_guides<br/>(RAG)"]
    G --> T3["calculate_budget"]
    T2 --> DB[("PostgreSQL 18<br/>+ pgvector")]
    API --> DB
    G -. "optional traces" .-> LS["LangSmith"]
```

### 🔁 The agent loop

```mermaid
flowchart TD
    S([Trip request]) --> IN["Input guardrails<br/>(injection, links, ranges)"]
    IN --> M["call_model<br/>the LLM decides: call a tool or submit a plan"]
    M -- "tool calls" --> T["run_tools<br/>weather · guides · budget"]
    T -- "results" --> M
    T -- "plan submitted<br/>in the same reply" --> V
    M -- "plan submitted" --> V["validate_plan<br/>right number of days, output guardrails"]
    M -- "no tool, no plan" --> N["nudge<br/>'please submit the plan'"] --> M
    V -- "problems" --> M
    V -- "ok" --> B["check_budget"]
    B -- "over budget<br/>(max 2 fixes)" --> M
    B -- "fits, or 2 fixes used" --> F["finish"] --> SAVE([Save Trip → Days → Activities])
```

1. **Guardrails first.** The request is checked before any tokens are spent (prompt-injection phrases, links, budget and date ranges). Edits also pass a small classifier that rejects off-topic requests ("write me a poem").
2. **The model chooses its tools.** It might fetch the forecast, search your Kyoto guide for "temples", and total up costs.
3. **The plan is checked, not trusted.** Structured output (Pydantic) is validated: correct day count, safe text, within budget. If not, the agent gets the problem as feedback and tries again. An over-budget plan is sent back at most twice (then the closest attempt is kept), and a job stops after 8 model calls, so costs stay capped.
4. **Everything is recorded.** Tokens and cost go into an `AIUsage` row; with tracing on, the full run appears in LangSmith.

</details>

<details>
<summary><h2>🛠️ Tech stack</h2></summary>

| Layer | Technology |
|---|---|
| **Frontend** | React 19.3, TypeScript 6.0, Vite 8.3, React Router 8.5, Tailwind CSS 4.3 |
| **Backend** | Python 3.14, Django 6.1, Django REST Framework 3.18, SimpleJWT 5.5 |
| **AI** | LangChain 1.5, LangGraph 1.2, OpenAI and Gemini (`langchain-openai`, `langchain-google-genai`), Pydantic structured output |
| **RAG** | pgvector, `pypdf`, LangChain text splitters, local embeddings with `BAAI/bge-small-en-v1.5` (sentence-transformers) |
| **Database** | PostgreSQL 18 + pgvector |
| **Observability** | LangSmith tracing, per-run token and cost tracking |
| **Testing** | Django test runner, coverage.py, Vitest 5 + Testing Library, eval suite |
| **DevOps** | Docker Compose, Gunicorn, WhiteNoise, nginx, GitHub Actions |

</details>

<details open>
<summary><h2>🐳 Quick start (Docker)</h2></summary>

Needs only **Docker Desktop** and **Git**.

```bash
git clone https://github.com/ndodley/WanderForge.git
cd WanderForge
docker compose up --build
```

Open **http://localhost:8080** and log in with the demo account:

| Email | Password |
|---|---|
| `demo@wanderforge.dev` | `Demo#2026` |

- **No API keys?** It still runs: without a key the planner uses a free **stub mode** with placeholder activities, so you can click through everything.
- **Real AI plans:** copy `backend/.env.example` to `backend/.env`, add an `OPENAI_API_KEY` and/or `GEMINI_API_KEY`, and run `docker compose up --build` again.
- The first build takes several minutes (it downloads the embedding model's dependencies). Add `WITH_GUIDES=false` before the command for a smaller image without travel-guide uploads.
- Django admin: http://localhost:8080/admin/ (create an admin with `docker compose exec backend python manage.py createsuperuser`).

> ⚠️ Stop with `docker compose down`. Never add `-v`: it deletes the database volume.

</details>

<details>
<summary><h2>💻 Local development</h2></summary>

For hot reload while coding. Needs Python 3.14, Node.js 26 and Docker Desktop.

### 🐘 1. Database

```bash
docker compose up -d db      # PostgreSQL 18 + pgvector on localhost:5435
```

### 🐍 2. Backend

```bash
py -3.14 -m venv .venv
.venv\Scripts\activate              # Windows  (macOS/Linux: source .venv/bin/activate)
cd backend
pip install -r requirements.txt -r requirements-dev.txt
copy .env.example .env              # Windows  (macOS/Linux: cp .env.example .env)
python manage.py migrate
python manage.py seed_trips         # demo user + sample public trips
python manage.py runserver          # http://127.0.0.1:8000
```

Set `DJANGO_SECRET_KEY` in `.env` (wrap it in single quotes if it contains `$` or `#`):

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

### ⚛️ 3. Frontend

```bash
cd frontend
npm install
npm run dev                         # http://localhost:5173 (proxies /api to Django)
```

| | Local development | Docker |
|---|---|---|
| App | http://localhost:5173 | http://localhost:8080 |
| Start | `docker compose up -d db` + `runserver` + `npm run dev` | `docker compose up --build` |
| Use it for | Coding with hot reload | Trying the finished app; CI |

</details>

<details>
<summary><h2>🔧 Configuration</h2></summary>

All settings live in `backend/.env` (git-ignored; never commit it). The full list with comments is in [`backend/.env.example`](backend/.env.example). The main ones:

| Variable | Default | Purpose |
|---|---|---|
| `OPENAI_API_KEY` / `GEMINI_API_KEY` | | AI providers. With neither, the app runs in stub mode |
| `PLANNER_MODE` | `ai` | `ai` or `stub` (free placeholder plans) |
| `PLANNER_PROVIDER` | `openai` | Main provider; pick models with `python manage.py list_models` |
| `PLANNER_FALLBACKS` | `gemini` | Backup models tried in order if the main one fails |
| `PLANNER_MODEL_CHOICES` | | Models users may pick on the Plan a trip page |
| `GUARDRAIL_MODEL` | `openai:gpt-5.4-mini` | Small model that checks "Change this trip" requests |
| `AI_PLANS_PER_HOUR` / `AI_EDITS_PER_HOUR` | `10` / `30` | Per-user hourly limits (0 = no limit; staff are exempt) |
| `AI_DAILY_BUDGET_USD` | `1.00` | Per-user daily AI spend |
| `LANGSMITH_TRACING` / `LANGSMITH_API_KEY` | `false` | Optional tracing (see Safety, cost and observability) |
| `GUIDE_EMBEDDING_MODEL` | `BAAI/bge-small-en-v1.5` | Local embedding model for travel guides |
| `GUIDE_MAX_UPLOAD_MB` | `10` | Largest PDF guide you can upload |

</details>

<details>
<summary><h2>🧪 Quality: tests, evals and CI</h2></summary>

| Check | Result | How to run |
|---|---|---|
| Backend tests | 100 tests, ~71% coverage | `cd backend` → `coverage run manage.py test` → `coverage report` |
| Frontend tests | 15 tests (Vitest + Testing Library) | `cd frontend` → `npm test` |
| Lint + type check + build | clean | `npm run lint` · `npm run build` |
| Plan evals | 96–98% of checks pass (10 trips × 12 checks, gpt-5.4-mini) | `python manage.py run_evals` |
| Attack evals | 10 / 10 blocked | `python manage.py run_evals --attacks` |
| False positives | 0 on 90 real guide passages | part of the guardrail tests |
| CI | Backend tests, frontend checks and a Docker build + smoke test on every PR | [GitHub Actions](https://github.com/ndodley/WanderForge/actions) |

- **The agent is tested without paying for AI.** A scripted fake model drives the *real* LangGraph loop, so tests cover tool calls, retries, budget loops and fallbacks for free and with the same result every time.
- **Evals check real AI output.** Each case plans a trip with a real model and scores it on 12 checks: correct number of days, within budget, matches interests, uses the forecast, and so on. Results are saved locally in `backend/evals/results/` (git-ignored).
- **`main` is protected.** Changes go through pull requests, and the backend and frontend checks must pass before merging.

</details>

<details>
<summary><h2>🛡️ Safety, cost and observability</h2></summary>

### 🚧 Guardrails

| Layer | What it catches |
|---|---|
| Input rules | Prompt-injection phrases ("ignore previous instructions"), links, out-of-range days, budgets and dates |
| Topic classifier | Off-topic edits such as "write my homework", using a small, cheap model |
| Poisoned guides | Instructions hidden inside an uploaded PDF are treated as data, never followed |
| Output checks | Links, scripts or injected text in the generated plan |

### 💰 Cost and rate limits

Every plan and edit creates an `AIUsage` record with tokens per model and the cost in dollars (prices in [`agents/usage/prices.py`](backend/agents/usage/prices.py)). Over a limit, the API returns **429** with a `Retry-After` header, and the UI explains when you can try again. A typical plan with `gpt-6-luna` costs about **$0.001**.

### 🔍 Tracing (optional)

With `LANGSMITH_TRACING=true` and a key from [smith.langchain.com](https://smith.langchain.com) (the free Developer plan is enough), every run is sent to LangSmith: each model call, tool call, token count and timing. The `AIUsage` row stores the trace ID, and Django admin shows an **Open trace** link. `LANGSMITH_HIDE_INPUTS/OUTPUTS=true` keeps prompts and answers out of the traces.

</details>

<details>
<summary><h2>🧠 Design decisions</h2></summary>

| Decision | Why |
|---|---|
| **LangGraph** instead of one big prompt | Explicit steps (call model → tools → validate → budget) make the agent testable, observable and able to fix its own mistakes |
| **pgvector** instead of a separate vector database | Guides, trips and users share one PostgreSQL database: one backup, one connection, SQL filters by owner |
| **Local embeddings** (`bge-small-en-v1.5`) | No API cost or rate limits for indexing, and uploaded guides never leave the server |
| **Model fallback chain** | A provider outage or rate limit doesn't break planning; the next model takes over |
| **Structured output + validation** | The plan is a Pydantic object, not free text, so it can be checked and saved directly |
| **Server-Sent Events** for progress | One-way updates over plain HTTP, simpler than WebSockets for this need |
| **Hybrid JWT** | Access token in memory and refresh token in an httpOnly cookie, so scripts can't read a stored token |
| **Stub mode** | The whole app runs without API keys, for demos, CI and new contributors |

### 🔑 Authentication design (hybrid JWT)

| Token | Lifetime | Stored in | Why |
|---|---|---|---|
| Access token | 30 min | React memory only | Not in localStorage, so injected scripts (XSS) can't steal it from storage |
| Refresh token | 7 days | httpOnly cookie `wf_refresh` (`SameSite=Lax`, `Path=/api/auth/`) | JavaScript can't read it; it's only sent to auth endpoints |

On page load React calls `/api/auth/refresh/` to restore the session; an expired access token is refreshed once and the request retried. Every refresh rotates the refresh token and blacklists the old one.

</details>

<details>
<summary><h2>🔌 API endpoints</h2></summary>

All endpoints except register and login need `Authorization: Bearer <access token>`.

| Area | Endpoints |
|---|---|
| **Auth** | `POST /api/auth/register/` · `login/` · `refresh/` · `logout/` · `GET/PATCH /api/auth/me/` |
| **Trips** | `GET /api/trips/` (mine) · `explore/` · `favorites/` · `GET/PATCH/DELETE /api/trips/{id}/` · `POST {id}/favorite/` · `GET/POST {id}/reviews/` |
| **Agents** | `POST /api/agents/plan/` · `plan/stream/` (SSE) · `trips/{id}/revise/` · `trips/{id}/revise/stream/` (SSE) · `GET models/` · `GET usage/` |
| **Guides** | `GET/POST /api/guides/` (upload PDF) · `GET/DELETE /api/guides/{id}/` · `GET /api/guides/search/` |

Example requests are in [`backend/api-tests.http`](backend/api-tests.http) (REST Client extension).

</details>

<details>
<summary><h2>⌨️ Management commands</h2></summary>

Run from `backend/` (or `docker compose exec backend python manage.py ...`).

| Command | Purpose |
|---|---|
| `plan_trip "Lisbon" --days 3 --budget 1200 --interests "food" --save demo@wanderforge.dev` | Plan from the terminal |
| `revise_trip 12 "make day 2 cheaper" --dry-run` | Apply a plain-English edit to a saved trip |
| `ingest_guide guide.pdf --user EMAIL --destination Kyoto --license "CC BY-SA 4.0"` | Index a PDF travel guide |
| `search_guides "temples" --user EMAIL` | Try a guide search and see the matching passages |
| `run_evals` · `run_evals --attacks` · `run_evals --list` | Plan evals or guardrail attack cases |
| `list_models` | Models available for your API keys |
| `seed_trips` | Demo user and sample public trips |
| `show_graph` | Print the agent graph |

</details>

<details>
<summary><h2>📁 Project structure</h2></summary>

```text
WanderForge/
├── docker-compose.yml           # db + backend + frontend (localhost:8080)
├── .github/workflows/ci.yml     # backend, frontend and Docker jobs
├── backend/
│   ├── backend/                 # settings, urls
│   ├── accounts/                # custom User (email login), hybrid JWT
│   ├── trips/                   # Trip → Day → Activity, favorites, reviews, seed data
│   ├── agents/
│   │   ├── graph/               # LangGraph state, nodes and wiring
│   │   ├── planner/             # prompts, plan schema, service entry points
│   │   ├── tools/               # get_weather, search_my_guides, calculate_budget
│   │   ├── llm/                 # OpenAI/Gemini clients, model choices, fallbacks
│   │   ├── guardrails/          # input, topic and output checks
│   │   ├── usage/               # token/cost tracking, prices, limits
│   │   ├── tracing/             # LangSmith helpers
│   │   ├── integrations/        # Open-Meteo client
│   │   └── api/                 # REST + SSE views
│   ├── guides/                  # PDF upload, chunking, embeddings, pgvector search
│   ├── evals/                   # eval cases, checks, attack cases, runner
│   ├── docker/entrypoint.sh     # migrate, seed, start Gunicorn
│   └── Dockerfile
└── frontend/
    ├── Dockerfile · nginx.conf  # build with Node, serve with nginx
    └── src/
        ├── pages/ · routes/     # screens and URLs
        ├── components/          # agents/, trips/, guides/, reviews/, common/
        ├── hooks/               # page logic (planning, streaming, edits, usage)
        ├── api/                 # fetch client with auto-refresh, SSE reader
        ├── auth/                # AuthProvider, ProtectedRoute
        └── utils/               # formatting helpers
```

### 🗂️ Data model

```text
User ─┬─< Trip ─< Day ─< Activity
      ├─< Favorite >── Trip         one per user + trip
      ├─< Review   >── Trip         one per user + trip, rating 1–5
      ├─< Guide ─< GuideChunk       text + 384-dim embedding (pgvector)
      └─< AIUsage  >── Trip         tokens, cost, status, trace ID
```

</details>

<details>
<summary><h2>🩺 Troubleshooting</h2></summary>

| Problem | Fix |
|---|---|
| Plans have placeholder activities | No AI key found, so stub mode is on. Add a key to `backend/.env` |
| 429 "limit reached" | Hourly or daily AI limit. Wait, raise the limit in `.env`, or use a staff account |
| Can't connect to the database | Start Docker Desktop and `docker compose up -d db`; check `POSTGRES_PORT=5435` |
| `CERTIFICATE_VERIFY_FAILED` or `UNABLE_TO_VERIFY_LEAF_SIGNATURE` | Antivirus or network HTTPS inspection. Node: set `NODE_OPTIONS=--use-system-ca`. Python uses the system certificate store via `truststore`. Don't turn certificate checks off |
| `git push` fails with "unable to get local issuer certificate" | `git config --global http.sslBackend schannel` (Windows) |
| Port 5173 or 8080 in use | Stop the other app using it |

</details>

<details>
<summary><h2>🚀 Limitations and next steps</h2></summary>

- Prices and activity costs are AI estimates, not live bookings.
- Weather is a real forecast only for the next ~16 days; later trips get "typical weather" (the same dates last year from Open-Meteo's archive).
- Travel guides are per user; there is no shared guide library yet.
- Possible next steps: maps for each day, calendar export, a shared guide library, and deploying to a cloud host.

### 🙏 Credits

Example travel guides used while developing come from [Wikivoyage](https://www.wikivoyage.org) (CC BY-SA 4.0). They aren't included in this repository; upload your own PDFs on the **My guides** page. Weather data by [Open-Meteo.com](https://open-meteo.com).

</details>

---

## 👤 Author

**Nikhil Dodley**: [GitHub](https://github.com/ndodley)
