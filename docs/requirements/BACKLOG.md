# Product backlog and user stories

| Priority | Story | Sprint | Acceptance |
|---|---|---|---|
| P0 | As a student I can securely create my account | 2 | Unique normalized email, Argon2 password hash, student role only |
| P0 | As an administrator I provision staff and academic structure | 2–3 | Server-side role enforcement and audit trail |
| P0 | As a student I enroll and evaluate my learning | 3 | Enrollment and five ratings persist in PostgreSQL |
| P0 | As a student I can remain anonymous to staff | 3 | No author or enrollment identifiers in staff feedback responses |
| P0 | As a teacher I see only my assigned offerings | 3 | Cross-teacher reads and exports denied or scoped out |
| P1 | As a student I answer university surveys | 3 | Required answers and single-response constraint |
| P1 | As a teacher I understand multilingual comments | 4 | Validated sentiment/topics from configured AI; explicit unavailable states |
| P1 | As a teacher I receive suggestions tied to actual feedback | 4 | Summary contains evidence IDs within the selected course/semester |
| P1 | As staff I compare results and export reports | 5 | Database aggregation; filters shared by charts and exports |
| P1 | As a user I manage profile, password, theme and notifications | 3–5 | Changes survive a new authenticated session |
| P0 | As a maintainer I can reproduce and deploy the application | 6 | Docker, migrations, CI, environment templates and deployment runbook |

Planned sprint acceptance is not a claim of completion. Each sprint report records actual checks and remaining dependencies.
