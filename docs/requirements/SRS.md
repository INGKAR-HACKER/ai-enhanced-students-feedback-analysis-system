# Software requirements specification

Campus Insight is the product interface for the **AI Enhanced Students Feedback Analysis System**. It addresses fragmented university feedback, limited visibility into recurring concerns, and the need for privacy-preserving analysis. The audience is students, assigned teachers, and university administrators.

## Functional requirements and acceptance

| ID | Requirement | Acceptance |
|---|---|---|
| AUTH | Student registration; administrator-provisioned staff; revocable sessions | Registration persists a student; privileged roles cannot be selected publicly; invalid or expired sessions return 401 |
| ACADEMIC | Faculties, departments, semesters, courses, offerings, enrollments | Only administrators mutate academic structures; students enroll in open offerings |
| FEEDBACK | Five category ratings; anonymous submissions; ownership and editing window | Each enrollment has at most one feedback record; teachers never receive anonymous author IDs or names |
| SURVEY | Administrator survey creation, questions, student responses | Responses validate question membership, types and required answers; one response per student |
| AI | English, Russian, Kazakh classification and evidence-based synthesis | Real backend API calls, validated output and persisted results; unconfigured state without credentials |
| ANALYTICS | Scoped statistics, trends, comparisons, CSV/PDF | Values come from visible approved database rows; export observes the same scope |
| ADMIN | User, academic, moderation, settings, audit and AI operations | All mutations require an administrator session and a CSRF token |
| PROFILE | Profile, password, theme and notifications | Personal changes persist; passwords are hashed; notifications are owner-scoped |

## Non-functional requirements

PostgreSQL is the only supported application database. Use normalized relations, constraints, indexes, migrations and explicit transactions. Frontend authentication uses an opaque HttpOnly cookie, never browser token storage. Server authorization is authoritative. Keep API keys on the backend, redact likely contact details before AI processing and do not expose raw provider errors. Apply TLS, exact CORS origins, secure cookies, backups and a managed database in production. Accessible labels, keyboard navigation, responsive layouts and both color schemes are required. AI results are advisory, timestamped and tied to actual source records.

## Delivery constraints

Six actual development branches and sprint records track implemented work. External GitHub, cloud database, hosting and email capabilities depend on authenticated accounts. No remote operation is successful until its returned state is verified. Test fixtures may isolate provider behavior but must never be presented as live AI results. Seed data is explicitly synthetic.
