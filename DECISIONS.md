# Decision log

Each entry: the decision, why, and what was traded away. Add entries as the build goes.

## Product

**D1. Teacher-facing assistant on IM K-12 Math.**
Why: real user, real pain point (lesson prep time), and Imagine Learning is a premier IM Certified Partner (Imagine IM). Open dataset (CC BY 4.0) meets the brief.
Traded: a website/product assistant was considered. Rejected because marketing content is not open-source, it belongs to marketing rather than R&D, and it is a buy-not-build problem. Kept as a "next step": the ContentSource port makes it a new adapter.

**D2. Single-question, no conversation memory.**
Why: simpler, cacheable, easier to test. Traded: follow-up questions. Next step.

**D3. Answer keys are returned when present.**
Why: the user is a teacher. Would change for a student-facing version.

**D4. Licensing: first edition only (CC BY 4.0).**
Why: allows commercial use with attribution. v.360 is CC BY-NC.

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

## How AI tools were used

Keep notes here during the build: what Claude Code generated, what was changed or rejected, and why.

-
