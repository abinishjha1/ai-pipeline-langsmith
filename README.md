# RAG · Document Q&A

[Open the public demo](https://huggingface.co/spaces/abinish/RAG) · [Abinish Jha](https://www.abinish.com/)

Upload a PDF, ask a question and expand the sources to inspect numbered passages, page numbers and revisions. Replace a policy by uploading its new version under the same filename. The next answer uses the new index.

| | Public demo | Private deployment |
|---|---|---|
| Interface | Streamlit on Hugging Face | Next.js and Tailwind with FastAPI |
| Documents | Per-session in-memory Qdrant | PostgreSQL passages and persistent Qdrant vectors |
| Access | Anyone with the link | Supabase login and server-side team and role checks |
| Analytics | Current session | Per-user or team totals for 30 days |
| Cache | Bounded session memory | Redis answers for one hour and last turn for 30 minutes |

## How a question travels

1. Extract text by page, append detected tables and optionally OCR sparse pages with Tesseract. The limits are 15 MB, 250 pages and 25 scanned pages per file. Splitting uses 500 characters with 50 characters of overlap.
2. Resolve short follow-ups using the previous exchange. Check the exact cache first. For eligible standalone questions, semantic reuse requires a matching ordered signature and cosine similarity of at least 0.93. Changing documents, model or reranking changes the cache scope.
3. Combine multilingual MiniLM vector search and BM25 using reciprocal rank fusion. Optionally rerank with a multilingual cross-encoder. Compress up to four passages to a combined budget of 1,650 characters.
4. Stream a draft. An explicitly selected backup can take over before the first text arrives. If the final answer has no valid source numbers or includes out-of-range references, replace it with an abstention. Citation validation checks numbering only. Read the passages to verify factual support.
5. Record feedback, latency, model calls, cache hits and tokens. Token counts are estimated when usage is missing. Set TOKEN_PRICES to a JSON object mapping Provider/model to a pair of USD prices per million input and output tokens. Unconfigured prices remain unknown.

## Run the public interface

Use Python 3.12. Install the Tesseract language packs listed in packages.txt for scans, or set OCR_LANGS=eng for an English-only installation.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Add one provider key to .env
streamlit run app.py
```

Use approved public files. The selected provider receives your question, matching passages and relevant prior context. Personal keys pass through the server. Use restricted test credentials only. Reloading starts a new workspace. Indexing downloads model weights on first use. The public limit is 5,000 passages per workspace.

| Provider | Secret | Model override |
|---|---|---|
| Gemini | GEMINI_API_KEY or GOOGLE_API_KEY | GEMINI_MODEL |
| OpenAI | OPENAI_API_KEY | OPENAI_MODEL |
| Anthropic Claude | ANTHROPIC_API_KEY | ANTHROPIC_MODEL |
| Groq | GROQ_API_KEY | GROQ_MODEL |
| DeepSeek | DEEPSEEK_API_KEY | DEEPSEEK_MODEL |
| OpenRouter | OPENROUTER_API_KEY | OPENROUTER_MODEL |
| Mistral | MISTRAL_API_KEY | MISTRAL_MODEL |
| Custom | COMPATIBLE_API_KEY | COMPATIBLE_MODEL |

For an additional OpenAI-compatible provider, the operator sets COMPATIBLE_BASE_URL to its HTTPS base, COMPATIBLE_MODEL and COMPATIBLE_API_KEY. RAG appends /chat/completions. Other protocols need a dedicated adapter in src/providers.py. Available model IDs and quotas vary by account.

## Run the private workspace

1. Copy .env.example to .env. Set a provider key and a random hexadecimal POSTGRES_PASSWORD. Set SUPABASE_URL and SUPABASE_ANON_KEY for a project with email and password login. Only the public anonymous key belongs in this field.
2. Create a test user in Supabase Auth. Replace the example key in RAG_MEMBERS with that user's UUID. Assign a team and a role of viewer, editor or admin. Unlisted accounts are denied. Recreate the API container after membership changes.
3. Run `docker compose up --build` and open http://localhost:3000. Rebuild the web image if the Supabase URL or public key changes. Sign in again when the access token expires.
4. Editors can upload team or editor documents. Admins can also restrict uploads to admins, inspect history and archive uploads. Viewers can ask questions about team documents. Both search methods use the accessible revision set. The private limit is 10,000 active passages per team.

The API exposes GET /api/workspace, POST /api/documents, DELETE /api/documents/{revision}, POST /api/ask (newline-delimited JSON), PUT /api/feedback/{id}?rating=1 and GET /api/metrics. Supply a Supabase bearer access token. A question includes question, session (UUID), provider and optional fallback, semantic and rerank fields.

**Optional Drive import.** Give a service account read-only access to a dedicated folder of approved PDFs. Place its credentials in the ignored drive-key.json file, readable by the worker. Set DRIVE_TEAM, DRIVE_FOLDER and DRIVE_AUDIENCE. Start with `docker compose --profile drive up --build`. The worker polls direct PDF children, versions changed content and archives missing or oversized entries after a complete listing. Drive sharing rules are not replicated. Every imported file uses the configured audience.

**Deployment boundaries.** This is a local reference deployment. Archiving preserves previous passages and vectors. Activity records are retained beyond the 30-day reporting window. Plan retention, cleanup, backups, TLS, upload limits and access reviews before using sensitive material. Keep tracing off for private documents unless approved. RAG_TRACE=1 with LANGSMITH_TRACING=true and LANGSMITH_API_KEY enables summary tracing. Provider integrations can also trace prompts and content.

## Check the results

```bash
pip install -r requirements-private.txt
python -m pytest -m "not integration"
npm ci && npm run build
python evaluate_rag.py
python evaluate_rag.py --rerank
```

The included two-page PDF has five retrieval checks across English, Hindi and Nepali. The baseline retrieved the expected page and phrase in four passages or fewer on 5/5 questions, with mean reciprocal rank 0.90. This small regression check does not measure generated answer accuracy.

For optional paid faithfulness scoring, install requirements-eval.txt in a separate Python environment and run `python evaluate_rag.py --ragas --provider Gemini`. Configure the generation provider and an OpenAI judge key. JUDGE_MODEL selects the judge. Only the public fixture is evaluated. Abstentions are reported separately.

GitHub Actions runs the UI build, Compose validation and Python tests with disposable PostgreSQL and Redis services. The database test uses in-memory Qdrant and deterministic embeddings. The earlier LangGraph routing experiment remains separate from the document application. To publish the public app after successful checks, configure a restricted HF_TOKEN repository secret and manually run **RAG checks** on main. The deployment preserves the Space SDK configuration.
