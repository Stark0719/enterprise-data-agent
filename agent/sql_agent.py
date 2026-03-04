"""
LangChain SQL Agent for natural language database queries.

Supports both OpenAI and Anthropic LLM providers with conversation
memory and graceful error handling.
"""

from __future__ import annotations

import logging
from collections import deque
from dataclasses import dataclass, field
from typing import Any

from langchain_community.utilities import SQLDatabase
from langchain_community.agent_toolkits import create_sql_agent
from langchain_core.messages import HumanMessage, AIMessage

from agent.config import (
    DATABASE_PATH,
    LLM_PROVIDER,
    MODEL_NAME,
    OPENAI_API_KEY,
    ANTHROPIC_API_KEY,
    LLM_TEMPERATURE,
    MEMORY_WINDOW_SIZE,
    AGENT_MAX_ITERATIONS,
    AGENT_REQUEST_TIMEOUT,
    SYSTEM_PROMPT,
)

logger = logging.getLogger(__name__)


@dataclass
class ChatMemory:
    """Simple sliding-window conversation memory."""

    max_turns: int = MEMORY_WINDOW_SIZE
    _history: deque = field(default_factory=lambda: deque(maxlen=MEMORY_WINDOW_SIZE))

    def add(self, user_msg: str, ai_msg: str) -> None:
        self._history.append((user_msg, ai_msg))

    def get_history_text(self) -> str:
        if not self._history:
            return ""
        lines = ["\n\nPrevious conversation:"]
        for user_msg, ai_msg in self._history:
            lines.append(f"User: {user_msg}")
            lines.append(f"Assistant: {ai_msg}")
        return "\n".join(lines)

    def clear(self) -> None:
        self._history.clear()


def _create_llm() -> Any:
    """Create the LLM instance based on the configured provider."""
    if LLM_PROVIDER == "anthropic":
        from langchain_anthropic import ChatAnthropic

        if not ANTHROPIC_API_KEY:
            raise ValueError("ANTHROPIC_API_KEY is required when LLM_PROVIDER=anthropic")
        return ChatAnthropic(
            model=MODEL_NAME,
            anthropic_api_key=ANTHROPIC_API_KEY,
            temperature=LLM_TEMPERATURE,
            timeout=float(AGENT_REQUEST_TIMEOUT),
        )
    else:
        from langchain_openai import ChatOpenAI

        if not OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY is required when LLM_PROVIDER=openai")
        return ChatOpenAI(
            model=MODEL_NAME,
            api_key=OPENAI_API_KEY,
            temperature=LLM_TEMPERATURE,
            request_timeout=AGENT_REQUEST_TIMEOUT,
        )


def _create_database() -> SQLDatabase:
    """Create a SQLDatabase connection to the enterprise database."""
    db_uri = f"sqlite:///{DATABASE_PATH}"
    return SQLDatabase.from_uri(db_uri)


class EnterpriseDataAgent:
    """SQL agent with conversation memory for enterprise data queries."""

    def __init__(self) -> None:
        self.db = _create_database()
        self.llm = _create_llm()
        self._sessions: dict[str, ChatMemory] = {}

    def _get_memory(self, session_id: str) -> ChatMemory:
        """Get or create conversation memory for a session."""
        if session_id not in self._sessions:
            self._sessions[session_id] = ChatMemory(max_turns=MEMORY_WINDOW_SIZE)
        return self._sessions[session_id]

    def clear_session(self, session_id: str) -> None:
        """Clear conversation memory for a session."""
        self._sessions.pop(session_id, None)

    def query(self, message: str, session_id: str = "default") -> dict[str, Any]:
        """
        Process a natural language query and return the response.

        Returns:
            dict with keys:
                - response: The agent's natural language answer
                - sql_query: The SQL query used (if any)
                - error: Error message (if any)
        """
        memory = self._get_memory(session_id)

        try:
            agent_executor = create_sql_agent(
                llm=self.llm,
                db=self.db,
                agent_type="openai-tools",
                verbose=True,
                max_iterations=AGENT_MAX_ITERATIONS,
                extra_tools=[],
                prefix=SYSTEM_PROMPT,
            )

            # Build input with chat history context
            history_text = memory.get_history_text()
            full_input = f"{history_text}\nCurrent question: {message}" if history_text else message

            result = agent_executor.invoke({"input": full_input})
            output = result.get("output", "I wasn't able to generate a response.")

            # Extract SQL query from intermediate steps if available
            sql_query = _extract_sql_query(result)

            # Save to memory
            memory.add(message, output)

            return {
                "response": output,
                "sql_query": sql_query,
                "error": None,
            }

        except ValueError as e:
            logger.error("Value error in agent query: %s", e)
            return {
                "response": f"Configuration error: {e}",
                "sql_query": None,
                "error": str(e),
            }
        except Exception as e:
            logger.exception("Unexpected error in agent query")
            return {
                "response": (
                    "I encountered an error while processing your question. "
                    "Please try rephrasing or ask a different question."
                ),
                "sql_query": None,
                "error": str(e),
            }


def _extract_sql_query(result: dict[str, Any]) -> str | None:
    """Extract the SQL query from the agent's intermediate steps."""
    try:
        steps = result.get("intermediate_steps", [])
        for step in steps:
            if len(step) >= 2:
                action = step[0]
                if hasattr(action, "tool") and action.tool in ("sql_db_query", "sql_db_query_checker"):
                    tool_input = getattr(action, "tool_input", "")
                    if isinstance(tool_input, dict):
                        return tool_input.get("query", str(tool_input))
                    return str(tool_input)
    except Exception:
        pass
    return None


# Module-level singleton for convenience
_agent: EnterpriseDataAgent | None = None


def get_agent() -> EnterpriseDataAgent:
    """Get or create the singleton agent instance."""
    global _agent
    if _agent is None:
        _agent = EnterpriseDataAgent()
    return _agent
