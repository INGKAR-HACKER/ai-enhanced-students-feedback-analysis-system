# Enable live AI locally

Run `python -m app.ai.configure` from `backend` in a terminal using the project's virtual environment. Enter an OpenAI API key at the hidden prompt. The command sends three synthetic comments in English, Russian and Kazakh and requests a summary with supporting feedback IDs. The key and `AI_ENABLED=true` are saved to the ignored `.env` only after every verification succeeds. Failed verification preserves the previous configuration. The key is never printed.

If verification fails, the terminal reports a fixed diagnostic code and the HTTP status. It distinguishes invalid authentication, denied access, unsupported regions, unavailable models, exhausted credits or limits, and transient rate limits. It never prints the provider's raw message, which can contain credential fragments. A sanitized `.ai-setup-status.json` is saved locally and ignored by Git. Press Return to retry or enter `q` to quit. Billing or quota failures need attention from the API account owner before retrying.

Build the frontend using `npm run build`, ensure PostgreSQL is running, and start `python -m app.local_runtime --restart` from `backend`. This local launcher reads the project's `.env`, serves the frontend and API on `http://127.0.0.1:5174`, and starts the durable worker. Keep the terminal open. The launcher is for development use. Production continues to use the separate API and worker described in the deployment runbook.

For the prepared Mac workspace, the separately delivered `Enable AI.command` opens the hidden key prompt and restarts the local app after successful verification. `Start Campus Insight.command` restarts the existing database, website and worker without reseeding or deleting data.

Sign in as administrator, open AI monitoring and queue a batch of approved feedback. Open the teacher AI analysis view, select a course with enough approved comments and request a summary. New approved feedback is queued automatically. The worker saves completed sentiment results, summaries and recommendations in PostgreSQL. Stored model output and completed job statuses provide the evidence that live analysis succeeded.

During this change the existing environment credential was rejected by the provider. AI remains disabled until a replacement credential passes verification. Contract tests use explicit HTTP fixtures and do not establish live provider success.
