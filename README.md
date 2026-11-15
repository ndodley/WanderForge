# WanderForge

An AI travel planner built with agentic AI. Describe a trip, for example *"Plan 4 days in Tokyo for 2 people, $1,500 budget. We love anime and street food."*, and WanderForge builds a day-by-day itinerary that fits your budget. You can save it, share it publicly, favorite other travelers' trips, and leave reviews.

> **Status:** ✅ **Phase 1 complete:** full-stack architecture (Django REST API + React/TypeScript + PostgreSQL), with a stub planner standing in for the AI.
> 🚧 **Phase 2 next:** replace the stub with real AI agents (LangChain + LangGraph, OpenAI + Gemini, RAG).

---

## Features

| Feature | Description |
|---|---|
| **Plan a trip** | Enter a destination, days, travelers, budget, start date and interests. The planner returns a saved, day-by-day itinerary |
| **Itinerary view** | Days with morning, afternoon and evening activities, categories, locations and estimated costs |
| **Budget tracking** | Estimated total vs your budget: "$680 left" or "$50 over budget" |
| **Share or keep private** | Trips are private by default; owners can make them public |
| **Explore** | Browse public trips from all travelers, with average ratings |
| **Favorites** | Save any trip with ♥ and find it on your Favorites page |
| **Reviews** | Rate other travelers' trips (1–5 ★) with a comment; one review per person per trip, editable |
| **Secure login** | Email + password with hybrid JWT (details below) |

---

## How it works

### Today (Phase 1)

```text
React app (localhost:5173)
   │  POST /api/agents/plan/  {destination, num_days, budget, ...}
   ▼
Vite dev proxy ──► Django REST API (127.0.0.1:8000)
                       │
                       ├─ PlanRequestSerializer   validates the request
                       ├─ build_plan()            stub planner (placeholder activities)
                       └─ create_trip_from_plan() saves Trip → Days → Activities
                                                  in PostgreSQL (one transaction)
   ◄── 201 Created: the full trip ── React opens /trips/:id
```

### Phase 2: the AI agent replaces `build_plan()`

```text
Trip request
   ↓
Planner agent (OpenAI)        → breaks the request into tasks
   ↓
Research agent (Gemini)       → picks its own tools:
   • search_my_guides()          RAG over your uploaded travel guides (pgvector)
   • web_search()                live research with Google Search
   • get_weather()               Open-Meteo forecast
   ↓
Writer agent (OpenAI)         → day-by-day plan as structured JSON
   ↓
Budget check                  → over budget? loop back and swap in cheaper picks
   ↓
Save trip (Django + PostgreSQL)
```

The API and the React pages stay the same. Only the planner changes.

---

## Tech stack

| Layer | Technology |
|---|---|
| **Frontend** | React 19.3 + TypeScript 6.0, Vite 8.3, React Router 8.5, Tailwind CSS 4.3 |
| **Backend** | Python 3.14, Django 6.1, Django REST Framework 3.18 |
| **Auth** | SimpleJWT 5.5 (hybrid: access token in memory, refresh token in an httpOnly cookie) |
| **Database** | PostgreSQL 18 + pgvector, in Docker |
| **Dev tools** | Node.js 26 LTS, ESLint 10, REST Client (`api-tests.http`), Cursor IDE |
| **AI (Phase 2)** | LangChain + LangGraph, OpenAI API, Gemini API, Hugging Face embeddings (`BAAI/bge-small-en-v1.5`), LangSmith |
| **Quality (Phase 3)** | pytest, evals, guardrails, GitHub Actions CI |

---

## Getting started

### Prerequisites

| Tool | Version |
|---|---|
| Python | 3.14 |
| Node.js | 26 LTS |
| Docker Desktop | latest |
| Git | latest |

### 1. Clone the repository

```bash
git clone https://github.com/ndodley/WanderForge.git
cd WanderForge
```

### 2. Start the database

```bash
docker compose up -d
```

This runs PostgreSQL 18 with pgvector in a container named `wanderforge-db`.

| Setting | Value |
|---|---|
| Host / port | `localhost` / `5435` |
| Database | `wanderforge` |
| User / password | `postgres` / `postgres` (local development only) |

Port 5435 avoids clashing with other local PostgreSQL installs on 5432–5434.

> ⚠️ Stop it with `docker compose down`. Never use `docker compose down -v`: the `-v` flag **deletes all data**.

### 3. Backend (Django)

