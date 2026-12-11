# Decision log

Each entry: the decision, why, and what was traded away. Add entries as the build goes.

## Product

**D1. Teacher-facing assistant on IM K-12 Math.**
Why: real user, real pain point (lesson prep time), and Imagine Learning is a premier IM Certified Partner (Imagine IM). Open dataset (CC BY 4.0) meets the brief.
Traded: a website/product assistant was considered. Rejected because marketing content is not open-source, it belongs to marketing rather than R&D, and it is a buy-not-build problem. Kept as a "next step": the ContentSource port makes it a new adapter.

**D2. Single-question, no conversation memory.**
Why: simpler, cacheable, easier to test. Traded: follow-up questions. Next step.

**D3. Answer keys are returned when present.**
Why: the user is a teacher. Would change for a student-facing version. Note: student pages contain no answer keys (D24), so today this only applies to a future teacher-content source.

**D4. Licensing: CC BY 4.0 editions only.**
Why: allows commercial use with attribution. The basis is Open Up Resources 6-8 Math, 1st and 2nd Editions (CC BY 4.0, per openupresources.org/math-curriculum/licensing/). IM v.360 and Open Up's 3rd Edition are CC BY-NC. See D25 to D27.

## Data and search

**D5. Design for all of K-12, load in stages (Grade 6 Unit 2, then Grade 6).**
Why: proves the pipeline end to end quickly; more content is a config change. Traded: breadth in the demo.

**D6. Chunk by curriculum section, not fixed size.**
Why: each chunk is a complete thought and citations make sense to teachers. Traded: uneven chunk sizes; long sections may need splitting.

**D7. BM25 keyword search in memory.**
Why: simple, explainable, no infrastructure, small enough even for all of K-12. Traded: no meaning-based matching ("ratio" vs "rate"). Next step: hybrid search with embeddings.

## Answering

**D8. Relevance gate before the model.**
Why: cheaper, faster, and removes the main cause of invented answers. Traded: the threshold must be tuned; too strict rejects good questions.

**D9. `degraded` returns HTTP 200.**
Why: the teacher still gets useful content; it is a partial success. Traded: clients must read `status`, not just the HTTP code. Debatable.

**D10. Verify citations after the model answers.**
Why: cheap guard against fabricated references.

**D11. Prompt template in a versioned file.**
Why: prompt changes are reviewable in git like code.

## Reliability

**D12. No retry on timeout; one jittered retry on fast failures.**
Why: retrying a 10 second timeout doubles the wait for a likely second failure.

**D13. Circuit breaker per Lambda instance.**
Why: simple, no dependencies. Traded: each instance discovers an outage separately. At scale, share state in Redis or DynamoDB.

**D14. Cache fails open.**
Why: the cache is an optimization, never a dependency.

**D15. Versioned index with atomic pointer swap.**
Why: a bad content load never replaces a good index; rollback is instant.

**D16. MockLLM with failure modes (normal, slow, down, garbage).**
Why: tests every failure path without the network, and allows a live demo of failure handling.

## Architecture and AWS

**D17. Ports and adapters.**
Why: the same core runs locally and on AWS by swapping adapters; tests use mocks. Traded: a few extra small files.

**D18. Ingestion is a command-line tool, not an API endpoint.**
Why: loading content is an operational job, not a user action.

**D19. Python + FastAPI.**
Why: matches Imagine Learning's stack and the role. Owner's background is Java/Spring; FastAPI maps closely (routes, Pydantic models, dependency injection).

**D20. Lambda + API Gateway (serverless).**
Why: usage is spiky and drops to near zero; Lambda scales up automatically and costs nothing idle.

**D21. DynamoDB TTL cache instead of ElastiCache.**
Why: ElastiCache needs a VPC, which forces a NAT gateway for outbound model calls (hourly cost). DynamoDB needs no VPC and costs nothing idle. Revisit at much higher volume.

