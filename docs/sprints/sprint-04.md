# Sprint 4 — Artificial intelligence

Implemented a real server-side OpenAI Responses API adapter with strict JSON schemas, sentiment and topic classification, English/Russian/Kazakh input, redaction of contact details, advisory summaries, evidence ID validation and persisted recommendations. A PostgreSQL worker claims jobs with skip-locked leases, recovers stale processing, retries transient failures up to four attempts and rejects stale results after edits. Staff scope applies to summaries and supporting evidence. Operator monitoring supports bounded batch queueing and retry.

Checks: the backend suite reached 18 passing tests in 2.64 seconds. Provider tests intentionally replace HTTP responses to isolate output validation, multilingual request preservation, rate-limit handling, fabricated evidence rejection and worker persistence. These are contract tests, not live AI proof. A separate real API verification was performed with one synthetic comment: the provider rejected the environment credential. Local AI remains disabled; no artificial results were inserted.

Review: implementation is present; successful live AI acceptance is blocked by a valid provider key. The key is never written to source or the frontend. Confidence is null because the selected model does not provide calibrated sentiment probabilities. Summaries use at most 100 recent approved comments and require the configured minimum cohort size.

Retrospective: explicit provider failure states prevent an attractive dashboard from misrepresenting unavailable AI as a successful analysis. API and UI route integration and final browser checks continue in Sprint 5.
