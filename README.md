# 🏢 Internal Policy Assistant (RAG Chatbot)

![tests](https://github.com/Aliyev085/Internal-Policy-Assistant/actions/workflows/tests.yml/badge.svg)
![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![Gemini](https://img.shields.io/badge/Gemini-API-8E75B2?logo=googlegemini&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-pgvector-4169E1?logo=postgresql&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-multi--agent-1C3C3C)
![MCP](https://img.shields.io/badge/MCP-server-D97757)

An AI assistant that answers employee questions about company policies (vacation, remote work, IT security) **only from company documents**. It cites the source for every answer and says **"I don't know"** when the documents don't cover the question.

| Question | Answer |
|---|---|
| How many days can I work from home? | Up to 3 days per week. `[remote_work_policy.md]` |
| How many days of parental leave do I get? | I don't know based on the company policies. |

## 🗺️ Architecture

```mermaid
flowchart LR
    U(["👤 User"]):::user --> API["⚡ FastAPI<br/>POST /ask"]:::api
    MCPC(["🤖 Other AI apps"]):::user --> MCP["🔌 MCP server"]:::api
    API --> AG["🧠 Agents<br/>RAG · function calling · LangGraph"]:::llm
    MCP --> DB
    AG <--> DB[("🗄️ PostgreSQL<br/>+ pgvector")]:::db
    AG <--> GEM["✨ Gemini<br/>embeddings + answers"]:::llm
    AG -. traces .-> LF["📊 Langfuse"]:::ops

    classDef user fill:#FDE68A,stroke:#B45309,color:#000
    classDef api fill:#A7F3D0,stroke:#047857,color:#000
    classDef llm fill:#DDD6FE,stroke:#6D28D9,color:#000
    classDef db fill:#BFDBFE,stroke:#1D4ED8,color:#000
    classDef ops fill:#FBCFE8,stroke:#BE185D,color:#000
```

## 🔄 RAG flow

```mermaid
flowchart TD
    subgraph INGEST["📥 1. Ingest (run once)"]
        direction LR
        A["📄 Policy documents"]:::doc --> B["✂️ Chunking<br/>one chunk per rule"]:::step
        B --> C["🔢 gemini-embedding-001<br/>text → 3072 numbers"]:::llm
        C --> D[("🗄️ pgvector")]:::db
    end

    subgraph ASK["💬 2. Ask (every question)"]
        direction LR
        Q["❓ Question"]:::doc --> E["🔢 Embed the question"]:::llm
        E --> S["🔍 Top 3 rules from pgvector<br/>cosine distance in SQL"]:::db
        S --> P["📝 Prompt<br/>rules + sources + question"]:::step
        P --> G["✨ gemini-3.5-flash"]:::llm
        G --> OUT["✅ Answer + source<br/>or 'I don't know'"]:::ok
    end

    INGEST ==> ASK

    classDef doc fill:#FDE68A,stroke:#B45309,color:#000
    classDef step fill:#E5E7EB,stroke:#374151,color:#000
    classDef llm fill:#DDD6FE,stroke:#6D28D9,color:#000
    classDef db fill:#BFDBFE,stroke:#1D4ED8,color:#000
    classDef ok fill:#A7F3D0,stroke:#047857,color:#000
    style INGEST fill:#F8FAFC,stroke:#94A3B8
    style ASK fill:#F8FAFC,stroke:#94A3B8
```

## 🤖 Multi-agent version (LangGraph)

The writer agent **decides** which tools to call (`search_policies`, `get_today_date`). Then a checker agent removes any sentence the retrieved rules don't support.

```mermaid
flowchart LR
    S([▶ START]):::edge --> L["✍️ Writer agent<br/>Gemini"]:::llm
    L -- "needs a tool" --> T["🛠️ Tools<br/>search_policies · get_today_date"]:::tool
    T --> L
    L -- "draft answer" --> C["🔎 Checker agent<br/>removes unsupported claims"]:::check
    C --> E([⏹ END]):::edge

    classDef edge fill:#E5E7EB,stroke:#374151,color:#000
    classDef llm fill:#DDD6FE,stroke:#6D28D9,color:#000
    classDef tool fill:#BFDBFE,stroke:#1D4ED8,color:#000
    classDef check fill:#FECACA,stroke:#B91C1C,color:#000
```

> **Caught in testing:** the writer added *"check the HR portal"*, which isn't in the documents. The checker removed it and kept the correct facts.

## 📊 Results

| Evaluation | Metric | Result |
|---|---|---|
| Keyword set (15 questions) | Answer accuracy | **15 / 15** |
| | Retrieval hit rate (correct file in top 3) | **12 / 12** |
| DeepEval (LLM-as-judge) | Faithfulness | **1.0** |
| | Answer relevancy | **1.0** |
| Judge sanity check | Fake hallucinated answer | **0.0** ✅ |

## ✨ Highlights

- 🛡️ **Guardrails:** always search for policy questions, never invent topics, refuse off-topic requests
- 🔁 **Retries:** retry on 503 (model overloaded), no retry on 429 (quota)
- 📊 **Langfuse tracing:** the answer took ~8 s but search only 0.37 s, so the latency is in the LLM
- 🔌 **MCP server:** any MCP app (e.g. Claude Desktop) can search the policies
- 🧪 **pytest + GitHub Actions:** 8 tests with a mocked LLM, run on every push

## 🚀 Quick start

```bash
git clone https://github.com/Aliyev085/Internal-Policy-Assistant.git
cd Internal-Policy-Assistant
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
```

Create a `.env` file with `GEMINI_API_KEY`, `DATABASE_URL` and (optional) the `LANGFUSE_*` keys. Then:

```bash
createdb policy_assistant
psql policy_assistant -c "CREATE EXTENSION vector;"
python ingest.py               # embed the documents
uvicorn api:app --reload       # open http://127.0.0.1:8000/docs
```

| Try | Command |
|---|---|
| Tests | `pytest` |
| Keyword evaluation | `python evaluate.py` |
| LLM-as-judge | `python deepeval_eval.py` |
| Agent | `python -m app.agent` |
| Multi-agent | `python -m app.langgraph_agent` |
| MCP server | `python mcp_client_test.py` |

## 🔭 Next steps

Chunking with overlap for long documents · hybrid search · reranking · HNSW index · a bigger test set with a different judge model · access control

---

Built with help from Claude and GitHub Copilot. I reviewed, ran and tested all code myself.
Author: **Mahammad Aliyev** · [LinkedIn](https://www.linkedin.com/in/mahammadaliyev/)
