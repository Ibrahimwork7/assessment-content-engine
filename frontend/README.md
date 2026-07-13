# Assessment Content Engine Frontend

React 18 and Vite frontend for the Assessment Content Engine.

## Local development

```bash
npm install
npm run dev
```

Set `VITE_API_URL` to the FastAPI base URL. The frontend does not read datasets or connect to Supabase directly.

During local development the default `/api` URL is proxied to `http://127.0.0.1:8000` by Vite.

## Architecture

- `src/api/` - Axios client and typed backend contracts.
- `src/components/` - shared buttons, headers, loading, game frame, and confirmation dialog.
- `src/features/` - route-level feature guards.
- `src/games/` - responsive Sudoku, Word Search, and Crossword interfaces.
- `src/hooks/` - timer, submission, and browser assessment monitoring.
- `src/layouts/` - authenticated application shell.
- `src/pages/` - account, dashboard, selection, rules, results, history, profile, and settings.
- `src/store/` - separate Auth, Assessment, Game, Timer, and UI Zustand stores.
- `src/types/` - API and domain-facing TypeScript models.
- `src/utils/` - formatting, scoring compatibility, and Sudoku completion utilities.

## Verification

```bash
npm run lint
npm run test
npm run build
```

## Backend contract status

The current FastAPI app provides health, metadata, statistics, and puzzle generation routes. The typed frontend client also defines the required authentication, profile, submission, progress, history, leaderboard, and logout contracts. Those routes must be implemented by the backend before account and persisted assessment workflows can operate in production.

Required routes still absent from FastAPI:

- `POST /auth/login`, `/auth/register`, `/auth/forgot-password`, and `/auth/logout`
- `GET/PATCH /profile`
- `POST /assessments/submit`
- `PUT /assessments/{id}/progress`
- `GET /assessments/history`
- `GET /leaderboard`

The deployed FastAPI service must also allow the Vercel origin through CORS. These are backend
integration prerequisites and were not added here because this migration is constrained to the UI
layer.

## Deployment

Vercel can build the frontend with:

- Root directory: `frontend`
- Build command: `npm run build`
- Output directory: `dist`
- Environment variable: `VITE_API_URL=https://your-fastapi-service.example`

No Supabase service-role key, anon key, or database URL is required by the frontend. Authentication
must be mediated by FastAPI to preserve the application's service boundary.
