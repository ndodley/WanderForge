# WanderForge

An AI travel planner built with agentic AI. Describe a trip — *"Plan 4 days in Tokyo for 2 people, $1,500 budget. We love anime and street food."* — and a team of AI agents researches it, writes a day-by-day itinerary that fits your budget, and saves it so you can edit, share, favorite, and review it.

> **Status:** 🚧 In progress — Step 1 of the build (repository + PostgreSQL 18 with pgvector) is complete. Next: Django backend setup.

---

## How it works

```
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

Follow-up edits keep a human in the loop: *"Make day 2 cheaper"* revises only day 2.

---

## Tech stack

| Layer | Technology |
|---|---|
| Frontend | React 19 + TypeScript, Vite, Bootstrap |
| Backend | Django REST Framework (Python) |
| Database | PostgreSQL 18 + pgvector (Docker) |
| Auth | SimpleJWT — access token in memory, refresh token in an httpOnly cookie |
| Agents | LangChain + LangGraph |
| LLMs | OpenAI API (reasoning, tool calls) + Gemini API (web research), with fallback |
| Embeddings | Hugging Face `BAAI/bge-small-en-v1.5`, run locally |
| Agent tools | Open-Meteo weather, budget calculator, guide search |
| Quality | LangSmith tracing, evals, guardrails, GitHub Actions CI |

---

## Getting started

### Prerequisites

- Python 3.12+
- Node.js 20+
- Docker Desktop
- Git

### 1. Start the database

```bash
docker compose up -d
```

This runs PostgreSQL 18 with the pgvector extension in a container named `wanderforge-db`.

| Setting | Value |
|---|---|
| Host | `localhost` |
| Port | `5435` |
| Database | `wanderforge` |
| User / password | `postgres` / `postgres` (local development only) |

Port 5435 is used so the container doesn't clash with other local PostgreSQL installs on 5432–5434.

> ⚠️ Use `docker compose down` to stop the database. Avoid `docker compose down -v` — the `-v` flag deletes the data volume.

### 2. Backend and frontend

Setup instructions will be added as each part is built.

---

## Project structure

```
WanderForge/
├── docker-compose.yml   # PostgreSQL 18 + pgvector
├── backend/             # Django REST API: accounts, trips, agents, rag
└── frontend/            # React + TypeScript app
```

---

## Roadmap

**Phase 1 — Architecture**
- [x] Step 1: Repository and PostgreSQL 18 + pgvector in Docker
- [ ] Step 2: Django project setup
- [ ] Step 3: Accounts with hybrid JWT auth
- [ ] Step 4: Trips app (Trip → Day → Activity, favorites, reviews)
- [ ] Step 5: Stub planner endpoint
- [ ] Step 6: React + TypeScript skeleton
- [ ] Step 7: Pages (Explore, Plan a Trip, Trip Detail, My Trips, Favorites)

**Phase 2 — AI agents**
- [ ] LLM calls and structured output (Pydantic)
- [ ] Agent tools (weather, budget)
- [ ] LangGraph planner → researcher → writer → budget loop
- [ ] Gemini web research and model fallback
- [ ] Follow-up edits ("make day 2 cheaper")
- [ ] Live agent progress in the UI
- [ ] RAG over uploaded travel guides (Hugging Face embeddings + pgvector)

**Phase 3 — Quality and ship**
- [ ] Evals, guardrails, cost and rate limits
- [ ] Tests and GitHub Actions CI
- [ ] Screenshots and demo video

---

## Author

**Nikhil Dodley** — [GitHub](https://github.com/ndodley)
