# LangGraph Conversational Chatbot

A conversational AI chatbot built with **LangGraph**, backed by **PostgreSQL** for durable
conversation state, and deployed as a **Streamlit** app. Built as a hands-on project while
transitioning into AI/GenAI engineering — the focus is less on "call an LLM" and more on the
infrastructure around it: state persistence, connection resilience, and multi-thread conversation
management.

**Live demo:** [https://langgraph-app-chatbot-icnjj3aqxeqyqckktysd5n.streamlit.app/](https://langgraph-app-chatbot-icnjj3aqxeqyqckktysd5n.streamlit.app/)

---

## Why this project

Most LLM chatbot demos stop at "send a prompt, stream a response." This one goes one layer
deeper — treating conversation state as something that has to survive process restarts, cold
starts, and dropped connections, the way a real backend service would.

## Architecture

```mermaid
flowchart TD
    U[User message] --> APP[Streamlit app]
    APP --> CKPT[PostgresSaver checkpointer]
    CKPT --> CB[chatbot node]
    CB -->|calls| LLM[Hugging Face endpoint]
    CB --> ROUTE{tool call needed?}
    ROUTE -->|no| SAVE[save checkpoint]
    ROUTE -->|yes| TOOLS[tools node]
    TOOLS --> CB
    SAVE --> STREAM[stream response to UI]
    APP -.thread metadata.-> THREADS[(threads table)]
    CKPT -.conversation state.-> PG[(Postgres / Neon)]
```

**Design decisions worth noting:**

- **LangGraph over a plain LangChain chain** — the graph makes the control flow (chatbot → tool
  call → loop back → respond) explicit and inspectable, rather than hidden inside a chain
  abstraction. Adding a second or third tool later is a node + an edge, not a rewrite.
- **Postgres-backed checkpointing, not in-memory** — conversation state (`MemorySaver`) dies with
  the process. `PostgresSaver` persists full graph state per `thread_id`, so a conversation
  survives an app restart, a Streamlit Cloud sleep/wake cycle, or a page refresh.
- **A separate `threads` table alongside LangGraph's own checkpoint tables** — checkpoint data is
  an opaque blob, not something you want to query for a UI thread list. A thin metadata table
  (`thread_id`, `title`, `created_at`) is a standard pattern: opaque state store + queryable index
  table, kept separate on purpose.
- **Connection pooling (`psycopg_pool`), not a single long-lived connection** — serverless Postgres
  (Neon) closes idle connections when it scales to zero. A single cached connection breaks the app
  on the next request; a pool with connection health checks reconnects transparently.

## Tech stack

| Layer               | Choice                                                            |
| ------------------- | ----------------------------------------------------------------- |
| Orchestration       | LangGraph                                                         |
| LLM                 | Hugging Face Inference Endpoint (Qwen2.5-7B-Instruct)             |
| State persistence   | PostgreSQL (Neon, serverless) via `langgraph-checkpoint-postgres` |
| Connection handling | `psycopg_pool`                                                    |
| UI                  | Streamlit                                                         |
| Hosting             | Streamlit Community Cloud                                         |

## Features

- Multi-turn conversation with full history persisted across sessions
- Tool-calling agent loop (calculator tool as a working example — see `app/tools.py`)
- Multiple conversation threads, listed and switchable from the sidebar
- Thread list and history survive a page refresh (backed by Postgres, not browser state)
- Token-by-token streaming responses

## Running locally

```bash
git clone https://github.com/<your-username>/langgraph-postgres-chatbot.git
cd langgraph-postgres-chatbot
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
```

Create a `.env` file:

```bash
HUGGINGFACEHUB_API_TOKEN=hf_xxxxxxxxxxxxxxxxxxxxxxxxxxxxx
POSTGRES_URI=postgresql://user:password@host/dbname?sslmode=require
```

```bash
streamlit run streamlit_app.py
```

## Project structure

```
├── streamlit_app.py     # UI, session handling, thread switching
├── app/
│   ├── config.py         # secrets loading (local .env + Streamlit Cloud st.secrets)
│   ├── llm.py              # Hugging Face model setup
│   ├── tools.py              # tool definitions
│   ├── db.py                   # connection pool, checkpointer, threads table
│   └── graph.py                  # LangGraph StateGraph definition
└── requirements.txt
```

## What I'd build next

- Anonymous per-visitor thread scoping (cookie-based ID) — currently all threads are visible to
  any visitor, which is fine for a personal demo but not for a shared/public deployment
- Swap the calculator tool for a retrieval tool over a small document set, to exercise the
  tool-routing branch with something closer to a real RAG use case
- Structured output / JSON mode for cases where the response needs to drive UI state, not just
  render as text

## License

MIT
