# Deployment runbook

1. Connect and verify GitHub (`gh auth status`, `gh api user`). Confirm the target name is not an unrelated existing repository. Create a new private repository named `ai-enhanced-students-feedback-analysis-system`, add its verified origin, and push main, the six sprint branches and release tags. Create sprint PRs/issues/milestones as desired; local merges are already present.
2. Create a Neon or Supabase PostgreSQL database in your own account. Obtain the SQLAlchemy-compatible URL from the provider. Use `postgresql+psycopg://...` and require TLS (`sslmode=require`). Put it only in backend/worker environment settings. Prefer a direct connection for migrations. Configure managed backups and exercise restore.
3. Deploy the repository using render.yaml or build backend/Dockerfile with repository root as context. Set DATABASE_URL, FRONTEND_URL, ALLOWED_ORIGINS, APP_ENV=production and COOKIE_SECURE=true. The web command applies Alembic and initializes fixed roles/categories. Create the first administrator using `python -m app.database.bootstrap --admin-email you@university.edu`. Do not seed production.
4. Configure the Render worker with the same database and OPENAI_MODEL, a valid OPENAI_API_KEY and AI_ENABLED=true. Set AI_ENABLED=true on the API too. Start `python -m app.ai.worker`. Queue a bounded batch in the administrator AI monitoring page, verify real stored results and check provider usage limits. Current environment credentials failed live verification.
5. Replace `YOUR-BACKEND` in netlify.toml with the actual verified backend hostname. Deploy frontend with Node 22, npm ci and npm run build. The /api proxy must precede the SPA fallback. Set backend origins to the exact deployed frontend HTTPS origin, without wildcard credentials. The same-origin proxy supports secure Lax cookies. AI keys never belong in Netlify frontend variables.
6. Configure SMTP_HOST/PORT/USER/PASSWORD/FROM and SMTP_TLS=true on the backend. Request and consume a test password reset. Without SMTP, reset request returns an explicit unavailable message.
7. Verify student registration, enrollment, feedback, staff isolation, anonymous privacy, report export, new-device login and database persistence after service restart. Run migrations once before multiple workers boot. Re-run CI and release only after hosted checks pass.

## Local execution

Copy .env.example to .env, install backend requirements in a virtual environment, supply PostgreSQL DATABASE_URL, run `alembic upgrade head`, `python -m app.database.bootstrap`, then `uvicorn app.main:app`. In frontend run `npm ci` and `npm run dev`. For an isolated demo set a unique DEMO_PASSWORD in .env and run `python -m app.database.seed` against an empty database. Seed refuses production. Docker alternative: set POSTGRES_PASSWORD and run `docker compose up --build`.

## External status

No live cloud frontend/backend or GitHub URL exists yet. Configuration files are deployment inputs, not proof of successful deployment. No hosting fees or subscriptions were authorized by this delivery.