```bash
# From the project root: create and activate a virtual environment
py -3.14 -m venv .venv
.venv\Scripts\activate            # Windows
# source .venv/bin/activate       # macOS / Linux

cd backend
pip install -r requirements.txt

# Create your local settings file and set a secret key
copy .env.example .env            # Windows  (macOS/Linux: cp .env.example .env)

python manage.py migrate          # create the tables
python manage.py seed_trips       # demo user + sample public trips
python manage.py createsuperuser  # optional: admin account (log in with email)
python manage.py runserver        # http://127.0.0.1:8000
```

Generate a secret key for `DJANGO_SECRET_KEY` in `.env`:

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Wrap it in single quotes in `.env` if it contains `$` or `#`.

### 4. Frontend (React)

In a second terminal:

```bash
cd frontend
npm install
npm run dev                       # opens http://localhost:5173
```

### 5. Log in

| Account | Email | Password |
|---|---|---|
| Demo user (from `seed_trips`) | `demo@wanderforge.dev` | `Demo#2026` |

Or click **Sign up** to create your own account. Django admin is at http://127.0.0.1:8000/admin/.

---

## Environment variables (`backend/.env`)

| Variable | Example | Purpose |
|---|---|---|
| `DJANGO_SECRET_KEY` | `'long-random-string'` | Signs sessions and JWTs. Keep it secret |
| `DJANGO_DEBUG` | `1` | `1` for development, `0` in production |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1` | Hosts Django will serve |
| `POSTGRES_DB` / `USER` / `PASSWORD` | `wanderforge` / `postgres` / `postgres` | Database login |
| `POSTGRES_HOST` / `POSTGRES_PORT` | `localhost` / `5435` | Database address |
| `FRONTEND_BASE_URL` | `http://localhost:5173` | CORS and the admin "View site" link |
| `OPENAI_API_KEY` / `GEMINI_API_KEY` | | Used in Phase 2 |

`.env` is git-ignored. Never commit it or share API keys.

---

## API endpoints

"Login" means the request needs `Authorization: Bearer <access token>`.

### Auth

| Method | Endpoint | Login | Purpose |
|---|---|---|---|
| POST | `/api/auth/register/` | – | Create an account (`username`, `email`, `password`) |
| POST | `/api/auth/login/` | – | Email + password → access token (JSON) + refresh cookie |
| POST | `/api/auth/refresh/` | cookie | New access token; rotates the refresh cookie |
| POST | `/api/auth/logout/` | cookie | Blacklists the refresh token, deletes the cookie |
| GET / PATCH | `/api/auth/me/` | ✅ | View or update your profile |

### Trips

| Method | Endpoint | Login | Purpose |
|---|---|---|---|
| GET | `/api/trips/` | ✅ | My trips (newest first) |
| GET | `/api/trips/explore/` | ✅ | Public trips from all users |
| GET | `/api/trips/favorites/` | ✅ | Trips I favorited |
| GET | `/api/trips/{id}/` | ✅ | One trip with days and activities (own or public) |
| PATCH | `/api/trips/{id}/` | ✅ owner | Edit, e.g. `{"is_public": true}` |
| DELETE | `/api/trips/{id}/` | ✅ owner | Delete |
| POST | `/api/trips/{id}/favorite/` | ✅ | Toggle favorite |
| GET / POST | `/api/trips/{id}/reviews/` | ✅ | List reviews / add or update my review (not on my own trip) |

### Agents

| Method | Endpoint | Login | Purpose |
|---|---|---|---|
| POST | `/api/agents/plan/` | ✅ | Plan and save a trip. Body: `destination`, `num_days` (1–14), `travelers` (1–10), `budget`, `interests`, `start_date` |

**Example:**

```http
POST /api/agents/plan/
Authorization: Bearer <access token>
Content-Type: application/json

{ "destination": "Rome, Italy", "num_days": 2, "travelers": 2, "budget": 800, "interests": "history, pasta" }
```

→ `201 Created` with the full trip: "2 days in Rome, Italy", 2 days × 3 activities, `total_cost` 120.

---

## Authentication design (hybrid JWT)

| Token | Lifetime | Stored in | Why |
|---|---|---|---|
| Access token | 30 min | **React memory only** | Not in localStorage, so injected scripts (XSS) can't steal it from storage |
| Refresh token | 7 days | **httpOnly cookie** `wf_refresh` (`SameSite=Lax`, `Path=/api/auth/`) | JavaScript can't read it; only sent to auth endpoints |

