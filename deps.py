import httpx
from fastapi import Request, status

try:
    from .exceptions import TripAPIException
except ImportError:
    from exceptions import TripAPIException


async def get_http_client():
    """Yield a shared async HTTP client for the lifetime of one request."""
    async with httpx.AsyncClient(timeout=15.0) as client:
        yield client


def get_advisor_graph(request: Request):
    """Return the compiled LangGraph advisor stored in app.state (set by lifespan)."""
    advisor = getattr(request.app.state, "advisor", None)
    if advisor is None:
        raise TripAPIException(
            message="AI advisor is not available. Please try again later.",
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            error_code="ADVISOR_NOT_READY",
        )
    return advisor
