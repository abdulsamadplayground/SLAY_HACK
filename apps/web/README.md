# FixFirst — web (apps/web)

Mobile-first PWA for FixFirst (React + Vite + TypeScript + Tailwind). Design
target: 360px width, WCAG AA, 44px touch targets (see `docs/steering/ui-guidelines.md`).

## Develop

```bash
npm install
npm run dev        # http://localhost:5173  (proxies /api -> http://localhost:8000)
```

From the repo root, `make dev` prints the commands for the API and the web app.

## Scripts

| Script              | What it does                                  |
| ------------------- | --------------------------------------------- |
| `npm run dev`       | Vite dev server with HMR                      |
| `npm run build`     | Type-check + production build to `dist/`      |
| `npm run preview`   | Serve the production build locally            |
| `npm run lint`      | ESLint (flat config)                          |
| `npm run typecheck` | `tsc` without emit                            |
| `npm run test`      | Vitest                                        |

## Backend wiring

`VITE_API_TARGET` overrides the dev proxy target (default `http://localhost:8000`).
Until the API is wired, screens run standalone from labelled fixture JSON in
`src/fixtures/` — the app must stay usable in template/offline mode with no
backend, no photo, and no audio.
