# Hosting independently of the Mac

The Cloudflare Quick Tunnel is a temporary demonstration. It depends on the Mac and its network. That generated `trycloudflare.com` hostname cannot be moved to Render. Cloud hosting provides a new `onrender.com` URL; the GitHub repository link stays the same.

## Deploy the prepared cloud demonstration

1. Open [Deploy Campus Insight on Render](https://render.com/deploy?repo=https://github.com/INGKAR-HACKER/ai-enhanced-students-feedback-analysis-system).
2. Sign in to Render, using GitHub if desired, and allow access to this repository.
3. Review the Blueprint: one **Free** Docker web service and one **Free** PostgreSQL database. This configuration creates no paid worker or model server. If Free is unavailable, stop and review pricing before selecting anything paid.
4. Choose **Deploy Blueprint** and wait until the web service is live. Open its assigned HTTPS URL, ending in `onrender.com`.
5. In the web service's **Environment** page, reveal the generated `DEMO_PASSWORD`. Use it with `admin@example.edu`, `teacher@example.edu`, or `student@example.edu`. It is a new cloud password, separate from the local and tunnel demonstrations. Keep it out of GitHub and logs.

This performs a fresh deployment from source. The container builds the React frontend, serves it and FastAPI from one origin, runs migrations, and initializes only generated demonstration data in the new managed database. It does not copy any database from the Mac. Demonstration provisioning runs only when `INITIALIZE_SYNTHETIC_DEMO=true` and the users table is empty; it never replaces existing users or resets their passwords.

Render supplies the HTTPS origin automatically via `RENDER_EXTERNAL_URL`. For a custom domain, explicitly set `FRONTEND_URL` and `ALLOWED_ORIGINS` to that exact HTTPS origin. Keep `COOKIE_SECURE=true`.

## Free-plan limits

The URL can receive requests while the Mac is off. Render's free web service sleeps after 15 minutes without requests and wakes for the next visit, which can take about a minute. **Render's free PostgreSQL expires after 30 days.** It is suitable for a demonstration, not indefinite storage. Before expiration, migrate to another managed PostgreSQL service such as Neon, or choose a paid database after reviewing its price. Do not rely on free Render database backups.

Official references: [free-service limits](https://render.com/docs/free), [Blueprint configuration](https://render.com/docs/blueprint-spec), [deployment button](https://render.com/docs/deploy-to-render).

## Built-in AI runs on the cloud host

The updated image includes two pinned, checksum-verified real models. Multilingual MiniLM performs neural nearest-prototype sentiment and topic classification. Script detection labels English, Russian and Kazakh. LFM2.5-350M QAD Q4 generates an English summary and a practical recommendation from the classifier's English pattern reports. Its factual lists and source IDs are constrained to those reports. This is a small-model interpretation of classified patterns, not an unrestricted large language model reading every original comment. Human review remains necessary.

Completed built-in summaries also save the actual source-comment classifications for sentiment charts. On startup, up to 20 missing approved source classifications from prior completed summaries are queued for real inference; results appear only when that inference finishes. Existing valid classifications are preserved.

The models execute sequentially in short-lived CPU processes; their weights are not held together in memory. A single background worker thread shares the web process's Python runtime. No API key, Ollama service, tunnel, or connection to the Mac is used. No comments are sent to an external inference provider. The Docker build downloads only pinned model files, verifies SHA256 and includes licenses.

For a NEW deployment, the Blueprint sets `AI_ENABLED=true` and `AI_PROVIDER=builtin`. For the EXISTING Render service, open its Blueprint and choose **Manual Sync** to apply the updated configuration and rebuild from GitHub. Check that the service environment has those two values. Alternatively set them explicitly and use **Manual Deploy → Deploy latest commit**. Keep the same service to preserve its existing `onrender.com` URL, database and accounts. Do not recreate or reseed the database. Changing the model does not reset passwords.

Free CPU inference is slower than the Mac demonstration. Summaries normally use up to six recent approved comments (or the configured minimum if higher) and bounded excerpts. Classification is approximate and does not provide calibrated confidence. The generation model sees semantic findings, not full original comments, so review the linked original evidence before using recommendations. Do not call it verified until the actual cloud job completes.

Existing OpenAI and Ollama providers remain optional. They require a usable remote provider or server if the Mac is off. An explicit `AI_ENABLED=false` disables processing. These optional providers are not used as hidden fallbacks.

## Verify after deployment

Check `/api/health`, sign in with each role, export CSV and PDF, and check the AI status. If a cloud AI provider is enabled, request a summary and confirm that the job completes and its supporting feedback opens. Close the Mac and test the new URL from another device. A configuration or build check alone does not establish that a live deployment succeeded.

Deployment is not complete until Render creates the services and the actual public URL passes these checks. The repository and deployment button alone do not create an account or a running service.
