"""
Tests for Trip_advisory API.
Run from the repo root:
    pytest -v
"""

import os
import sys
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.dirname(__file__))

import deps  # noqa: E402
from app import app  # noqa: E402
from exceptions import CityNotFoundError  # noqa: E402


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------
MOCK_WEATHER = {"city": "Manali", "temperature": 15.0, "windspeed": 10.0}

MOCK_AI_RESULT = {
    "city": "Manali",
    "days": 3,
    "temperature": 15.0,
    "windspeed": 10.0,
    "weather_condition": "Cool & Pleasant",
    "packing_list": ["Jacket", "Warm socks", "Sunscreen", "Water bottle"],
    "advisory_message": "Manali is beautiful this time of year. Stay warm and hydrated!",
    "advisory_message": "Manali is beautiful this time of year. Stay warm and hydrated!",
}


@pytest.fixture
def client():
    """Create TestClient with mocked dependencies."""

    # Mock HTTP client (httpx.AsyncClient) — doesn't hit real network
    mock_http_client = AsyncMock()

    # Mock advisor graph — doesn't hit real Gemini
    mock_advisor = AsyncMock()
    mock_advisor.ainvoke = AsyncMock(return_value=MOCK_AI_RESULT)

    # Override FastAPI deps
    app.dependency_overrides[deps.get_http_client] = lambda: _yield_mock(mock_http_client)
    app.dependency_overrides[deps.get_advisor_graph] = lambda req=None: mock_advisor

    with (
        patch("app.aget_weather_data", new=AsyncMock(return_value=MOCK_WEATHER)),
        TestClient(app) as c,
    ):
        yield c

    app.dependency_overrides.clear()


async def _yield_mock(obj):
    """Async generator wrapper so get_http_client override works as a Depends."""
    yield obj


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------
class TestAdvisoryEndpoint:

    def test_success_200_and_process_time_header(self, client):
        """Happy path: valid city + days → 200 with all fields + X-Process-Time header."""
        response = client.post("/advisory", json={"city": "Manali", "days": 3})
        assert response.status_code == 200

        data = response.json()
        assert data["city"] == "Manali"
        assert data["days"] == 3
        assert data["temperature"] == 15.0
        assert data["windspeed"] == 10.0
        assert isinstance(data["packing_list"], list)
        assert isinstance(data["message"], str)

        # Middleware should inject timing header
        assert "X-Process-Time" in response.headers

    def test_days_too_high_returns_422(self, client):
        """days > 15 must fail Pydantic validation → 422 Unprocessable Entity."""
        response = client.post("/advisory", json={"city": "Manali", "days": 20})
        assert response.status_code == 422

    def test_days_zero_returns_422(self, client):
        """days < 1 must fail Pydantic validation → 422."""
        response = client.post("/advisory", json={"city": "Manali", "days": 0})
        assert response.status_code == 422

    def test_city_too_short_returns_422(self, client):
        """city with fewer than 2 chars → 422."""
        response = client.post("/advisory", json={"city": "A", "days": 3})
        assert response.status_code == 422

    def test_city_not_found_returns_404(self, client):
        """When weather_service raises CityNotFoundError → custom 404 JSON."""
        with patch(
            "app.aget_weather_data",
            new=AsyncMock(side_effect=CityNotFoundError("XYZCity")),
        ):
            response = client.post("/advisory", json={"city": "XYZCity", "days": 3})

        assert response.status_code == 404
        body = response.json()
        assert body["success"] is False
        assert body["error_code"] == "CITY_NOT_FOUND"
        assert "XYZCity" in body["message"]
        assert body["path"] == "/advisory"

    def test_missing_city_field_returns_422(self, client):
        """Request body without city → 422."""
        response = client.post("/advisory", json={"days": 3})
        assert response.status_code == 422

    def test_missing_days_field_returns_422(self, client):
        """Request body without days → 422."""
        response = client.post("/advisory", json={"city": "Manali"})
        assert response.status_code == 422
