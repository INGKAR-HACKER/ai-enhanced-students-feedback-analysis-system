# Sprint 5 — Analytics, interface and testing

Implemented database-backed institutional, teacher and student analytics; rating and feedback trends; sentiment distribution with honest empty states; course, department, category and semester comparisons; satisfaction and participation metrics; survey statistics; shared filters and search; sorting and pagination; scoped CSV and PDF exports; accessible dialogs, responsive navigation, light/dark/system themes and persistent account preferences.

Executed checks: 18 PostgreSQL backend tests passed in 2.62 seconds. Three frontend tests passed under Vitest 5.1.2. TypeScript validation and production Vite build passed; the bundle emitted a size advisory (837 KB uncompressed), which remains an optimization item. Dependency audit after the Vitest update reported zero vulnerabilities. Live local smoke requests succeeded for all three roles, course listings and database analytics. Teacher and administrator CSV and PDF exports returned HTTP 200; the institutional PDF was rendered with Poppler and its first page was visually reviewed without overlap or clipping. PDF Unicode font coverage beyond the standard font remains a limitation until an appropriate licensed font is packaged.

Actual local totals: 100 students, 20 teachers, 30 distinct courses, 600 approved feedback, 1,500 enrollments. Institutional average course rating 3.29/5; these are calculated synthetic seed results. Browser landing page was opened and visually reviewed. Full browser role traversal and cross-device production verification remain separate acceptance checks; do not infer them from API tests.

Review: role scope is enforced in backend aggregation and exports, and anonymous authors are omitted. AI integration contract tests pass, while the real provider credential was rejected. No successful live AI result is claimed.

Retrospective: the app-bundled Node runtime rejected native modules on macOS. A workspace-local official Node 22.14.0 runtime successfully built and tested the frontend. Alternate Vite configuration loading recovered a responsive local preview.
