# Build plan

Interviews: Rich Tuesday 10:00 AM ET, Amro Tuesday 1:00 PM ET (confirm with Chelsea).
Total build estimate: about 15 hours across Friday to Monday.

**Scope update (Friday):** the build ends at slice 5 plus the README (slice 9). Slices 6, 7 and 8 are cut unless there is spare time on Monday; the brief's "theoretical AWS" item is covered by ARCHITECTURE.md section 5. Sunday is for studying the code and rehearsing, not building.

Revised schedule: Saturday slices 3, 4, 5. Sunday README, code walkthrough, failure demo rehearsal. Monday full rehearsal and Amro prep; optional tiny front end.

## How to run each slice in Claude Code

1. Open the project in VS Code and open the Claude Code panel.
2. Switch to Plan Mode (Shift+Tab).
3. Paste the slice prompt below.
4. Read the plan. Correct anything you disagree with. Approve.
5. Review each diff. Ask "explain this" for anything unclear before accepting.
6. Run the tests yourself: `uv run pytest`.
7. Commit: `git commit -m "Slice N: <what it does>"`.
8. Add one line to the "How AI tools were used" section of DECISIONS.md if something interesting happened.

If a slice goes off the rails, do not keep patching. Run `git restore .` (or `git reset --hard` to the last commit) and restart the slice with a clearer prompt.

## Slice 0: Setup and Python basics (done Friday)

Do this yourself, not with Claude Code.

- Install Homebrew, `uv`, Node.js (LTS), git if missing.
- Create a Claude Console account, add about $5 of credit, create an API key. Do not put it in your shell profile.
- Create the repo folder, `git init`, add CLAUDE.md, ARCHITECTURE.md, DECISIONS.md, BUILD_PLAN.md. First commit.
- Python crash course (1 to 2 hours): the FastAPI tutorial "First Steps" through "Request Body", plus Pydantic basics. Focus on: indentation, type hints, `list[str]`, dataclasses vs Pydantic models, `with` statements, exceptions, `async` basics.

## Slice 1: Content loader (done Friday)

> Read CLAUDE.md and ARCHITECTURE.md. Implement slice 1: the ingestion pipeline for Grade 6 Unit 2 of Open Up Resources 6-8 Math (2nd Edition, CC BY 4.0, public student pages only). First, check the site's robots.txt and confirm the lesson URL structure and that the pages are the CC BY 4.0 edition; report back before fetching anything. Then: ContentSource port, OpenUpSource adapter, fetch with polite rate limiting (1 request per second) and a local cache of raw pages, parse into curriculum sections, chunk by section with metadata, write chunks to JSON. Save 2 or 3 raw pages to tests/fixtures and write parser tests against them. Do not build the search index yet.

Check: chunks JSON exists; each chunk has grade, unit, lesson, section, url, text; tests pass.

## Slice 2: Search and relevance gate (done Friday)

> Implement slice 2: Retriever port, BM25Retriever adapter, IndexStore port with LocalFileStore, versioned index with a "current" pointer, and filters by grade/unit/lesson. Create tests/eval_questions.yaml from the example questions in ARCHITECTURE.md with the expected lesson for each, and a test that checks the expected lesson appears in the top 5.

Check: eval test passes for questions 1 to 5. Note the top score for question 7 (off-topic); it informs the relevance threshold.

## Slice 3: Core flow with mock model (Saturday, 2 to 3 hours)

> Read CLAUDE.md (especially "Scope and size"), ARCHITECTURE.md and DECISIONS.md D35 to D43. Implement slice 3: config.py with pydantic-settings (move the relevance defaults there as RELEVANCE_MIN_TERMS, RELEVANCE_SCORE_FLOOR, RELEVANCE_MIN_TERM_SHARE), domain models for the answer, LLMClient and Cache ports, MockLLM (normal mode only), InMemoryCache, the prompt template file, container.py, the QA service implementing flow B steps 1 to 6 (no retries or circuit breaker yet), and the routes POST /ask and GET /health. Reuse the existing query parser, retriever and relevance gate; do not change the gate. The prompt must tell the model to answer only from the numbered passages, cite them as [1], [2], and reply with the INSUFFICIENT marker when they do not answer the question; map that to not_found. Include the attribution in every response. The cache key includes the normalized question, filters and index version. Keep tests lean: API tests for answered, not_found with passages, not_found with the scope message, INSUFFICIENT mapped to not_found, empty question and oversized question.

Check: run the API, open http://localhost:8000/docs, and ask the eval questions by hand.

## Slice 4: Failure handling (Saturday, about 2 hours)

> Implement slice 4: MockLLM modes slow, down and garbage; the 10 second timeout; one jittered retry on fast failures only (D12); the circuit breaker (D13); citation verification (D10); cache fail-open (D14); structured JSON logging with request_id and per-step timings. One focused test per failure mode in ARCHITECTURE.md section 4.

Check: switch MOCK_LLM_MODE and watch each failure in /docs. This is the most important slice. Do not cut it.

## Slice 5: Real model (Saturday, about 1 hour)

> Implement slice 5: the ClaudeLLM adapter using the anthropic SDK, reading the key from settings. Map SDK errors to our typed errors (timeout, unavailable). Tests still use MockLLM only. Add .env.example.

Check: with LLM_PROVIDER=claude, the answerable eval questions return grounded answers with citations, and the model replies INSUFFICIENT for the answer-key and "dividing fractions" questions (D36, D42). Record what happens in DECISIONS.md. Do not retune the gate (D43) unless the model layer clearly fails.

## Slice 9: README and rehearsal (Sunday and Monday)

README contents:
- What it is, who it is for, and the brief it answers
- How to run it (setup, load content, start the API, use /docs, switch MOCK_LLM_MODE)
- The attribution line, including "Download at openupresources.org."
- Links to ARCHITECTURE.md and DECISIONS.md
- Known limitations: student pages only, keyword search misses synonyms, math stays as LaTeX, a small eval set, a per-instance circuit breaker
- What I would do next: licensed teacher content, hybrid search, semantic cache, conversation memory, deployment with CDK

Sunday: walk through every file and be able to explain it. Rehearse the failure demo.
Monday: rehearse a 5 minute walkthrough (problem and user, the flow, a live failure demo, AWS and scaling, how AI tools were used) and prepare for Amro's system design interview.

## Cut from this build

These are described in ARCHITECTURE.md and DECISIONS.md instead of built:
- Slice 6, front end: the demo uses FastAPI's /docs page. Build a tiny one on Monday only if everything else is done.
- Slice 7, all of Grade 6: adding units is a config change (D5).
- Slice 8, CDK and deployment: AWS is designed, not built (D23).

If Saturday runs long, keep slice 4 and cut slice 5: the brief accepts a mock model.
