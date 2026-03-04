"""Tests for the LangChain SQL agent and database connectivity."""

import sqlite3
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest

from agent.config import DATABASE_PATH, SYSTEM_PROMPT


# --- Database Tests ---

class TestDatabase:
    """Test database connectivity and schema."""

    @pytest.fixture
    def db_connection(self) -> sqlite3.Connection:
        """Create a connection to the test database."""
        db_path = Path(DATABASE_PATH)
        if not db_path.exists():
            pytest.skip("Database not seeded. Run: python data/seed_db.py")
        conn = sqlite3.connect(str(db_path))
        yield conn
        conn.close()

    def test_database_exists(self) -> None:
        """Database file should exist after seeding."""
        db_path = Path(DATABASE_PATH)
        if not db_path.exists():
            pytest.skip("Database not seeded. Run: python data/seed_db.py")
        assert db_path.exists()

    def test_tables_exist(self, db_connection: sqlite3.Connection) -> None:
        """All required tables should be present."""
        cursor = db_connection.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = {row[0] for row in cursor.fetchall()}
        assert "customers" in tables
        assert "products" in tables
        assert "orders" in tables
        assert "order_items" in tables

    def test_revenue_summary_view_exists(self, db_connection: sqlite3.Connection) -> None:
        """Revenue summary view should be queryable."""
        cursor = db_connection.cursor()
        cursor.execute("SELECT * FROM revenue_summary LIMIT 1")
        row = cursor.fetchone()
        assert row is not None

    def test_customer_count(self, db_connection: sqlite3.Connection) -> None:
        """Should have 50 customers."""
        cursor = db_connection.cursor()
        cursor.execute("SELECT COUNT(*) FROM customers")
        count = cursor.fetchone()[0]
        assert count == 50

    def test_product_count(self, db_connection: sqlite3.Connection) -> None:
        """Should have 30 products."""
        cursor = db_connection.cursor()
        cursor.execute("SELECT COUNT(*) FROM products")
        count = cursor.fetchone()[0]
        assert count == 30

    def test_order_count_minimum(self, db_connection: sqlite3.Connection) -> None:
        """Should have at least 500 orders."""
        cursor = db_connection.cursor()
        cursor.execute("SELECT COUNT(*) FROM orders")
        count = cursor.fetchone()[0]
        assert count >= 500

    def test_order_items_exist(self, db_connection: sqlite3.Connection) -> None:
        """Every order should have at least one item."""
        cursor = db_connection.cursor()
        cursor.execute("""
            SELECT COUNT(*) FROM orders o
            WHERE NOT EXISTS (SELECT 1 FROM order_items oi WHERE oi.order_id = o.id)
        """)
        orphan_count = cursor.fetchone()[0]
        assert orphan_count == 0

    def test_data_spans_12_months(self, db_connection: sqlite3.Connection) -> None:
        """Order data should span at least 11 months."""
        cursor = db_connection.cursor()
        cursor.execute("""
            SELECT
                CAST((julianday(MAX(order_date)) - julianday(MIN(order_date))) / 30 AS INTEGER)
            FROM orders
        """)
        months = cursor.fetchone()[0]
        assert months >= 11


# --- Agent Tests ---

class TestAgentConfig:
    """Test agent configuration."""

    def test_system_prompt_contains_schema(self) -> None:
        """System prompt should describe the database schema."""
        assert "customers" in SYSTEM_PROMPT
        assert "products" in SYSTEM_PROMPT
        assert "orders" in SYSTEM_PROMPT
        assert "order_items" in SYSTEM_PROMPT
        assert "revenue_summary" in SYSTEM_PROMPT

    def test_system_prompt_contains_instructions(self) -> None:
        """System prompt should contain behavioral instructions."""
        assert "SQL" in SYSTEM_PROMPT
        assert "business" in SYSTEM_PROMPT.lower()


class TestEnterpriseDataAgent:
    """Test agent initialization and session management."""

    def test_agent_clear_session(self) -> None:
        """Clearing a session should remove its memory."""
        from agent.sql_agent import EnterpriseDataAgent

        with patch("agent.sql_agent._create_llm"), \
             patch("agent.sql_agent._create_database"):
            agent = EnterpriseDataAgent()
            # Simulate a session
            agent._sessions["test-session"] = MagicMock()
            assert "test-session" in agent._sessions

            agent.clear_session("test-session")
            assert "test-session" not in agent._sessions

    def test_agent_clear_nonexistent_session(self) -> None:
        """Clearing a non-existent session should not raise."""
        from agent.sql_agent import EnterpriseDataAgent

        with patch("agent.sql_agent._create_llm"), \
             patch("agent.sql_agent._create_database"):
            agent = EnterpriseDataAgent()
            agent.clear_session("nonexistent")  # Should not raise
