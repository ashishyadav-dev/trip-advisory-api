import time
from contextlib import asynccontextmanager
from typing import Annotated

import httpx
from fastapi import FastAPI, Request, status, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

try:
    from . import deps
    from .weather_service import aget_weather_data
    from .ai_advisor import build_advisor_graph
    from .exceptions import TripAPIException
except ImportError:
    import deps
    from weather_service import aget_weather_data
    from ai_advisor import build_advisor_graph
    from exceptions import TripAPIException

@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.advisor = build_advisor_graph()
    yield
    app.state.advisor = None


# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------
app = FastAPI(
    title="Smart AI Weather & Travel Advisory API",
    description="FastAPI + Open-Meteo + LangGraph + Gemini AI — trip advisory in one call.",
    version="1.0.0",
    lifespan=lifespan,
)

# ---------------------------------------------------------------------------
# CORS middleware
# ---------------------------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Request-timing middleware
# ---------------------------------------------------------------------------
@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    elapsed = time.perf_counter() - start
    response.headers["X-Process-Time"] = f"{elapsed:.4f}s"
    return response


# ---------------------------------------------------------------------------
# Global exception handler for our custom errors
# ---------------------------------------------------------------------------
@app.exception_handler(TripAPIException)
async def trip_exception_handler(request: Request, exc: TripAPIException):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "error_code": exc.error_code,
            "message": exc.message,
            "path": str(request.url.path),
        },
    )


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------
class TravelRequest(BaseModel):
    city: Annotated[str, Field(..., min_length=2, description="City name where to travel", examples=["Manali"])]
    days: Annotated[int, Field(..., ge=1, le=15, description="Number of days of trip (1–15)", examples=[5])]


class TravelResponse(BaseModel):
    city: Annotated[str, Field(..., description="City name")]
    days: Annotated[int, Field(..., description="Number of days")]
    temperature: Annotated[float, Field(..., description="Current temperature in °C")]
    windspeed: Annotated[float, Field(..., description="Current wind speed in km/h")]
    weather_condition: Annotated[str, Field(..., description="Analyzed weather condition")]
    packing_list: Annotated[list[str], Field(..., description="AI-recommended packing items")]
    message: Annotated[str, Field(..., description="AI-generated travel & safety advisory")]


# ---------------------------------------------------------------------------
# Endpoint
# ---------------------------------------------------------------------------
@app.post("/advisory", response_model=TravelResponse, status_code=status.HTTP_200_OK)
async def get_travel_advisory(
    data: TravelRequest,
    client: Annotated[httpx.AsyncClient, Depends(deps.get_http_client)],
    advisor: Annotated[object, Depends(deps.get_advisor_graph)],
):
    # 1. Live weather (raises CityNotFoundError / ExternalAPIError on failure)
    weather_data = await aget_weather_data(data.city, client)

    # 2. LangGraph AI workflow: analyze_weather → generate_advisory
    ai_result = await advisor.ainvoke({
        "city": data.city,
        "days": data.days,
        "temperature": weather_data["temperature"],
        "windspeed": weather_data["windspeed"],
    })

    # 3. Structured response
    return TravelResponse(
        city=data.city,
        days=data.days,
        temperature=weather_data["temperature"],
        windspeed=weather_data["windspeed"],
        weather_condition=ai_result["weather_condition"],
        packing_list=ai_result["packing_list"],
        message=ai_result["advisory_message"],
    )
