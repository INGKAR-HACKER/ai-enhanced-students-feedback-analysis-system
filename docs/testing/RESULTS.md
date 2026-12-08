# Executed test evidence

| Check | Actual result |
|---|---|
| PostgreSQL backend tests | 18 passed, final regression run 2.62 s |
| Frontend Vitest | 3 passed, 1 test file, 439 ms |
| TypeScript | Passed, no type diagnostics |
| Vite production build | Passed, 2,218 modules; 837 KB JS (246.51 KB gzip); bundle-size advisory |
| Playwright headless Chrome | 3 passed in 10.8 s; student 3.7 s, teacher 2.3 s, administrator 3.3 s |
| Live API smoke | All three roles login, analytics and courses returned 200 |
| Browser-origin preview proxy | Login and subsequent session lookup returned 200 |
| CSV and PDF | Teacher and administrator exports returned 200; PDF bytes generated; first institutional page rendered and visually checked |
| Dependency audit | Zero vulnerabilities reported after updating Vitest to 5.1.2 |
| Live AI | Failed verification: provider rejected environment credentials; not reported as success |
| GitHub Actions | [Frontend and backend passed](https://github.com/INGKAR-HACKER/ai-enhanced-students-feedback-analysis-system/actions/runs/47828037165) on main at `a8a9abb` |
| Production | Cloud hosting, SMTP delivery and successful live AI inference remain unverified |

Backend tests cover secure registration, sessions, password hashes, CSRF, origin checks, revocation, role scope, enrollment capacity, feedback ownership, anonymous identity omission, duplicate submissions, moderation, survey validation and AI adapter/worker contracts. Provider HTTP test responses are explicit test fixtures and never used as application output.

Playwright checks real sign-in, permitted route navigation, visible page headings and absence of the generic load-error state for all three roles. They are smoke coverage, not exhaustive button-by-button or accessibility testing. Dashboard screenshots were captured from these actual browser sessions and are saved in ../screenshots. Synthetic seed data is marked in the interface.

## Local provider update

The free Ollama integration passed 37 backend tests, TypeScript validation, the frontend production build and a new teacher browser check. Real inference and persistence were verified. See [local AI evidence](LOCAL-AI.md) for measurements and known quality limits.
