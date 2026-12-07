# API reference

Interactive API: `/api/docs`; machine-readable OpenAPI: `/api/openapi.json`. The application generates complete typed request contracts from Pydantic. Authentication uses an HttpOnly session cookie. Mutating authenticated requests require `X-CSRF-Token` matching the readable CSRF cookie. Sessions expire and are revoked on logout, password change, role changes and deactivation.

| Group | Routes | Access |
|---|---|---|
| Authentication | /api/auth/register, login, logout, me, profile, password, forgot-password, reset-password | public student registration; own account |
| Reference / academic | /api/reference, /api/courses, /api/enrollments | authenticated; teacher assignment scope |
| Administration | /api/admin/users, faculties, departments, semesters, courses, offerings, enrollments, settings, audit-logs | administrator |
| Feedback | /api/feedback, /api/feedback/{id}, /api/feedback/{id}/moderation | own student records; assigned teacher approved records; moderation admin |
| Surveys | /api/surveys, /api/surveys/{id}/responses, /api/surveys/{id}/results | student participation; admin management/results |
| AI | /api/ai/status, summaries, jobs, queue, jobs/{id}/retry | assigned teacher summaries; admin operations |
| Analytics / export | /api/analytics, /api/reports/csv, /api/reports/pdf | role-scoped; staff exports |
| Operations | /api/health | public dependency status, no secrets |

Validation returns 422, unauthorized access 401, insufficient permissions 403, missing records 404, conflicts 409 and unavailable external features 503. Lists use page/page_size with server limits. The test database must be isolated and named with `test`; tests deliberately recreate its schema.
