# Sprint 2 — Database and authentication

Objective: persist the university model in PostgreSQL and secure access by role.

Completed: 27-table normalized schema; frozen Alembic migration; unique and check constraints; indexed foreign keys and worker polling; student registration; Argon2 password hashing; opaque HttpOnly sessions; hashed session/reset tokens; CSRF and origin enforcement; database-backed authentication throttling; logout and password-change revocation; profile settings; SMTP reset delivery adapter; explicit first-admin bootstrap; opt-in synthetic seed script.

Acceptance and checks: the initial migration was applied to local PostgreSQL 18.1. Six authentication tests passed in 0.79 seconds against an isolated PostgreSQL test database. Tests covered persistence and password verification, rejection of public administrator registration, validation, origin checks, CSRF, logout revocation, profile updates, password changes, unavailable SMTP and invalid reset links. No SQLite fallback was used.

Review: frontend dependencies are locked. Initial Vitest advisories were resolved by updating to version 5.1.2; installation audit reported zero vulnerabilities. Seed scripts require an explicit password and refuse production; synthetic comments have no fabricated sentiment classifications.

External dependencies: cloud PostgreSQL has not been provisioned; SMTP delivery is implemented but requires server settings. Local persistence is verified further in Sprint 5/6. The seed is executed and counts are recorded in the delivery evidence.

Retrospective: a dedicated test database and an explicit destructive-test guard protect application data. Database-backed sessions allow immediate revocation when account access changes.
