# Architecture: Lesson Prep Assistant (Grade 6 math)

## 1. Users and requirements

**Primary user:** a Grade 6 math teacher preparing to teach a unit, typically evenings or Sunday night.
**Out of scope:** students, coaches, administrators, login, multi-turn conversation, content editing.
**Loaded now:** Grade 6, Unit 2 (Introducing Ratios): 17 lessons, 129 chunks. Designed for all of K-12 (D5).

### Example questions (also the evaluation set)

Content is the public student pages only, because the teacher guide requires a login (D24). Questions that need teacher-only content are expected to return `not_found`. The full evaluation set (15 questions, including off-topic questions and teacher-style wording) is in `backend/tests/eval_questions.yaml`.

1. What are the learning targets for Lesson 5?
2. What misconceptions should I watch for in Lesson 3? (Expected `not_found`: teacher-only content.)
3. What practice problems does Lesson 4 have?
4. Which lessons cover equivalent ratios?
5. What do students do in the first activity of Lesson 2?
6. What is the summary of Lesson 7?
7. What are the answers to the practice problems in Lesson 4? (Expected `not_found`: answer keys are teacher-only.)
8. How do I teach photosynthesis? (Must return `not_found`.)

### Functional requirements

| ID | Requirement |
|---|---|
| F1 | A teacher asks a question in plain English and gets an answer |
| F2 | Every answer shows its sources: grade, unit, lesson, section, link |
| F3 | If the content does not support an answer, say so and show the closest passages, when any match. If nothing matches, return `not_found` with empty sources and a message naming the grade and unit that are loaded |
| F4 | Optional filter by grade, unit or lesson |

### Non-functional requirements

| Area | Requirement |
|---|---|
| Grounding | Answers use only retrieved curriculum text |
| Failure | Model slow or down: still return relevant passages with a clear note |
| Validation | Reject empty or over-500-character questions with a helpful message |
| Speed | Most answers under 5 seconds; model timeout 10 seconds |
| Cost | Repeated questions served from cache |
| Privacy | No personal data logged; no student data in the system |
| Licensing | Open Up Resources 6-8 Math, 1st and 2nd Editions only (CC BY 4.0), with attribution. Excludes the 3rd Edition (CC BY-NC), assessments and Spanish-text images (D25 to D27) |

### Scale assumptions

- 50,000 teachers across many districts
- Spiky usage: Sunday evenings and back-to-school; near zero at night and in summer
- Peak about 500 questions per minute (about 8 per second)

These are stated assumptions, not measured data.

## 2. Request flow

### Flow A: content loading (offline)

1. Fetch the lesson pages listed in `content/units.yaml`; save raw pages (S3 in AWS).
2. Clean each page into text, keeping curriculum sections (learning targets, activities, lesson summary, glossary, practice problems). Student pages only: the teacher guide requires a login (D24). Assessments are skipped (D27).
3. Chunk by section. Tag each chunk with a stable id (for example `g6-u2-l3-activity-3.2`), grade, unit, lesson, section, URL.
4. Build the BM25 index over a normalized, stemmed copy of each chunk's text plus its lesson title and section name (the original text is kept for display). Save it with a version number, validate it, then move the "current" pointer to it.

### Flow B: answering a question

1. Validate input (empty, over 500 characters) -> 400 with a helpful message
2. Check cache (key: normalized question + filters + index version) -> hit returns stored answer
3. Parse and search: pull "Lesson N" or "Activity N.M" out of the question as a filter, map "warm-up" and "first activity" to Activity N.1 (D39), then take the top 5 passages
4. Relevance gate (D35, D40, D42), no model call when it fails:
   - Names a lesson that exists: pass, and let the model decide
   - Names a lesson that does not exist: `not_found`
   - Names no lesson: the best passage must match at least 1 query term, score at least 0.5, and match at least half of the stemmed query terms
   - `not_found` shows the closest passages when any match; otherwise empty sources and a message naming the loaded grade and unit (D37)
   - The gate leans toward passing (D41); the model's INSUFFICIENT marker is the second layer
5. Call the model: 10 second timeout, one retry on fast failures, circuit breaker -> failure returns `degraded` with passages
6. Verify citations, cache the result, return answer with sources

### Response shape

```json
{
  "status": "answered | not_found | degraded",
  "answer": "...",
  "sources": [
    {"id": "g6-u2-l3-activity-3.2", "grade": 6, "unit": 2, "lesson": 3,
     "section": "Activity 3.2: Powdered Drink Mix",
     "snippet": "...", "url": "https://...", "score": 4.12}
  ],
  "attribution": "Open Up Resources 6-8 Math, 1st and 2nd Editions, ... Download at openupresources.org.",
  "latency_ms": 1840
}
```

`score` is a raw BM25 score, not a 0 to 1 value: it depends on question length and word rarity (D35).

HTTP codes: 200 for `answered`, `not_found` and `degraded`; 400 for invalid input; 503 if search itself is unavailable.

## 3. Components (ports and adapters)

