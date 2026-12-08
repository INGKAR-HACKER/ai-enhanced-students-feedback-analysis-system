# Free local AI verification

## Executed checks

- Installed official Ollama v0.40.21 and verified its download SHA-256.
- Downloaded Qwen3 1.7B. The local server detected the Apple M3 graphics processor.
- Ran real classification requests on English, Russian and Kazakh synthetic comments and validated the JSON responses.
- Six clear positive/negative examples produced the expected sentiment on six of six. Language labels matched on five of six. This is a small smoke sample, not an accuracy benchmark.
- Processed three synthetic seeded feedback records through the durable worker. PostgreSQL stored completed status, sentiment, topics, language and the qwen3:1.7b model name.
- Generated a teacher summary from eight approved source comments. The summary and evidence-linked recommendations were stored and returned by the authenticated API.
- The final backend regression suite passed 37 tests in 2.92 seconds. TypeScript and the Vite production build passed. The existing bundle-size advisory remains.
- The new Playwright teacher check passed in 5.3 seconds, including reading a completed local summary and opening its supporting feedback. The screenshot is saved in ../screenshots/local-ai-teacher.png.

## Quality limits

The small model can misidentify languages and produce weak or contradictory recommendations. An initial workload suggestion contradicted the complaint. The prompt was clarified and real summaries were generated again, but recommendation quality and citation relevance still require human review. Schema validation and valid source IDs alone do not establish factual correctness. Numerical sentiment confidence is constrained to null because this model does not provide calibrated probabilities.

## Runtime

The application selects AI_PROVIDER=ollama with qwen3:1.7b. The model service binds to 127.0.0.1:11434 with cloud features disabled. The API and built frontend are served together at http://127.0.0.1:5174 and the local launcher manages the processing worker. Local inference does not require an OpenAI key or paid API credits. The Mac and local services must remain running. Internet access was used for installation and the model download.
