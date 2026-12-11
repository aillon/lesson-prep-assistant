# Build plan

Interviews: Rich Tuesday 10:00 AM ET, Amro Tuesday 1:00 PM ET (pending confirmation).
Total build estimate: about 15 hours across Friday to Monday.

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

## Slice 0: Setup and Python basics (Friday morning, 2 to 3 hours)

Do this yourself, not with Claude Code.

- Install Homebrew, `uv`, Node.js (LTS), git if missing.
- Create a Claude Console account, add about $5 of credit, create an API key. Do not put it in your shell profile.
- Create the repo folder, `git init`, add CLAUDE.md, ARCHITECTURE.md, DECISIONS.md, BUILD_PLAN.md. First commit.
- Python crash course (1 to 2 hours): the FastAPI tutorial "First Steps" through "Request Body", plus Pydantic basics. Focus on: indentation, type hints, `list[str]`, dataclasses vs Pydantic models, `with` statements, exceptions, `async` basics.

## Slice 1: Content loader (Friday, about 2 hours)

> Read CLAUDE.md and ARCHITECTURE.md. Implement slice 1: the ingestion pipeline for Grade 6 Unit 2 of Open Up Resources 6-8 Math (2nd Edition, CC BY 4.0, public student pages only). First, check the site's robots.txt and confirm the lesson URL structure and that the pages are the CC BY 4.0 edition; report back before fetching anything. Then: ContentSource port, OpenUpSource adapter, fetch with polite rate limiting (1 request per second) and a local cache of raw pages, parse into curriculum sections, chunk by section with metadata, write chunks to JSON. Save 2 or 3 raw pages to tests/fixtures and write parser tests against them. Do not build the search index yet.

Check: chunks JSON exists; each chunk has grade, unit, lesson, section, url, text; tests pass.

## Slice 2: Search (Friday, about 1 hour)

> Implement slice 2: Retriever port, BM25Retriever adapter, IndexStore port with LocalFileStore, versioned index with a "current" pointer, and filters by grade/unit/lesson. Create tests/eval_questions.yaml from the example questions in ARCHITECTURE.md with the expected lesson for each, and a test that checks the expected lesson appears in the top 5.

Check: eval test passes for questions 1 to 5. Note the top score for question 7 (off-topic); it informs the relevance threshold.

## Slice 3: Core flow with mock model (Saturday, 2 to 3 hours)

> Implement slice 3: domain models, LLMClient and Cache ports, MockLLM (normal mode only for now), InMemoryCache, the QA service implementing flow B steps 1 to 6 without retries or circuit breaker yet, the prompt template file, config.py, container.py, and the FastAPI routes POST /ask and GET /health. Use the response shape in ARCHITECTURE.md. Add API tests for answered, not_found, empty question and oversized question.

Check: run the API, open http://localhost:8000/docs, ask the example questions.

## Slice 4: Failure handling (Saturday, about 2 hours)

> Implement slice 4: MockLLM modes slow, down and garbage; timeout; one jittered retry on fast failures only; circuit breaker; citation verification; cache fail-open; structured JSON logging with request_id and per-step timings. One test per failure mode in ARCHITECTURE.md section 4.

Check: switch MOCK_LLM_MODE and watch each failure in /docs. This is the most important slice. Do not cut it.

## Slice 5: Real model (Saturday, about 1 hour)

> Implement slice 5: ClaudeLLM adapter using the anthropic SDK, reading the key from settings. Map SDK errors to our typed errors (timeout, unavailable). Tests must still use MockLLM only.

Check: with LLM_PROVIDER=claude, the example questions return grounded answers with citations. Tune RELEVANCE_THRESHOLD using real results.

## Slice 6: Front end (Sunday, about 2 hours)

> Implement slice 6: a React + Vite + TypeScript app in frontend/. A question box, the answer, source cards with lesson, section, snippet and link, and distinct banners for not_found and degraded. Show latency. Enable CORS on the API for localhost only.

## Slice 7: Expand to all of Grade 6 (Sunday, about 1 hour, optional)

> Add the remaining Grade 6 units to content/units.yaml, re-run ingestion, add 3 eval questions from other units, and add grade/unit filter controls to the front end.

## Slice 8: Infrastructure as code (Sunday, about 1.5 hours)

> Implement slice 8: a CDK app in Python in infra/ defining the stack in ARCHITECTURE.md section 5 (CloudFront, S3 site, API Gateway HTTP API, Lambda with Mangum, DynamoDB cache table with TTL, S3 index bucket, IAM least privilege, Bedrock permissions, CloudWatch alarms, EventBridge schedule for the loader). Add DynamoDBCache, S3Store and BedrockLLM adapters as stubs with clear TODOs. It must run `cdk synth` successfully. Do not deploy.

Deploying is a stretch goal for Monday morning only, with a $10 budget alert and MFA on the account.

## Slice 9: README and rehearsal (Monday)

- README: what it is, how to run it, the attribution line, a link to ARCHITECTURE.md and DECISIONS.md, known limitations, what you would do next.
- Rehearse a 5 minute walkthrough: problem and user, the flow, a live failure demo, AWS and scaling, how you used AI tools.
- Prepare honest answers: time spent, what you would change, the Python learning curve.

## Cut line if behind schedule

Cut in this order: slice 7, deployment, then slice 8 reduced to the diagram plus partial CDK, then a simpler front end. Never cut slice 4.
