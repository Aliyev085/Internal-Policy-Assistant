# Internal Policy Assistant (RAG Chatbot)

An AI assistant that answers employee questions about company policies (HR, remote work, IT security) **using only company documents**, and cites the source file for every answer.

Built with **Python, Gemini API, PostgreSQL + pgvector, and FastAPI**.

## Example

**Question:** "How many days can I work from home?"
**Answer:** "Employees can work remotely up to 3 days per week. [remote_work_policy.md]"

**Question:** "How many days of parental leave do I get?"
**Answer:** "I don't know based on the company policies."

## How it works

```
Documents (data/*.md)
   ↓  load_documents.py   – read the policy files
   ↓  chunking.py         – split into one chunk per rule
   ↓  ingest.py           – embed chunks (gemini-embedding-001) and store in PostgreSQL + pgvector
                                    ⋮
Question
   ↓  db_search.py        – embed the question, find the top 3 chunks by cosine distance (SQL)
   ↓  rag.py              – build a prompt with the chunks, ask Gemini Flash for an answer with sources
   ↓  api.py              – FastAPI endpoint: POST /ask
Answer + source
```

**Design choices**

- **Grounded answers:** the prompt tells the model to answer **only** from the retrieved context and to say "I don't know" otherwise, to reduce hallucinations.
- **Sources:** every chunk keeps its file name, so answers can cite where they came from.
- **Embed once:** documents are embedded once at ingest time; each question only embeds the question.
- **Retries:** temporary model errors (503) are retried; quota errors (429) are not, because retrying doesn't help.

## Evaluation

`evaluate.py` runs 15 test questions (`eval_questions.json`): 12 answerable and 3 not covered by the documents.

| Metric | Result |
|---|---|
| Answer accuracy (expected fact in the answer) | **15 / 15** |
| Retrieval hit rate (correct file in top 3) | **12 / 12** |

Measuring retrieval and answers separately shows whether a failure comes from **search** or from **generation**.

**Honest limitation:** the documents are small and simple (one rule per line). Real company documents (long PDFs, tables, overlapping rules) would need a harder test set.

## Run it locally

**Requirements:** Python 3.13, PostgreSQL with pgvector (e.g. Postgres.app on macOS), a Gemini API key.

```bash
git clone https://github.com/Aliyev085/Internal-Policy-Assistant.git
cd Internal-Policy-Assistant
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Create a `.env` file:

```
GEMINI_API_KEY=your-key-here
DATABASE_URL=postgresql://localhost:5432/policy_assistant
```

Create the database and enable pgvector:

```bash
createdb policy_assistant
psql policy_assistant -c "CREATE EXTENSION vector;"
```

Load the documents, then start the API:

```bash
python ingest.py
uvicorn api:app --reload
```

Open http://127.0.0.1:8000/docs and try `POST /ask`.

Run the evaluation:

```bash
python evaluate.py
```

## What I would improve next

- **Chunking** by size with overlap, for long real-world documents
- **Hybrid search** (keywords + embeddings) for exact terms like codes or names
- **Reranking** the retrieved chunks for better precision
- **Vector index** (HNSW) for large document sets
- **Larger, harder evaluation set**, including questions that need several documents
- **Access control**, so employees only see documents they're allowed to

## Tools

Developed with help from AI tools (Claude and GitHub Copilot). I reviewed, ran and tested all code myself, and debugged real issues along the way (package builds on an Intel Mac, API rate limits, model overload errors).

---

Author: **Mahammad Aliyev** · [LinkedIn](https://www.linkedin.com/in/mahammadaliyev/)