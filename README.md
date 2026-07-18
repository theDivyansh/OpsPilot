# OpsPilot

OpsPilot is a small document Q&A app for logistics and operations teams. You upload PDFs like SOPs, contracts, or rate cards and then ask questions and get answers that is based on those files.

## Setup

### Locally

```bash
git clone <repo-url>
cd opspilot
python -m venv venv
# For Windows: venv\Scripts\activate ( to create the virtual environment)
pip install -r requirements.txt
cp .env.example .env # to copy the .env example to .env file
uvicorn backend.main:app --reload --port 8000 # to runn backend
```

Open `http://localhost:8000`, upload a PDF and start chatting based on file uploaded.

### Docker

```bash
docker build -t opspilot .
docker run -p 8000:8000 --env-file .env opspilot
```

## Architecture

```mermaid
flowchart LR
 User Question -----> Rewrite Query (LLM.py) [can go to session memory for past conversation] ----> Search chunks(Chroma DB) ----->Stream Ans(API CALL to Groq)
```

## Chunking and retrieval choices

I used page-based recursive chunking with a little overlap. That keeps clauses and steps together with better than a simple fixed-size split, while overlap helps avoid losing meaning at chunking boundaries. Each chunk keeps its page number, so answers can point back to the source page.

Retrieval is dense only for now: the question is embedded locally with `sentence-transformers`, then the closest chunks are pulled from Chroma. This is simple, fast, and good enough for a pilot, especially when the goal is grounded answers rather than perfect search coverage.

## Known limitations

- Chat memory is in-process, so it resets when the server restarts or terminals kills.
- Scanned PDFs are not supported because there is no OCR fallback yet.
- Chunking does not stitch across page breaks.
- There is no authentication, so this is only safe for a controlled internal use case.
- Retrieval is dense-only, so exact clause/code matching can still miss sometimes.

## What I would build next with one more week

1. Add hybrid retrieval with BM25 + dense search so exact clause numbers and codes are easier to find.
2. Move chat memory into SQLite so conversations survive to restarts.
3. Add OCR support for scanned PDFs.
4. Improve chunking across page boundaries.
5. Add simple auth for safer internal sharing.
6. Add source highlighting in the UI so citations can open the exact excerpt.
