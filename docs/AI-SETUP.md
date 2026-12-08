# Free local AI with Ollama

The prepared Mac workspace uses Ollama v0.40.21 and Qwen3 1.7B. The model runs on this Mac without an OpenAI API key or per-request API charges. The smaller model was selected for this Mac's 8 GB memory and limited free disk space. Model files are under the task's work/ollama-models directory and are not committed to Git.

## Run locally

1. Install Ollama from https://ollama.com/download and run `ollama pull qwen3:1.7b`.
2. Start `ollama serve` if the service is not already running.
3. From backend, using the project virtual environment, run `python -m app.ai.configure --local`. This performs real English, Russian and Kazakh classifications and a summary. Configuration is enabled only after validation succeeds.
4. Build the frontend with `npm ci` and `npm run build`. Ensure PostgreSQL is running.
5. Run `python -m app.local_runtime --restart` from backend. It serves the frontend and API at http://127.0.0.1:5174 and starts the processing worker. Keep the terminal and Mac running.

For the prepared Mac workspace, `Start Campus Insight.command` starts the database, local model service, API and worker. `Enable AI.command` now verifies the local provider without asking for a paid API key. Ollama is configured with OLLAMA_NO_CLOUD=1 and binds to 127.0.0.1:11434. The launcher's model-service startup supports the bundled workspace binary or an installed Ollama executable.

## Configuration

```dotenv
AI_ENABLED=true
AI_PROVIDER=ollama
OLLAMA_URL=http://127.0.0.1:11434
OLLAMA_MODEL=qwen3:1.7b
```

The provider validates model JSON and stores the model name with results. It rejects incomplete output and cloud model tags. It never sends the OpenAI credential to Ollama and never falls back to paid cloud inference. Summary inputs use bounded excerpts from up to 20 recent approved comments, or the configured minimum cohort when it is larger. Full source comments remain available through the teacher's authorized evidence view.

## Verification and limitations

Real inference was performed on English, Russian and Kazakh comments. A six-example check with clear positive/negative comments produced the expected sentiment on all six. Language labels were correct on five of six. This small sample does not establish general accuracy. One initial workload recommendation contradicted its complaint. The prompt was clarified and the resulting summary was checked again, but evidence relevance and recommendation quality still require a person to review the original comments.

The worker processed three synthetic seeded comments and saved sentiment, topics, language and the qwen3:1.7b model label in PostgreSQL. A teacher summary over eight approved source comments and its evidence-linked recommendations were saved and retrieved through the authenticated API. New approved submissions are queued automatically. Administrator AI monitoring can queue earlier unprocessed comments in batches.

The OpenAI adapter remains available by setting AI_PROVIDER=openai and configuring a valid funded project key. `python -m app.ai.configure` verifies it privately before saving. The prior OpenAI attempt returned HTTP 429 quota exhaustion. No cloud deployment or successful paid-provider test is claimed by the local verification.
