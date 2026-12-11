# Decision log

Each entry: the decision, why, and what was traded away. Add entries as the build goes.

## Product

**D1. Teacher-facing lesson prep assistant on IM-authored curriculum.**
Why: real user, real pain point (lesson prep time), and Imagine Learning is a premier IM Certified Partner (Imagine IM). Open dataset (CC BY 4.0) meets the brief.
Traded: a website/product assistant was considered. Rejected because marketing content is not open-source, it belongs to marketing rather than R&D, and it is a buy-not-build problem. Kept as a "next step": the ContentSource port makes it a new adapter.
Update: the content is loaded from Open Up Resources, which publishes the CC BY edition of IM 6-8 Math (D25). The product is called "Lesson Prep Assistant" because the license does not allow the IM or Open Up names to be used as a product name.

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

**D23. AWS is designed, not built: no deployment and no CDK code.**
Why: the brief asks only for theoretical AWS integration, and the setup time is better spent on the question flow, failure handling and preparing to explain it. ARCHITECTURE.md section 5 covers the design. Changed on Friday from "CDK is written regardless" when the build was cut to slice 5. Traded: no infrastructure-as-code to show; describe how the CDK stack would look instead.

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

**D30. Redirects are never followed when fetching.**
Why: pages behind the login redirect to a sign-in page. Following it would save the sign-in page as if it were a lesson. Any non-200 response is a failed page; a redirect is not retried.

**D31. Math stays as LaTeX text, images become `[Image: alt text]`.**
Why: the site draws math as SVG with the LaTeX source in its title, which is searchable and readable by the model. Traded: BM25 sees tokens like `frac`, and blank boxes show as `\boxed{\phantom{3}}`. Revisit when tuning search.

**D32. Longest chunk is 2,823 characters, so no splitting yet.**
Why: measured on all 17 Unit 2 lessons (129 chunks). D6 still applies. Revisit if retrieval quality suffers.

**D33. Page-fetch retry rule, in line with D12.**
Why: same split as D12 (retry only fast, transient failures; once), so we never repeat a request that cannot succeed. Differences from D12: we do retry timeouts here, because the loader has no user waiting and a page timeout is usually a blip; and the retry is spaced by the 1-request-per-second limiter rather than jittered backoff, since there is a single client. Replaces the earlier "retry any failure" wording in D29.

**D34. Nested lists keep their structure: sub-items are lettered (a., b.) and indented 3 spaces.**
Why: flattening made "Mixture B uses..." look like step 1 of the lesson instead of part (a) of step 2, so an answer could cite the wrong step. Traded: a few extra characters per chunk.

**D35. Relevance gate: at least 1 matched query term and a best score of at least 0.5 (`RELEVANCE_MIN_TERMS`, `RELEVANCE_SCORE_FLOOR`).**
Why: measured on the 11 eval questions (`scripts/score_eval_questions.py`). Answerable questions score 1.57 to 7.37 (median 3.19) and match 1 to 2 terms. Questions with no vocabulary in the unit (misconceptions, photosynthesis, Lesson 25) match nothing, so they score 0. Nothing falls between 0 and 1.57, so the 0.5 floor is a safety net, not a tuned value. A raw cutoff alone does not work: scores depend on query length and on the lesson filter. Traded: a single shared word passes the gate. The off-unit question "How do I teach dividing fractions?" (5.18, matched "fractions") and the unrelated "field trip permission form" (5.95, matched "trip") both pass, with scores higher than most answerable questions. Both are marked as expected failures in `test_retrieval_eval.py`. The half-of-terms rule that followed is D40.

**D36. The answer-key case is left to the model layer.**
Why: "What are the answers to the practice problems in Lesson 4?" returns the same best passage and score (1.57, 2 matched terms) as the answerable "What practice problems does Lesson 4 have?". The passages are on topic and contain no answers. No retrieval score can tell the two apart, so the model's INSUFFICIENT marker (failure mode 4) must catch it. This question is allowed to pass the gate in the eval test. Traded: one model call is spent on a question we know cannot be answered.

