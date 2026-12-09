# WanderForge frontend

React 19 + TypeScript app built with Vite 8 and styled with Tailwind CSS 4.
See the [main README](../README.md) for the full project, setup and Docker.

## Scripts

| Command | What it does |
|---|---|
| `npm install` | Install dependencies |
| `npm run dev` | Dev server at http://localhost:5173 (proxies `/api` to Django on :8000) |
| `npm test` | Run the Vitest tests once (`npm run test:watch` re-runs on save) |
| `npm run lint` | ESLint |
| `npm run build` | Type-check (`tsc -b`) and build for production into `dist/` |
| `npm run preview` | Serve the production build locally |

## Folders (`src/`)

| Folder | Contents |
|---|---|
| `pages/`, `routes/` | Screens and the URL for each |
| `components/` | `agents/`, `trips/`, `guides/`, `reviews/`, `common/` |
| `hooks/` | Page logic: planning, streaming progress, edits, AI usage |
| `api/` | Fetch client with automatic token refresh, SSE reader, typed calls |
| `auth/` | `AuthProvider`, `useAuth`, `ProtectedRoute` |
| `utils/` | Formatting helpers |
| `test/` | Vitest setup |

In Docker, `Dockerfile` builds the app with Node and `nginx.conf` serves it, forwarding `/api`, `/admin` and `/static` to the backend.
