# Delivery and acceptance status

This is a working **local release candidate**, not a verified production deployment.

| Requested delivery | Actual status |
|---|---|
| Frontend | Local React/Vite site at http://127.0.0.1:5174; production build passed |
| Backend | Local FastAPI at http://127.0.0.1:8000; OpenAPI at /api/docs |
| Database | Real PostgreSQL 18.1, 27 tables; data stored in the workspace cluster; no browser-storage substitute |
| Cloud database / public URLs | Not provisioned; authenticated hosting/database accounts required |
| GitHub | Not uploaded; no verified GitHub connection or stored Git credential was available |
| AI | Real integration and durable queue implemented; live request rejected the environment credential; local AI disabled |
| Password-reset email | Implemented SMTP adapter; SMTP service unconfigured |
| Demonstration accounts | student@example.edu, teacher@example.edu, admin@example.edu; generated password delivered separately, never committed |
| Automated tests | 18 backend and 3 frontend tests passed; 3 Playwright role-navigation tests passed in 10.8 s |
| Synthetic seed | 100 students, 20 teachers, 30 courses, 5 departments, 3 semesters, 90 offerings, 1,500 enrollments, 600 feedback |
| Source history | main, six actual sprint branches and release candidate tag; no fabricated dates or remote PR claims |
| Documentation | Requirements, backlog, architecture/ER/use cases/sequence, API, security/AI/database, user manual, deployment and six sprint records |

Verified features include authentication/authorization, server-side anonymous privacy, enrollment, feedback and ratings, surveys, moderation, academic management, notifications, profiles, themes, scoped analytics and CSV/PDF generation. Separate HTTP sessions for all roles confirmed stored database records. A browser-origin sign-in through the preview proxy returned 200 after the preview origin was added and the backend restarted.

Remaining acceptance: successful real AI inference and summaries with a valid key; SMTP delivery; cloud deployment and multi-device verification; GitHub account verification, repository creation, push, sprint PRs/issues/milestones and hosted CI; deeper accessibility, load and security review; Unicode PDF font packaging. Netlify/Render/Docker/CI files are configuration, not evidence that hosting or container execution succeeded.

Academic defense should describe AI as implemented but unconfigured in this environment and clearly identify all seeded records as synthetic. Do not present this local release candidate as production-ready without completing the remaining checks.
