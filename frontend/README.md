# Kaval AI dashboard (read-only)

A small Vite + React + TypeScript dashboard for the Kaval AI gateway. It shows metric cards
(total, allowed, blocked, review, p95 latency), counts by language and by masked entity, and
recent audit items with decision and language filters, plus a link to the gateway's Swagger
UI at `/docs`. It refreshes every 5 seconds without overlapping requests and pauses while
the tab is hidden.

## Run (development)

```bash
npm install
npm run dev                  # http://localhost:5173
```

The dev server proxies `/v1`, `/health`, `/docs` and `/openapi.json` to the backend, so the
browser sees one origin and CORS is not involved. The default backend is
`http://localhost:8000`; to change it:

```bash
KAVAL_BACKEND_URL=http://192.168.1.20:8000 npm run dev
```

Sign in by pasting the **admin token** (`KAVAL_ADMIN_TOKEN` from `backend/.env`). The token is
kept in memory only: it is never put in the bundle, `localStorage` or `sessionStorage`, and a
page reload signs you out. Customer tokens get "403 wrong role".

## Hosting the built files elsewhere

```bash
VITE_API_BASE_URL=https://gateway.example.com npm run build    # output in dist/
```

Without the dev proxy, the browser calls the gateway cross-origin, so add the dashboard's
origin to `KAVAL_CORS_ORIGINS` in `backend/.env` (e.g. `http://localhost:4173` for
`npm run preview`). `VITE_API_BASE_URL` is a URL only; never put tokens in `.env` files.

## Check

```bash
npm test             # vitest
npm run typecheck    # tsc -b
npm run lint         # oxlint
```

Message text is always rendered as plain text, never as HTML.
