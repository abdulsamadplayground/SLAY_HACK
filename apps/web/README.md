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

## Flow

- `/` — **Intake**: pick a category, describe the fault (required), optionally
  attach photos / record audio, accept the anonymous-consent notice, submit.
- On submit the app POSTs JSON to `POST /api/cases` and renders the returned
  report through the report components. It degrades gracefully when the API is
  unreachable (error state + a link to the sample report).
- `/report` — labelled **sample** reports (fixtures), the "view sample" affordance.
- `/passport` — a printable/shareable **diagnosis passport** (browser print →
  PDF). App chrome and controls are hidden in print (`print:hidden`).

## Backend wiring

`VITE_API_TARGET` overrides the dev proxy target (default `http://localhost:8000`).
The API contract is JSON (`services/api/fixfirst/schema.py`): `POST /api/cases`
takes `{category, text, photo_flags[], audio_flags[], ocr_text}` and returns a
`DiagnosisReport`. `src/lib/adaptReport.ts` maps that into the UI's report shape
(`src/types/report.ts`) — the Evidence Explorer aggregates are derived from the
returned `similar_cases`. Raw photo/audio upload + extraction is S8; media is
captured locally for the user's reference and is **not** sent to the backend yet.

From the repo root, `make dev` runs the API (background) + web (foreground);
`make api` / `make web` run them separately. The app stays usable in
template/offline mode with no backend, no photo, and no audio.
