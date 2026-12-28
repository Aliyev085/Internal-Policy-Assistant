# Internal Policy Assistant (RAG Chatbot)

![tests](https://github.com/Aliyev085/Internal-Policy-Assistant/actions/workflows/tests.yml/badge.svg)

An AI assistant that answers employee questions about company policies (vacation, remote work, IT security) **using only company documents**, and cites the source file for every answer.

Built with **Python, Gemini API, PostgreSQL + pgvector, FastAPI, LangGraph, MCP and Langfuse**, evaluated with **DeepEval**, and tested with **pytest** and **GitHub Actions**. Includes a classic **RAG pipeline**, a **function-calling agent**, a **multi-agent LangGraph version** with a fact-checker, and an **MCP server** that exposes the policy search to other AI apps.


## Example

**Question:** "How many days can I work from home?"
**Answer:** "Employees can work remotely up to 3 days per week. [remote_work_policy.md]"

**Question:** "How many days of parental leave do I get?"
**Answer:** "I don't know based on the company policies."

## How it works

```mermaid
flowchart TD
    subgraph INGEST["1. Ingest (run once)"]
        A["data/*.md<br/>policy documents"] --> B["load_documents.py<br/>read the files"]
        B --> C["chunking.py<br/>one chunk per rule"]
        C --> D["gemini-embedding-001<br/>text → 3072 numbers"]
        D --> E[("PostgreSQL + pgvector")]
    end

    subgraph ASK["2. Ask (every question)"]
        Q["User question"] --> API["FastAPI<br/>POST /ask"]
        API --> R["rag.py"]
        R --> QE["gemini-embedding-001<br/>embed the question"]
        QE --> S["db_search.py<br/>top 3 by cosine distance"]
        S --> P["Prompt:<br/>rules + 3 chunks + question"]
        P --> G["gemini-3.5-flash<br/>writes the answer"]
        G --> OUT["Answer + source"]
    end

    E -. "SQL search" .-> S
```

**Two Gemini models, two jobs:**

- **gemini-embedding-001** turns text into vectors (3072 numbers) for semantic search
- **gemini-3.5-flash** reads the retrieved rules and writes the final answer

**Design choices**

- **Grounded answers:** the prompt tells the model to answer **only** from the retrieved context and to say "I don't know" otherwise, to reduce hallucinations.
- **Sources:** every chunk keeps its file name, so answers can cite where they came from.
- **Embed once:** documents are embedded once at ingest time; each question only embeds the question.
- **Retries:** temporary model errors (503) are retried; quota errors (429) are not, because retrying doesn't help.

## Agent version

`app/agent.py` uses **function calling**: instead of always searching, Gemini **decides** which tools to use.

| Tool | What it does |
|---|---|
| `search_policies` | searches pgvector for the most relevant rules |
| `get_today_date` | returns today's date (the model has no clock) |

For example, *"How many days do I have left to use my carried-over vacation days?"* makes the agent search the policy **and** get today's date, then calculate the days left. The tool description also asks the model to **rewrite messy questions** into clear search queries (query rewriting).

**What I observed in testing, and how I fixed it:** the agent picked sensible tools and rewrote messy queries well, but when greeted it once listed topics that weren't in the documents (like parental leave). I added numbered **guardrail rules** to the system prompt: always search for policy questions, never mention topics outside the tool results, and politely refuse off-topic requests. After the fix, greetings only mention the real topics, parental leave gets "I don't know", and a request for a poem is refused.

## Multi-agent version (LangGraph)

`app/langgraph_agent.py` builds the agent loop explicitly with **LangGraph**, and adds a second agent that fact-checks the answer.

```mermaid
flowchart TD
    S([START]) --> L["llm_node<br/>writer agent (Gemini)"]
    L -- "tool requested" --> T["tool_node<br/>search_policies / get_today_date"]
    T --> L
    L -- "final draft" --> C["checker_node<br/>fact-checker agent (Gemini)"]
    C --> E([END])
```

- **State:** the conversation (question, tool requests, tool results, answers) is kept in a `MessagesState` and passed between nodes.
- **Writer agent:** decides which tools to call and writes a draft answer.
- **Checker agent:** gets only the tool results and the draft, and removes any sentence that the tool results don't support.

**What it caught:** the writer once added *"check the HR portal to see your balance"*, which isn't in the documents. The checker removed that sentence but kept the correct facts and the date calculation (93 days until March 31).

**Trade-off:** the checker is an extra LLM call, so it adds cost and latency. The checker is also an LLM and can make mistakes, so evaluation is still needed.

## MCP server

`mcp_server.py` exposes `search_policies` as an **MCP (Model Context Protocol)** tool, so any MCP-compatible AI app (for example Claude Desktop or an IDE) can search the company policies, not only this project's own agents.

`mcp_client_test.py` starts the server over stdio, discovers its tools and calls `search_policies`:

```
Tool found: search_policies
[remote_work_policy.md] Employees can work remotely up to 3 days per week.
...
```

Note: with the stdio transport, stdout carries the protocol messages, so the server must not `print`; logs go to stderr.

## Observability (Langfuse)

Every agent run is traced with Langfuse: the tool calls, their inputs and outputs, tokens and latency.

![Langfuse trace of the agent](docs/langfuse-trace.png)

In this trace, the full answer took about 8 s, but the vector search took only 0.37 s, so almost all the latency comes from the LLM, not from retrieval.

## Evaluation

### Keyword evaluation

`evaluate.py` runs 15 test questions (`eval/eval_questions.json`): 12 answerable and 3 not covered by the documents.

| Metric | Result |
|---|---|
| Answer accuracy (expected fact in the answer) | **15 / 15** |
| Retrieval hit rate (correct file in top 3) | **12 / 12** |

Measuring retrieval and answers separately shows whether a failure comes from **search** or from **generation**.

**Honest limitations:**

- The documents are small and simple (one rule per line). Real company documents (long PDFs, tables, overlapping rules) would need a harder test set.
- The check is a simple keyword match, so a correct answer that is phrased differently could fail, and an answer with an extra invented sentence could still pass.

### LLM-as-judge (DeepEval)

`deepeval_eval.py` grades answers with Gemini as a judge, using two standard RAG metrics:

| Metric | Result (5 questions) |
|---|---|
| Faithfulness (every claim supported by the retrieved chunks) | **1.0** |
| Answer relevancy (the answer addresses the question) | **1.0** |

**Testing the judge itself:** a fake answer (*"5 days per week, and a free laptop"*) only scored 0.0 on faithfulness after two fixes:

1. With the default settings, faithfulness only penalized the contradiction (5 vs 3 days), not the invented laptop, so I enabled `penalize_ambiguous_claims=True`.
2. Strict mode then flagged correct answers, because the judge got the chunks **without** source file names. Passing the same `[source] text` format the bot sees fixed it.

Using the same model as writer and judge can be lenient; a different or stronger judge model would be more reliable.

## Testing

`pytest` runs 8 tests for document loading, chunking, prompt building and the API (`/health`, `/ask`, and input validation). The LLM call is **mocked** with `monkeypatch`, so the tests are fast, free and deterministic. **GitHub Actions** runs them automatically on every push.

## Project structure

```
app/              the logic: loading, chunking, embeddings, search, RAG, agents
data/             policy documents
docs/             screenshots for the README
eval/             evaluation questions
experiments/      early learning scripts (kept for reference)
tests/            pytest tests (run automatically by GitHub Actions)
ingest.py         embed the documents and store them in pgvector
api.py            FastAPI app (POST /ask, GET /health)
evaluate.py       keyword evaluation
deepeval_eval.py  LLM-as-judge evaluation (DeepEval)
mcp_server.py     MCP server exposing search_policies
mcp_client_test.py  test client for the MCP server
```

## Run it locally

**Requirements:** Python 3.13, PostgreSQL with pgvector (e.g. Postgres.app on macOS), a Gemini API key, and optionally a Langfuse account for tracing.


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
LANGFUSE_SECRET_KEY=sk-lf-...
LANGFUSE_PUBLIC_KEY=...
LANGFUSE_BASE_URL=https://cloud.langfuse.com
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

Run the tests:

```bash
pytest
```

Run the keyword evaluation:

```bash
python evaluate.py
```

Run the LLM-as-judge evaluation:

```bash
python deepeval_eval.py
```

Try the agent version (traces appear in Langfuse):

```bash
python -m app.agent
```

Try the multi-agent LangGraph version:

```bash
python -m app.langgraph_agent
```

Try the MCP server with the test client:

```bash
python mcp_client_test.py
```

## What I would improve next

- **Chunking** by size with overlap, for long real-world documents
- **Hybrid search** (keywords + embeddings) for exact terms like codes or names
- **Reranking** the retrieved chunks for better precision
- **Vector index** (HNSW) for large document sets
- **Larger, harder evaluation set**, and a different model as the judge
- **Code-based checks** (e.g. reject answers without a source) alongside the LLM checker
- **Access control**, so employees only see documents they're allowed to

## Tools

Developed with help from AI tools (Claude and GitHub Copilot). I reviewed, ran and tested all code myself, and debugged real issues along the way (package builds on an Intel Mac, API rate limits, model overload errors).

---

Author: **Mahammad Aliyev** · [LinkedIn](https://www.linkedin.com/in/mahammadaliyev/)