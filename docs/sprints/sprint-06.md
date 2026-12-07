# Sprint 6 — Deployment preparation and delivery

Implemented Docker API/worker images, a persistent PostgreSQL Compose volume, GitHub Actions configuration, Render web/worker blueprint, Netlify SPA routing and same-origin API proxy template, environment examples, operational documentation and a local release candidate. Actual main and six sprint branches preserve development commits; no dates were fabricated.

Verified locally: PostgreSQL health; seeded data available across new independent HTTP sessions; all three roles can authenticate and query scoped records; CSV/PDF generation. The React frontend runs locally. Cloud deployment, cross-device production persistence, GitHub push/PRs/issues/milestones and hosted CI were not executed: account connections were unavailable. Git credential-helper verification found no authenticated GitHub credential. The available environment AI credential was rejected by the real API; SMTP is unconfigured.

Acceptance status: local source and deployment configuration delivered; external production acceptance is pending. Netlify requires replacing the backend proxy template with the verified Render origin. Never deploy the local synthetic accounts as production accounts. The release candidate is not a claim of completed production acceptance.

Retrospective: an urgent defense deadline prioritized a working local demonstration and transparent evidence. No fake URLs, AI conclusions, remote history or production test results were supplied.
