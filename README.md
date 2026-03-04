# Enterprise Data Insights Agent

> An AI-powered chatbot that connects to a SQL database and lets users ask natural language questions to get business insights — no SQL knowledge required.

![Python](https://img.shields.io/badge/Python-3.11+-blue)
![LangChain](https://img.shields.io/badge/LangChain-0.3-green)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-teal)
![Streamlit](https://img.shields.io/badge/Streamlit-1.41-red)

---

## Architecture

```mermaid
graph LR
    A[👤 User] -->|Natural Language| B[Streamlit UI]
    B -->|REST API| C[FastAPI Backend]
    C -->|Query| D[LangChain SQL Agent]
    D -->|LLM Calls| E[OpenAI / Anthropic]
    D -->|SQL Queries| F[(SQLite Database)]
    F -->|Results| D
    D -->|Answer| C
    C -->|Response + SQL| B
    B -->|Business Insight| A

    style A fill:#f9f,stroke:#333
    style B fill:#ff6b6b,stroke:#333,color:#fff
    style C fill:#4ecdc4,stroke:#333,color:#fff
    style D fill:#45b7d1,stroke:#333,color:#fff
    style E fill:#96ceb4,stroke:#333
    style F fill:#ffeaa7,stroke:#333
```

## Features

- **Natural Language Queries** — Ask questions in plain English, get data-driven answers
- **Automatic SQL Generation** — LangChain agent writes and executes SQL behind the scenes
- **Conversation Memory** — Follow-up questions retain context from previous exchanges
- **SQL Transparency** — View the exact SQL query used for every answer
- **Dual LLM Support** — Works with both OpenAI (GPT-4o) and Anthropic (Claude) models
- **Session Management** — Multiple concurrent users with isolated conversation histories
- **Rate Limiting** — Built-in request throttling to prevent API abuse
- **Realistic Sample Data** — 500+ orders across 50 customers and 30 products with seasonal trends

## Tech Stack

| Layer | Technology |
|-------|-----------|
| **Frontend** | Streamlit |
| **Backend** | FastAPI + Uvicorn |
| **AI Agent** | LangChain SQL Agent |
| **LLM** | OpenAI GPT-4o-mini / Anthropic Claude |
| **Database** | SQLite |
| **Testing** | pytest |

## Quick Start

### Prerequisites

- Python 3.11+
- An OpenAI or Anthropic API key

### 1. Clone the repository

```bash
git clone https://github.com/yourusername/enterprise-data-agent.git
cd enterprise-data-agent
```

### 2. Create a virtual environment

```bash
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

```bash
cp .env.example .env
# Edit .env and add your API key
```

### 5. Seed the database

```bash
python data/seed_db.py
```

### 6. Start the API server

```bash
uvicorn api.main:app --reload
```

### 7. Launch the frontend (in a new terminal)

```bash
streamlit run frontend/app.py
```

Open **http://localhost:8501** in your browser and start asking questions!

## Example Queries

| Question | What It Does |
|----------|-------------|
| *"What are the top 5 products by revenue?"* | Ranks products by total sales |
| *"Show me monthly sales trends"* | Aggregates revenue by month |
| *"Which customer segment is most profitable?"* | Compares profit margins across segments |
| *"What's the average order value by region?"* | Calculates AOV grouped by geography |
| *"Compare Hardware vs Software revenue"* | Category-level revenue comparison |
| *"Who are our top 10 customers?"* | Customer leaderboard by total spend |

## Screenshots

> *Screenshots will be added after deployment*

| Chat Interface | SQL Query View |
|:-:|:-:|
| ![Chat](screenshots/chat.png) | ![SQL](screenshots/sql-view.png) |

## Project Structure

```
enterprise-data-agent/
├── agent/
│   ├── __init__.py
│   ├── config.py          # Configuration and system prompt
│   └── sql_agent.py       # LangChain SQL agent with memory
├── api/
│   ├── __init__.py
│   └── main.py            # FastAPI endpoints
├── data/
│   └── seed_db.py         # Database seeding script
├── frontend/
│   └── app.py             # Streamlit chat UI
├── tests/
│   ├── __init__.py
│   ├── test_agent.py      # Agent and database tests
│   └── test_api.py        # API endpoint tests
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## Running Tests

```bash
# Seed the database first
python data/seed_db.py

# Run all tests
pytest tests/ -v
```

## Configuration

All settings are configurable via environment variables:

| Variable | Default | Description |
|----------|---------|-------------|
| `LLM_PROVIDER` | `openai` | LLM provider (`openai` or `anthropic`) |
| `MODEL_NAME` | `gpt-4o-mini` | Model to use for queries |
| `OPENAI_API_KEY` | — | OpenAI API key |
| `ANTHROPIC_API_KEY` | — | Anthropic API key |
| `DATABASE_PATH` | `data/enterprise.db` | Path to SQLite database |
| `MEMORY_WINDOW_SIZE` | `5` | Number of conversation turns to remember |
| `RATE_LIMIT_RPM` | `30` | Max API requests per minute per client |

## Future Improvements

- **Vector Database Integration** — Add RAG with unstructured data (PDFs, docs) using ChromaDB
- **Multi-Database Support** — Connect to PostgreSQL, MySQL, and other databases
- **Authentication & RBAC** — User login with role-based data access controls
- **Deployment to AWS** — Dockerized deployment with ECS/Fargate and RDS
- **Query Caching** — Cache frequent queries to reduce LLM API costs
- **Export & Visualization** — Generate charts and export results to CSV/Excel
- **Audit Logging** — Track all queries for compliance and analytics

---

Built with LangChain, FastAPI, and Streamlit.
