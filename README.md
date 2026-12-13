# Lesson Prep Assistant: data pipeline and first prototype

The Python side of a question-answering service for math teachers, built on Open Up Resources 6-8 Math (Grade 6, Unit 2, public student pages). The service itself is in TypeScript and Next.js: [github.com/aillon/lesson-prep-assistant-next](https://github.com/aillon/lesson-prep-assistant-next).

**What is here:** slices 1 and 2 of the build, in Python with `uv` and pytest (the FastAPI layer was planned for slice 3):

- The data pipeline (`backend/ingestion/`): it fetches the lesson pages politely, validates and cleans them, tags each section, and writes the 129 chunks the service uses. Its output, `data/chunks/chunks.json`, is the contract between pipeline and service.
- The first, Python version of the service: BM25 search with stemming, the query parser and the relevance gate (`backend/app/`), tuned against the evaluation questions in `backend/tests/eval_questions.yaml`.

**Why the service moved:** the pipeline stays in Python. I started the service here too, then moved it to TypeScript and Next.js, which was faster for me to build in and puts the user interface and backend in one deployable application. The design, data and decisions carried over. See D19 and D45 in the service's DECISIONS.md.

**Design:** [ARCHITECTURE.md](ARCHITECTURE.md) and [DECISIONS.md](DECISIONS.md) (D1 to D44) record the design and the measurements behind the relevance gate.

**Run the tests:** from `backend/`, run `uv run pytest`.

## Attribution

Open Up Resources 6-8 Math, 1st and 2nd Editions, © Open Up Resources, licensed under CC BY 4.0, based on IM 6-8 Math authored by Illustrative Mathematics. Download at openupresources.org.
