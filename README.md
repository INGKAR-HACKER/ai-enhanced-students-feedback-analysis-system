# AI Enhanced Students Feedback Analysis System

**Campus Insight** is a React/TypeScript/Vite/Tailwind application with a FastAPI/SQLAlchemy backend and real PostgreSQL persistence. Students enroll and submit anonymous five-category evaluations; assigned teachers review feedback; administrators manage academic records, moderation, surveys and institution analytics. CSV and PDF exports share server authorization. A real, validated OpenAI analysis adapter uses a durable PostgreSQL worker.

## Current verified status

Local demonstration implemented. 18 backend tests, 3 frontend tests and 3 Playwright role-navigation tests passed. TypeScript and production Vite build passed. All three roles, database analytics and CSV/PDF export were verified with the running API. Seed: 100 students, 20 teachers, 30 courses, 5 departments, 3 semesters, 600 comments. Seed comments are synthetic; no AI outputs are fabricated.

The [GitHub repository](https://github.com/INGKAR-HACKER/ai-enhanced-students-feedback-analysis-system) contains the complete development history. Both frontend and backend passed [GitHub Actions for the release candidate](https://github.com/INGKAR-HACKER/ai-enhanced-students-feedback-analysis-system/actions/runs/47828037165). Cloud deployment, successful live AI inference and SMTP delivery remain [open tasks](https://github.com/INGKAR-HACKER/ai-enhanced-students-feedback-analysis-system/issues). The AI provider rejected the available credential, so the local application keeps AI disabled.

## Run and deploy

See [deployment runbook](docs/deployment/RUNBOOK.md). Standard local commands:

```sh
python -m venv .venv
.venv/bin/pip install -r backend/requirements-dev.txt
cp .env.example .env
# Configure DATABASE_URL for a real PostgreSQL database.
cd backend
../.venv/bin/python -m alembic upgrade head
../.venv/bin/python -m app.database.bootstrap
../.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
# In another terminal, from frontend:
npm ci
npm run dev
```

The AI worker runs separately with `python -m app.ai.worker`. An explicit DEMO_PASSWORD is required for `python -m app.database.seed`; do not seed production. Local demonstration passwords are delivered separately and are not committed. Automated backend tests require an isolated TEST_DATABASE_URL whose database name contains `test`. Run `python -m pytest` from backend and `npm test` from frontend.

## Documentation

- [Requirements](docs/requirements/SRS.md), [backlog](docs/requirements/BACKLOG.md)
- [Architecture/use cases/sequence](docs/diagrams/architecture.md), [ER model](docs/diagrams/ER.md)
- [API reference](docs/api/README.md), [security/database/AI](docs/SECURITY-AI-DATABASE.md)
- [User manual and defense walkthrough](docs/manual/USER-MANUAL.md)
- [Sprint 1](docs/sprints/sprint-01.md), [Sprint 2](docs/sprints/sprint-02.md), [Sprint 3](docs/sprints/sprint-03.md), [Sprint 4](docs/sprints/sprint-04.md), [Sprint 5](docs/sprints/sprint-05.md), [Sprint 6](docs/sprints/sprint-06.md)

The [six merged sprint pull requests](https://github.com/INGKAR-HACKER/ai-enhanced-students-feedback-analysis-system/pulls?q=is%3Apr+is%3Amerged) record the import of the original local commits. Each [milestone](https://github.com/INGKAR-HACKER/ai-enhanced-students-feedback-analysis-system/milestones?state=all) links to its implementation record. The hosting templates still require deployment settings and the Netlify backend proxy hostname.

[Executed test evidence](docs/testing/RESULTS.md) · [Final delivery status](docs/FINAL-STATUS.md)

Actual screenshots: [Student](docs/screenshots/student-dashboard.png), [Teacher](docs/screenshots/teacher-dashboard.png), [Administrator](docs/screenshots/admin-dashboard.png).