**D37. A question that matches no chunk returns `not_found` with empty sources and a scope message.**
Why: the retriever returns only chunks that match at least one query term, so "closest passages" would be unrelated text, which looks like an answer. The message names the loaded grade and unit ("I only have Grade 6, Unit 2") so the teacher knows why. Traded: no passages to browse for these questions. F3 in ARCHITECTURE.md says "when any match".

**D38. rank-bm25 gives a term zero weight when half or more of the chunks contain it.**
Why: found when tests with 4 chunks returned nothing: `BM25Okapi` computes IDF as log(N - n + 0.5) - log(n + 0.5), which is 0 or negative at n >= N/2, then replaces negatives with a small fraction of the average. A very common word therefore scores about 0, which is the right behavior for a real corpus (it is a stopword in effect). Traded: tiny test corpora behave oddly, so retriever tests add unrelated filler chunks. The score floor in D35 is applied to scores computed this way.

**D39. "warm-up" and "first activity" map to Activity N.1.**
Why: in IM the first activity of a lesson is always the warm-up, and all 17 Unit 2 lessons have an Activity N.1 section. The parser rewrites the phrase to "activity N.1" in the search text when the question names one lesson. Effect on the eval question "first activity of Lesson 2": the right section went from rank 2 (1.41) to rank 1 (7.37). Without a lesson in the question the phrase is left alone. Traded: if a future unit numbers its warm-up differently, this rule is wrong; check when adding units.

**D40. Gate also requires that the best passage contains at least half of the question's terms (`RELEVANCE_MIN_TERM_SHARE=0.5`), and text is stemmed.**
Why: D35 let one shared word through. The share is matched terms divided by the question's distinct normalized, stemmed terms, so conversational words dilute it. Stemming (snowballstemmer, English) is applied to the index and the question, so "cookie" matches "cookies" and "ratio" matches "ratios" (eval question "the cookie activity in Lesson 3" now scores 7.88). The index was rebuilt as version 2. Results on 15 eval questions (the gate passes a question when the best passage clears 1 term, score 0.5 and 50 percent of terms):

| Error type | Question | Best score | Terms matched |
|---|---|---|---|
| Off-topic passes | How do I teach dividing fractions? | 5.52 | 2/3 (divide, fraction) |
| Answerable rejected | Can you remind me what my students are supposed to be able to do after Lesson 5? | 0.08 | 1/8 |
| Answerable rejected | What vocabulary words come up in Lesson 9? | 3.63 | 1/4 |

Fixed by this rule: "field trip permission form" (5.95, 1/5) is now blocked. Not an error by design: the answer-key question passes (D36). In all three errors retrieval itself was fine: the expected lesson is still in the top 5 or, for the off-topic one, there is none. Only the gate is wrong. Stemming also made one case worse: "dividing" now matches "divide", which the unit uses, so the off-topic question passes where it did not before. Error rate: 1 of 6 off-topic or unanswerable questions passes (excluding the answer-key one by design), and 2 of 9 answerable questions are rejected. The two false rejections were in tension with D41. D42 resolves them without changing this rule for questions that name no lesson.

**D41. The gate leans toward letting questions through. The eval set is small, so the threshold is provisional.**
Why: a wrongly rejected question is a visible failure: the teacher sees "not found" for something the curriculum covers and the model is never asked. A weak question that gets through is still caught by the model's INSUFFICIENT marker (failure mode 4), which costs one model call. The two errors are not equal, so when in doubt the gate should pass. The eval set has 15 questions (9 answerable, 6 not answerable), so every number in D35 and D40 is provisional; one more question can move a rate by 7 points. Retune in slice 5 with real model results and with questions teachers actually type. Traded: more model calls on weak questions.

