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

## AI also needs a cloud provider

The free Ollama model on the Mac does not move to Render's small free web instance. This Blueprint deliberately reports AI as unavailable until a real cloud provider is configured. Other application features continue to work. Do not describe this initial cloud deployment as having working AI.

For the existing OpenAI adapter, add a valid `OPENAI_API_KEY` with available quota, set `AI_PROVIDER=openai` and `AI_ENABLED=true`, then redeploy. Provider access can incur charges; review its pricing before enabling it. Enter keys only in Render's secret environment settings. The runtime starts the durable AI worker with the web server when AI is configured. On the free plan both stop during inactivity and resume when the web service wakes.

Alternatively, configure an independently hosted Ollama service via `AI_PROVIDER=ollama`, `OLLAMA_URL`, and `OLLAMA_MODEL`, then enable AI. It must remain available without the Mac. Never expose an unauthenticated private Ollama endpoint or the Mac's database publicly. Provisioning such a model service is a separate deployment and may require a paid plan.

## Verify after deployment

Check `/api/health`, sign in with each role, export CSV and PDF, and check the AI status. If a cloud AI provider is enabled, request a summary and confirm that the job completes and its supporting feedback opens. Close the Mac and test the new URL from another device. A configuration or build check alone does not establish that a live deployment succeeded.

Deployment is not complete until Render creates the services and the actual public URL passes these checks. The repository and deployment button alone do not create an account or a running service.
