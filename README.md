# Smart AI Weather & Travel Advisory API

An async **FastAPI** + **LangGraph** + **Google Gemini** backend that fetches live weather data for any destination using Open-Meteo and generates personalized packing lists and travel safety advisories.

## Live Deployment (Railway)

- **Base URL:** https://trip-advisory-api-production.up.railway.app
- **Swagger UI:** https://trip-advisory-api-production.up.railway.app/docs
- **OpenAPI JSON:** https://trip-advisory-api-production.up.railway.app/openapi.json

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/advisory` | Fetch live Open-Meteo weather & generate LangGraph + Gemini packing list and travel advisory |
| `GET` | `/docs` | Interactive Swagger UI |
| `GET` | `/openapi.json` | OpenAPI 3 specification |

### Quick `curl` Example (Live API)

```bash
curl -X POST https://trip-advisory-api-production.up.railway.app/advisory \
  -H "Content-Type: application/json" \
  -d '{"city": "Manali", "days": 5}'
```

## Features

- **Async Weather Integration (`weather_service.py`):** Uses `httpx.AsyncClient` to geocode a city and fetch live temperature and windspeed from the Open-Meteo API.
- **LangGraph AI Workflow (`ai_advisor.py`):** Two-node `StateGraph` (`analyze_weather` → `generate_advisory`) combining deterministic weather categorization with Gemini structured output.
- **Lifespan & Dependency Injection (`app.py`, `deps.py`):** Compiles the LangGraph advisor once at startup via FastAPI `lifespan` and injects shared dependencies with `Depends()`.
- **Custom Exception Handling (`exceptions.py`):** Returns clean JSON error responses for `CityNotFoundError` (`404`) and `ExternalAPIError` (`503`).
- **Middleware:** `CORSMiddleware` and `X-Process-Time` latency header on every response.

## Tech Stack

- **Backend:** FastAPI, Pydantic v2, `httpx`
- **AI Orchestration:** LangGraph, LangChain, Google Gemini (`gemini-3.1-flash-lite`)
- **Testing:** `pytest` + `TestClient`

## Setup & Run

```bash
# 1. Clone the repository and install dependencies
git clone https://github.com/ashishyadav-dev/trip-advisory-api.git
cd trip-advisory-api
pip install -r requirements.txt

# 2. Configure .env (see .env.example)
cp .env.example .env
# Set GEMINI_API_KEY=your_api_key_here

# 3. Run the server
uvicorn app:app --reload
```

## Run Tests

```bash
pytest -v
```