- **Page refresh:** React calls `/api/auth/refresh/` on load; the cookie is sent automatically, so the user stays logged in.
- **Expired access token:** the API client refreshes once and retries the request automatically.
- **Rotation + blacklist:** every refresh issues a new refresh token and blacklists the old one; logout blacklists it too.
- **Email login:** the custom `User` model uses `USERNAME_FIELD = "email"`. `username` is a display name shown on public trips and reviews.
- **Vite proxy:** in development, React and the API share one origin (`localhost:5173`), so the cookie works without extra CORS setup.

---

## Project structure

```text
WanderForge/
├── docker-compose.yml          # PostgreSQL 18 + pgvector
├── backend/
│   ├── backend/                # settings.py, urls.py
│   ├── accounts/               # custom User (email login), hybrid JWT views, cookies
│   ├── trips/                  # Trip → Day → Activity, Favorite, Review; services, seed command
│   ├── agents/                 # /api/agents/plan/ + planner (stub → LangGraph agent in Phase 2)
│   ├── api-tests.http          # manual API tests (REST Client)
│   ├── requirements.txt        # pinned versions
│   └── .env.example
└── frontend/
    ├── vite.config.ts          # /api proxy, Tailwind plugin
    └── src/
        ├── routes/             # AppRoutes: every URL → page
        ├── pages/              # loginpages/, trippages/, mypages/, HomePage, NotFoundPage
        ├── hooks/              # useApi + auth/, trips/, reviews/ (page logic)
        ├── components/         # common/, trips/, reviews/
        ├── api/                # fetch client (auto-refresh) + typed API calls
        ├── auth/               # AuthProvider, useAuth, ProtectedRoute
        └── utils/              # formatting helpers
```

### Data model

```text
User ─┬─< Trip ─< Day ─< Activity
      ├─< Favorite >── Trip      (one per user + trip)
      └─< Review   >── Trip      (one per user + trip, rating 1–5)
```

---

## Testing

- **Manual API tests:** open `backend/api-tests.http` in Cursor or VS Code with the **REST Client** extension and click **Send Request** above each request (log in first; tokens last 30 minutes).
- **Frontend checks:** `npm run lint` and `npm run build` (includes the TypeScript type check).
- **Backend checks:** `python manage.py check`.
- **Automated tests** (pytest + GitHub Actions CI) are planned for Phase 3.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| Can't connect to the database | Start `wanderforge-db` in Docker Desktop; check `POSTGRES_PORT=5435` |
| `npm install` fails with `UNABLE_TO_VERIFY_LEAF_SIGNATURE` | Antivirus or network HTTPS inspection. Set `NODE_OPTIONS=--use-system-ca` so Node trusts the Windows certificate store. Don't disable SSL checks |
| `git push` fails with "unable to get local issuer certificate" | `git config --global http.sslBackend schannel` (Windows). Never set `http.sslVerify false` |
| Port 5173 already in use | Stop the other app using it (Vite uses `strictPort`) |
| Logged out after restarting the backend | Normal if the refresh cookie expired; log in again |

---

## Roadmap

**Phase 1: Full-stack architecture ✅**
- [x] Step 1: Repository and PostgreSQL 18 + pgvector in Docker
- [x] Step 2: Django project setup
- [x] Step 3: Accounts with email login and hybrid JWT auth
- [x] Step 4: Trips app (Trip → Day → Activity, favorites, reviews, seed data)
- [x] Step 5: Stub planner endpoint
- [x] Step 6: React + TypeScript skeleton with auth
- [x] Step 7: Pages (Explore, Plan a Trip, Trip Detail, My Trips, Favorites) + Tailwind
- [x] Step 8: Documentation

**Phase 2: AI agents**
- [ ] LLM calls and structured output (Pydantic)
- [ ] Agent tools (weather, budget)
- [ ] LangGraph planner → researcher → writer → budget loop
- [ ] Gemini web research and model fallback
- [ ] Follow-up edits ("make day 2 cheaper")
- [ ] Live agent progress in the UI (streaming)
- [ ] RAG over uploaded travel guides (Hugging Face embeddings + pgvector)

**Phase 3: Quality and ship**
- [ ] Evals, guardrails, cost and rate limits
- [ ] Tests (pytest) and GitHub Actions CI
- [ ] Dockerize the frontend and backend (`docker compose up` runs the whole app)
- [ ] LangSmith tracing
- [ ] Screenshots and demo video

---

## Author

**Nikhil Dodley**: [GitHub](https://github.com/ndodley)