**D22. Bedrock in AWS, Claude API locally.**
Why: Bedrock uses IAM, so no key to store or rotate. Same LLMClient port.

**D23. Deployment is a stretch goal; CDK is written regardless.**
Why: the brief does not require deployment and setup time is better spent on design. CDK covers infrastructure as code.

## Content source (slice 1)

**D24. Student pages only.**
Why: the teacher guide (misconceptions, materials, facilitation notes, answer keys) requires a login, and we do not script logins or get around the gate. Student pages are public and allowed by robots.txt. Traded: teacher-only questions return `not_found`, which the eval set expects. Next step: licensed teacher content as a new `ContentSource` adapter.

**D25. Source host: Open Up Resources, not the IM site.**
Why: the IM site (curriculum.illustrativemathematics.org) redirects to Kendall Hunt, which serves v.360 under CC BY-NC. Open Up Resources 6-8 Math 2nd Edition (`/curricula/our6-8math/`) is covered by their CC BY 4.0 notice for the 1st and 2nd Editions. Traded: 6-8 only. K-5 would need another source and a separate license check.

**D26. Open Up's 3rd Edition is excluded.**
Why: CC BY-NC, and behind a login.

**D27. Assessments are excluded, with an explicit filter and a test.**
Why: Pre-Unit, Mid-Unit and End-of-Unit Assessments are not CC licensed (all rights reserved). Spanish-text images are not CC BY either, so we only load `/en/` pages. The OUR and IM names and logos are not licensed, so they are not used as product names.

**D28. Stable chunk ids, like `g6-u2-l3-activity-3.2`.**
Why: citations, caching and evaluation need an id that does not change between runs. Built from grade, unit, lesson and a section slug, and unique within a run.

**D29. Loader failure policy.**
Why: retry a failed page once only for timeouts, connection errors, 5xx and 429, as with the model (D12); other 4xx such as 404 are skipped and reported immediately, because a second request cannot help. Then skip and report; flag pages that parse to no sections; fail the run (non-zero exit) if more than 20% of pages are skipped or flagged. The 20% figure is a starting guess, not measured. The loader sends a User-Agent that names the project and no personal details, and makes at most 1 request per second.

**D33. Page-fetch retry rule, in line with D12.**
Why: same split as D12 (retry only fast, transient failures; once), so we never repeat a request that cannot succeed. Differences from D12: we do retry timeouts here, because the loader has no user waiting and a page timeout is usually a blip; and the retry is spaced by the 1-request-per-second limiter rather than jittered backoff, since there is a single client. Replaces the earlier "retry any failure" wording in D29.

**D30. Redirects are never followed when fetching.**
Why: pages behind the login redirect to a sign-in page. Following it would save the sign-in page as if it were a lesson. Any non-200 response is a failed page; a redirect is not retried.

**D31. Math stays as LaTeX text, images become `[Image: alt text]`.**
Why: the site draws math as SVG with the LaTeX source in its title, which is searchable and readable by the model. Traded: BM25 sees tokens like `frac`, and blank boxes show as `\boxed{\phantom{3}}`. Revisit when tuning search.

**D34. Nested lists keep their structure: sub-items are lettered (a., b.) and indented 3 spaces.**
Why: flattening made "Mixture B uses..." look like step 1 of the lesson instead of part (a) of step 2, so an answer could cite the wrong step. Traded: a few extra characters per chunk.

**D32. Longest chunk is 2,823 characters, so no splitting yet.**
Why: measured on all 17 Unit 2 lessons (129 chunks). D6 still applies. Revisit if retrieval quality suffers.

## How AI tools were used

Keep notes here during the build: what Claude Code generated, what was changed or rejected, and why.

- Slice 1: before building, Claude checked robots.txt, the lesson URL structure and the license. It found that the IM site redirects to the CC BY-NC v.360 edition and that the teacher pages are behind a login. That changed the plan (D24 to D27) before any code was written.
