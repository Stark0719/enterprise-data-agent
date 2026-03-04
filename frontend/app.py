"""
Streamlit Chat UI for the Enterprise Data Insights Agent.

A clean, professional chat interface that communicates with the
FastAPI backend to deliver AI-powered business intelligence.
"""

import uuid

import requests
import streamlit as st

# --- Configuration ---

API_URL = "http://localhost:8000"

EXAMPLE_QUESTIONS = [
    "What are the top 5 products by total revenue?",
    "Show me monthly sales trends over the past year",
    "Which customer segment generates the most profit?",
    "What are the sales by region?",
    "Which product category has the highest profit margins?",
    "Who are our top 10 customers by total spend?",
    "What is the average order value by segment?",
    "Show me the order status distribution",
    "What were the best-selling products last quarter?",
    "Compare revenue between Hardware and Software categories",
]


# --- Page Config ---

st.set_page_config(
    page_title="Enterprise Data Insights",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- Custom Styling ---

st.markdown("""
<style>
    .stApp {
        max-width: 1200px;
        margin: 0 auto;
    }
    .main-header {
        text-align: center;
        padding: 1rem 0;
        border-bottom: 2px solid #f0f2f6;
        margin-bottom: 1rem;
    }
    .main-header h1 {
        margin-bottom: 0.25rem;
    }
    .main-header p {
        color: #6b7280;
        font-size: 1.1rem;
    }
    .sql-expander {
        background-color: #f8f9fa;
        border-radius: 8px;
        padding: 0.5rem;
    }
    div[data-testid="stSidebar"] {
        background-color: #fafbfc;
    }
    .example-btn {
        margin-bottom: 4px;
    }
</style>
""", unsafe_allow_html=True)


# --- Session State ---

if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())

if "messages" not in st.session_state:
    st.session_state.messages = []

if "pending_question" not in st.session_state:
    st.session_state.pending_question = None


# --- Sidebar ---

with st.sidebar:
    st.markdown("## 📊 Data Insights Agent")
    st.markdown("Ask natural language questions about your enterprise data and get instant analytics.")

    st.divider()

    st.markdown("### 💡 Example Questions")
    st.caption("Click any question to ask it:")

    for question in EXAMPLE_QUESTIONS:
        if st.button(question, key=f"ex_{question[:30]}", use_container_width=True):
            st.session_state.pending_question = question

    st.divider()

    if st.button("🔄 Reset Conversation", use_container_width=True, type="secondary"):
        try:
            requests.post(
                f"{API_URL}/reset",
                params={"session_id": st.session_state.session_id},
                timeout=5,
            )
        except requests.RequestException:
            pass
        st.session_state.messages = []
        st.session_state.session_id = str(uuid.uuid4())
        st.rerun()

    st.divider()

    st.markdown("### ⚙️ About")
    st.caption(
        "Powered by LangChain SQL Agent and GPT-4o-mini. "
        "Queries an e-commerce database with customers, products, "
        "orders, and revenue data."
    )


# --- Main Content ---

st.markdown("""
<div class="main-header">
    <h1>Enterprise Data Insights Agent</h1>
    <p>Ask questions about your business data in plain English</p>
</div>
""", unsafe_allow_html=True)


def send_message(message: str) -> dict | None:
    """Send a message to the API and return the response."""
    try:
        response = requests.post(
            f"{API_URL}/chat",
            json={
                "message": message,
                "session_id": st.session_state.session_id,
            },
            timeout=120,
        )
        response.raise_for_status()
        return response.json()
    except requests.ConnectionError:
        st.error(
            "Could not connect to the API server. "
            "Make sure the backend is running: `uvicorn api.main:app --reload`"
        )
        return None
    except requests.HTTPError as e:
        if e.response.status_code == 429:
            st.warning("Rate limit exceeded. Please wait a moment before trying again.")
        else:
            st.error(f"API error: {e.response.status_code}")
        return None
    except requests.Timeout:
        st.error("Request timed out. The query may be too complex — try simplifying it.")
        return None


# Display chat history
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("sql_query"):
            with st.expander("🔍 View SQL Query"):
                st.code(msg["sql_query"], language="sql")

# Handle pending question from sidebar
if st.session_state.pending_question:
    prompt = st.session_state.pending_question
    st.session_state.pending_question = None

    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Analyzing your data..."):
            result = send_message(prompt)

        if result:
            st.markdown(result["response"])
            if result.get("sql_query"):
                with st.expander("🔍 View SQL Query"):
                    st.code(result["sql_query"], language="sql")
            st.session_state.messages.append({
                "role": "assistant",
                "content": result["response"],
                "sql_query": result.get("sql_query"),
            })

    st.rerun()

# Chat input
if prompt := st.chat_input("Ask a question about your business data..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Analyzing your data..."):
            result = send_message(prompt)

        if result:
            st.markdown(result["response"])
            if result.get("sql_query"):
                with st.expander("🔍 View SQL Query"):
                    st.code(result["sql_query"], language="sql")
            st.session_state.messages.append({
                "role": "assistant",
                "content": result["response"],
                "sql_query": result.get("sql_query"),
            })
