# CLAUDE.md

Project rules for Claude Code. Read this before every task.

## What this project is

A question-answering service for math teachers, built on Open Up Resources 6-8 Math, 1st and 2nd Editions (based on IM 6-8 Math, CC BY 4.0). Only the public student pages are loaded (the teacher guide requires a login). A teacher asks a question about a lesson and gets an answer grounded in the curriculum text, with citations to the lesson and section it came from.

This is an interview project. The owner (Michael) must be able to explain every file. Keep code simple, readable and well named. Prefer clarity over cleverness. No unused code, no speculative features.

Read `ARCHITECTURE.md` and `DECISIONS.md` before proposing any design change. Do not change the architecture without asking.

## Scope and size (read first)

The brief is a roughly 60 minute task where shortcuts are expected. The build ends at slice 5 (real model) plus the README. Slice 6 (front end), slice 7 (all of Grade 6) and slice 8 (CDK) are out of scope unless I ask for them; the AWS design lives in `ARCHITECTURE.md`.

Keep everything from here on minimal:
- One focused test per behavior. Do not add tests for trivial getters, wiring or variations of the same case.
- No speculative abstractions, options or features beyond the current slice.
- Prefer fewer, clearer files and short functions.
- The goal is code the owner can explain in an interview, not maximum coverage.

## How to work with me

- Start every task in Plan Mode. Propose the plan, list the files you will create or change, and wait for approval.
- Work in small slices. One slice per task. Do not build ahead.
- After each change, run the tests and the linter, and show me the results.
- When you make a non-obvious choice, explain it in one or two sentences so I can add it to `DECISIONS.md`.
- I am new to Python but have 35 years of Java/Spring experience. When you introduce a Python idiom, relate it to the Java/Spring equivalent in one line.
- Never commit secrets. Never print the API key.

## Tech stack

- Python 3.12, managed with `uv`
- FastAPI, Pydantic v2, pydantic-settings
- rank-bm25 for search, snowballstemmer for stemming, BeautifulSoup + httpx for content loading, pyyaml for config files
- anthropic SDK for the Claude adapter
- Mangum to run the FastAPI app on AWS Lambda
- pytest for tests, ruff for linting and formatting
- Frontend (out of scope unless asked): React + Vite + TypeScript, in `frontend/`
- Infrastructure (out of scope unless asked): AWS CDK in Python, in `infra/`

Do not add other dependencies without asking.

## Architecture rules (ports and adapters)

- `app/ports/` holds interfaces as `typing.Protocol`: `Retriever`, `LLMClient`, `Cache`, `IndexStore`, `ContentSource`.
- `app/adapters/` holds implementations. Adapters may import ports and domain. Ports and domain never import adapters.
- `app/service/qa_service.py` holds the six-step question flow. It depends only on ports and domain, received through its constructor.
- `app/container.py` is the only place that chooses concrete adapters, based on config.
- `app/api/` holds FastAPI routes and request/response models. Routes are thin: validate, call the service, return.
- `ingestion/` is a command-line tool. It is never exposed through the API.
- The prompt template lives in `app/prompts/answer_prompt.txt`, not in code.

## Project layout

```
backend/
  app/
    main.py          # FastAPI app and Lambda handler (Mangum)
    config.py        # Settings from environment variables
    container.py     # Wires adapters
    api/             # Routes and API models
    service/         # QA service
    domain/          # Passage, Answer, Filters, errors
    ports/           # Protocols
    adapters/        # open_up_source, open_up_parser, text_normalizer, bm25_retriever, local_file_store, mock_llm, claude_llm, memory_cache
    prompts/
  ingestion/         # fetch, parse, chunk, build index
  tests/
content/units.yaml   # Which grades/units to load
frontend/
infra/
```

## Behavior rules

- Response shape: `{status, answer, sources[], latency_ms}` where status is `answered`, `not_found` or `degraded`.
- Validation: reject empty questions and questions over 500 characters with HTTP 400 and a helpful message.
- Relevance gate (see `DECISIONS.md` for the data behind it), applied before any model call:
  - The question names a lesson that exists: pass; the model's INSUFFICIENT marker decides relevance.
  - The question names a lesson that does not exist: `not_found`.
  - No lesson named: pass only if the best passage matches at least `RELEVANCE_MIN_TERMS` query terms, scores at least `RELEVANCE_SCORE_FLOOR`, and matches at least `RELEVANCE_MIN_TERM_SHARE` of the stemmed query terms.
  - On `not_found`, include the closest passages when any match; otherwise empty sources and a message naming the loaded grade and unit.
  - The gate leans toward passing: a wrongly rejected question is a visible failure, while a weak question that passes is still caught by the model layer. Do not tune it further against the small eval set.
- Model calls: 10 second timeout. No retry on timeout. One retry with jittered backoff on connection errors, 5xx and 429. Circuit breaker: 5 failures in 60 seconds opens it for 30 seconds.
- On model failure, return `degraded` with HTTP 200 and the passages.
- Verify citations after the model answers. Drop any citation that does not match a passage that was sent.
- Cache failures fail open: log and continue without the cache.
- The cache key includes the normalized question, the filters and the index version.
- Logs are structured JSON with request_id, status, per-step timings, top score, cache_hit, model. Never log personal data.

## Config (environment variables)

`LLM_PROVIDER` (mock | claude), `MOCK_LLM_MODE` (normal | slow | down | garbage), `ANTHROPIC_API_KEY`, `CLAUDE_MODEL`, `LLM_TIMEOUT_S`, `RELEVANCE_MIN_TERMS`, `RELEVANCE_SCORE_FLOOR`, `RELEVANCE_MIN_TERM_SHARE`, `INDEX_PATH`, `CACHE_TTL_S`, `MAX_QUESTION_CHARS`.

Load from `.env` locally. `.env` is in `.gitignore`. Provide `.env.example` with no real values.

## Testing

- Every slice includes tests, kept lean (one focused test per behavior). Tests use `MockLLM`, never the real API.
- Each failure mode in `ARCHITECTURE.md` has at least one test.
- `tests/fixtures/` holds a few saved lesson pages so parser tests never hit the network.
- `tests/eval_questions.yaml` holds teacher questions with the expected lesson. A test checks retrieval finds it.

## Commands

- Run API: `uv run uvicorn app.main:app --reload` (from `backend/`)
- Tests: `uv run pytest`
- Lint/format: `uv run ruff check . && uv run ruff format .`
- Load content: `uv run python -m ingestion.run --units ../content/units.yaml`

## Licensing

Use only Open Up Resources 6-8 Math, 1st and 2nd Editions (CC BY 4.0), per https://www.openupresources.org/math-curriculum/licensing/. Include this attribution in the README and the API responses' source metadata: "Open Up Resources 6-8 Math, 1st and 2nd Editions, © Open Up Resources, licensed under CC BY 4.0, based on IM 6-8 Math authored by Illustrative Mathematics. Download at openupresources.org." The licensing page requires "Download at openupresources.org." on every digital page view.

Exclusions:
- Never load the 3rd Edition (CC BY-NC) or IM v.360 (CC BY-NC).
- Never load Pre-Unit, Mid-Unit or End-of-Unit Assessments (not CC licensed).
- Only load English pages (Spanish-text images are not CC BY).
- Never log in or load teacher-only pages.
- Do not use the Open Up Resources or IM names or logos as a product name.
