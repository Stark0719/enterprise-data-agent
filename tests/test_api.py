"""Tests for the FastAPI backend endpoints."""

from unittest.mock import patch, MagicMock

import pytest
from fastapi.testclient import TestClient

from api.main import app


@pytest.fixture
def client() -> TestClient:
    """Create a test client with mocked agent."""
    mock_agent = MagicMock()
    mock_agent.query.return_value = {
        "response": "The top product is Cloud Platform License with $125,000 in revenue.",
        "sql_query": "SELECT name, SUM(total) FROM products GROUP BY name ORDER BY 2 DESC LIMIT 1",
        "error": None,
    }

    with patch("api.main.get_agent", return_value=mock_agent):
        yield TestClient(app)


class TestHealthEndpoint:
    """Tests for the /health endpoint."""

    def test_health_returns_200(self, client: TestClient) -> None:
        """Health endpoint should return 200."""
        response = client.get("/health")
        assert response.status_code == 200

    def test_health_returns_status(self, client: TestClient) -> None:
        """Health endpoint should return healthy status."""
        response = client.get("/health")
        data = response.json()
        assert data["status"] == "healthy"
        assert "version" in data


class TestChatEndpoint:
    """Tests for the /chat endpoint."""

    def test_chat_returns_200(self, client: TestClient) -> None:
        """Chat endpoint should return 200 for valid requests."""
        response = client.post("/chat", json={
            "message": "What are the top products?",
            "session_id": "test-session",
        })
        assert response.status_code == 200

    def test_chat_returns_response(self, client: TestClient) -> None:
        """Chat endpoint should return a response with expected fields."""
        response = client.post("/chat", json={
            "message": "What are the top products?",
            "session_id": "test-session",
        })
        data = response.json()
        assert "response" in data
        assert "sql_query" in data
        assert "session_id" in data
        assert data["session_id"] == "test-session"

    def test_chat_empty_message_rejected(self, client: TestClient) -> None:
        """Chat endpoint should reject empty messages."""
        response = client.post("/chat", json={
            "message": "",
            "session_id": "test-session",
        })
        assert response.status_code == 422

    def test_chat_generates_session_id(self, client: TestClient) -> None:
        """Chat endpoint should generate session_id if not provided."""
        response = client.post("/chat", json={
            "message": "What is total revenue?",
        })
        assert response.status_code == 200
        data = response.json()
        assert data["session_id"] is not None


class TestResetEndpoint:
    """Tests for the /reset endpoint."""

    def test_reset_returns_200(self, client: TestClient) -> None:
        """Reset endpoint should return 200."""
        response = client.post("/reset", params={"session_id": "test-session"})
        assert response.status_code == 200

    def test_reset_returns_confirmation(self, client: TestClient) -> None:
        """Reset endpoint should confirm the session was cleared."""
        response = client.post("/reset", params={"session_id": "test-session"})
        data = response.json()
        assert data["status"] == "session cleared"


class TestCORS:
    """Test CORS middleware configuration."""

    def test_cors_headers_present(self, client: TestClient) -> None:
        """CORS headers should be present on responses."""
        response = client.options(
            "/chat",
            headers={
                "Origin": "http://localhost:8501",
                "Access-Control-Request-Method": "POST",
            },
        )
        assert response.status_code == 200
