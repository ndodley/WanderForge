# WanderForge frontend

React 19 + TypeScript app built with Vite 8 and styled with Tailwind CSS 4.
See the [main README](../README.md) for the full project setup.

## Scripts

| Command | What it does |
|---|---|
| `npm install` | Install dependencies |
| `npm run dev` | Start the dev server at http://localhost:5173 (opens the browser) |
| `npm run build` | Type-check (`tsc -b`) and build for production into `dist/` |
| `npm run lint` | Run ESLint |
| `npm run preview` | Serve the production build locally |

The Django backend must be running on `127.0.0.1:8000`. Vite forwards every
`/api/...` request to it (see `vite.config.ts`), so the browser only talks to
`localhost:5173` and the httpOnly refresh cookie works without CORS setup.

## Folder structure

```text
src/
├── main.tsx              # BrowserRouter + AuthProvider
├── App.tsx               # renders <AppRoutes />
├── index.css             # Tailwind import + shared classes (.btn, .card, .input, ...)
├── routes/
│   └── AppRoutes.tsx     # every URL → page; protected routes need login
├── pages/                # one file per screen, grouped by feature
│   ├── loginpages/       # LoginPage, RegisterPage
│   ├── trippages/        # ExplorePage, PlanTripPage, TripDetailPage
│   └── mypages/          # MyTripsPage, MyFavoritesPage
├── hooks/                # page logic (state, API calls, submit handlers)
│   ├── useApi.ts         # generic loader: data / loading / error / reload
│   ├── auth/  trips/  reviews/
├── components/           # reusable UI
│   ├── common/           # Layout, Navbar, Spinner, ErrorMessage, EmptyState, StarRating
│   ├── trips/            # TripCard, TripGrid, DayCard, ActivityItem, BudgetCard, ...
│   └── reviews/          # ReviewForm, ReviewList
├── api/                  # client.ts (tokens + auto-refresh) and typed calls per resource
├── auth/                 # AuthProvider, useAuth, ProtectedRoute
└── utils/                # formatMoney, formatDate, plural, tripDayDate
```

**Pattern:** pages only describe what's on screen; hooks hold the logic.

```tsx
// pages/mypages/MyTripsPage.tsx
const { data, loading, error } = useMyTrips()
return <TripGrid trips={data} loading={loading} error={error} empty={...} />
```

## Authentication

- The access token lives **in memory** (`api/client.ts`), never in localStorage.
- The refresh token is an **httpOnly cookie** set by Django.
- On page load, `AuthProvider` calls `/api/auth/refresh/` to restore the session.
- On a 401, `api()` refreshes once and retries; simultaneous refreshes share one request.