**D42. Lesson-scope rule: a question that names a lesson skips the term and score checks.**
Why: if the question names a lesson that is loaded, the gate passes and the model's INSUFFICIENT marker decides whether the passages answer it. If it names a lesson that does not exist (Lesson 25), the answer is `not_found`. If it names no lesson, the D35 and D40 rules apply (at least 1 matched term, score 0.5, half of the terms). The rule rests on the structure of the question, a lesson number we can check against the loaded content, and not on its wording. The D40 rule was fragile to wording: "Can you remind me what my students are supposed to be able to do after Lesson 5?" scored 0.08 with 1 of 8 terms matched, and "vocabulary words in Lesson 9" matched 1 of 4. Fixing those with stopwords or a lower share would have been tuning to two questions. Result on the 15 eval questions: 0 of 9 answerable questions rejected. Not-found questions that pass the gate: 2, both left to the model layer on purpose (the answer-key question, D36, and "How do I teach dividing fractions?", which shares "divide" and "fraction" with the unit). The test treats them as expected model-layer `not_found`, not as gate failures. Two limits: a question with no matching passage is still `not_found` (D37) even if it names a loaded lesson, because there is nothing to send the model ("misconceptions in Lesson 3"); and a lesson number is only unique within a unit, so the existence check uses the filters, which will matter once more units load. Traded: more questions reach the model, so more model calls on weak questions (D41).

**D43. We stopped tuning the gate.**
Why: the eval set has 15 questions. Each round of changes (floor, term count, term share, stemming, stopwords) fitted the rule to those questions and moved other questions the other way: stemming alone fixed "cookie" and made "dividing fractions" pass. Past this point, more tuning overfits. The gate is now small and structural (D42), and the model's INSUFFICIENT layer carries the remaining judgment. The thresholds (1 term, 0.5 floor, 0.5 share) stay provisional (D41). Revisit with real teacher questions and real model results in slice 5, and add them to the eval set first.

**D44. Known limitation: keyword search does not match synonyms.**
Why recorded: "What vocabulary words come up in Lesson 9?" has no word in common with the section "Glossary terms", so BM25 ranks it on the incidental word "word", and the glossary is not the top result. Stemming does not help, because "vocabulary" and "glossary" are different words. The question only works today because the lesson filter narrows the search and the expected lesson is still in the top 5. Fix: hybrid search with embeddings (D7 next step), where "vocabulary" and "glossary" are close in meaning. A cheaper partial fix would be a small synonym list, which we did not add (D43).

## How AI tools were used

Keep notes here during the build: what Claude Code generated, what was changed or rejected, and why.

Workflow: Claude Code built the code in small slices, each planned in Plan Mode and approved before any edits. A separate Claude chat acted as design reviewer. I made the final calls.

Corrections I made in review (Michael):
- Slice 1 plan: the adapter was named after IM although it fetches from Open Up Resources; renamed to OpenUpSource. The plan also left out the documentation updates and wrongly said learning targets were unavailable (they are on the student pages).
- Slice 1 build: the loader retried 404s, which contradicts the retry policy (D12); changed to retry only transient failures (D33).
- Slice 1 verification: I compared Lesson 3's chunks with the live page. Section count and text matched, with no website clutter. Nested lists were flattened, which made numbering misleading; fixed (D34). The source's own image description contains an error, a reminder that ingested data is not always correct.
- Slice 2: added stemming, and required testing both error types (off-topic questions passing and good questions rejected) before accepting a gate rule.
- Scope: cut the build at slice 5 and asked for leaner tests, so the code stays small enough to explain.

Notes from Claude Code's side:

- Slice 2 (third round): the user replaced the tuning Claude had proposed with the lesson-scope rule (D42), based on the question's structure. Claude's earlier options (a lower share, stopwords) would have fitted the rule to two questions. Claude added the note that a lesson with no matching passage stays `not_found`.
- Slice 2 (second round): Claude found two false rejections and one new off-topic pass after adding stemming and the term-share rule, listed them in D40 and left them as strict expected failures instead of tuning the gate to fit the eval set.
- Slice 2: Claude recommended the relevance gate (D35) before running the new negative questions. After adding them, two passed the gate with high scores, which showed the recommendation was weaker than it looked. Claude reported that and marked the tests as expected failures instead of changing the threshold without asking.
- Slice 1: before building, Claude checked robots.txt, the lesson URL structure and the license. It found that the IM site redirects to the CC BY-NC v.360 edition and that the teacher pages are behind a login. That changed the plan (D24 to D27) before any code was written.