| Component | Responsibility |
|---|---|
| API layer | Routes, request/response models, validation |
| QA service | Runs flow B |
| Query parser | Pulls lesson and activity filters out of the question |
| Relevance gate | Decides whether search results justify a model call |
| Retriever (port) | Question + filters -> scored passages |
| LLMClient (port) | Prompt -> text, or typed error |
| Cache (port) | Get/put answers by key |
| IndexStore (port) | Load/save the search index |
| ContentSource (port) | Fetch and parse content from one origin |
| Ingestion pipeline | Command-line tool implementing flow A |
| Config | All settings from environment variables |

| Port | Built now | AWS / at scale |
|---|---|---|
| Retriever | BM25Retriever (in memory) | OpenSearchRetriever or pgvector (hybrid search) |
| LLMClient | MockLLM, ClaudeLLM | BedrockLLM |
| Cache | InMemoryCache | DynamoDBCache (TTL) |
| IndexStore | LocalFileStore | S3Store |
| ContentSource | OpenUpSource (public student pages) | Licensed teacher-content source, WebsiteSource, CMS source |

`container.py` is the only place that chooses adapters, based on config.

## 4. Failure modes

### Question time

| # | Failure | Detection | Behavior | Teacher sees |
|---|---|---|---|---|
| 1 | Empty question | Validation | 400 | "Please type a question." |
| 2 | Over 500 characters | Validation | 400 | "Questions are limited to 500 characters..." |
| 3 | Off-topic question | Relevance gate | `not_found`, no model call | "I couldn't find that..." + closest passages, or a message naming the loaded grade and unit when nothing matches |
| 4 | Passages don't answer it (including questions the gate passes on purpose, such as answer keys) | Model returns the INSUFFICIENT marker | `not_found` | Same as above |
| 5 | Model timeout | 10s timeout | No retry, `degraded` | Passages + "summary isn't available right now" |
| 6 | Model 5xx / 429 / connection error | Exception type | One jittered retry, then `degraded` | Same as above |
| 7 | Repeated model failures | Circuit breaker (5 in 60s) | Skip model for 30s | Same, instantly |
| 8 | Invalid citation | Citation check | Drop it; none left -> `degraded` | Only verified citations |
| 9 | Cache unavailable | Exception | Fail open | Nothing; slightly slower |
| 10 | Index missing or corrupt | Startup load check | Health check fails; 503 | "Temporarily unavailable" |
| 11 | Missing key / bad config | Startup check | Refuse to start | Caught before deployment |

### Content loading

| Failure | Behavior |
|---|---|
| Page download fails | Retry once on timeouts, connection errors, 5xx and 429; skip other 4xx (such as 404) at once; report all skips (D29, D33) |
| Page parses with no sections | Flag; fail the run if more than 20% of pages are skipped or flagged |
| New index looks wrong | Do not publish; old index stays live |

### Observability

- Structured JSON logs: request_id, status, per-step timings, top score, cache_hit, model
- Metrics and alarms on `degraded` rate (model provider trouble) and `not_found` rate (content gaps)
- `not_found` questions feed a content-gap report for the curriculum team

### MockLLM failure modes

`normal`, `slow`, `down`, `garbage`, set by `MOCK_LLM_MODE`. Used by tests and for live demonstration of failure handling.

## 5. AWS design

This is the design only. Nothing is deployed and no CDK code is written (D23); the brief asks for theoretical AWS integration.

**Request path:** Browser -> CloudFront (CDN, WAF) -> API Gateway HTTP API (throttling, 30s max) -> Lambda (FastAPI via Mangum) -> DynamoDB cache, S3 search index, Bedrock (Claude).
**Static site:** React build in S3 behind CloudFront (the front end itself is out of scope for this build; the demo uses FastAPI's `/docs` page).
**Content loading:** EventBridge Scheduler -> loader Lambda (Step Functions if it grows) -> S3 raw pages and versioned index -> pointer update.
**Secrets and auth:** Bedrock via IAM (no key). Secrets Manager for any third-party key. Cognito for teacher login (future).
**Observability:** CloudWatch logs, metrics, alarms; X-Ray tracing.
**IaC:** AWS CDK in Python; dev and prod from the same stack.

### Key decisions

- DynamoDB with TTL as the cache instead of ElastiCache: no VPC, so no NAT gateway, and zero cost when idle.
- Bedrock in AWS, Claude API locally: same port, two adapters.
- Timeouts budgeted from the outside in: API Gateway 30s > model 10s + one fast retry.
- The question Lambda can read the index but never write it.

### Scaling

- Peak 8 requests/second x about 3 seconds each = about 25 concurrent Lambdas. Compute is not the constraint.
- The constraint is the model: provider rate limits and token cost. Levers: cache, relevance gate, short prompts (5 passages), Bedrock quota planning before back-to-school.
- Next step for cache hit rate: a semantic cache matching similar questions.
- All of K-12 is about 1,500 lessons and roughly 15,000 chunks: still small enough for in-memory BM25. Move to OpenSearch or pgvector for search quality (hybrid keyword and embedding search) and live index updates, not for size. OpenSearch Serverless has an idle cost floor, so add it only when quality justifies it.
- Cold starts: Python plus index load is about 1 to 2 seconds. Scheduled provisioned concurrency for the Sunday-evening peak.
