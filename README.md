# Lesson Prep Assistant: Python prototype

The first version of a question-answering service for math teachers, built on Open Up Resources 6-8 Math (Grade 6, Unit 2, public student pages). It is superseded by the TypeScript and Next.js rebuild: [github.com/aillon/lesson-prep-assistant-next](https://github.com/aillon/lesson-prep-assistant-next).

**What is here:** slices 1 and 2 of the build, in Python with `uv` and pytest (the FastAPI layer was planned for slice 3):

- The content loader (`backend/ingestion/`), which fetched the lesson pages and produced the 129 chunks the rebuild still uses.
- BM25 search with stemming, the query parser and the relevance gate (`backend/app/`), tuned against the evaluation questions in `backend/tests/eval_questions.yaml`.

**Why it stopped here:** I started in Python to learn it, but I was producing code I could not yet defend line by line, so I rebuilt it in a stack I know. The design, data and decisions carried over. See D19 in the rebuild's DECISIONS.md.

**Design:** [ARCHITECTURE.md](ARCHITECTURE.md) and [DECISIONS.md](DECISIONS.md) (D1 to D44) record the design and the measurements behind the relevance gate.

**Run the tests:** from `backend/`, run `uv run pytest`.

## Attribution

Open Up Resources 6-8 Math, 1st and 2nd Editions, © Open Up Resources, licensed under CC BY 4.0, based on IM 6-8 Math authored by Illustrative Mathematics. Download at openupresources.org.
