from fastapi import status


class TripAPIException(Exception):
    """Base exception for all Trip Advisory API errors."""

    def __init__(
        self,
        message: str,
        status_code: int = status.HTTP_400_BAD_REQUEST,
        error_code: str = "BAD_REQUEST",
    ):
        self.message = message
        self.status_code = status_code
        self.error_code = error_code
        super().__init__(self.message)


class CityNotFoundError(TripAPIException):
    """Raised when geocoding API cannot find the requested city."""

    def __init__(self, city: str):
        super().__init__(
            message=f"City '{city}' not found. Please check the city name and try again.",
            status_code=status.HTTP_404_NOT_FOUND,
            error_code="CITY_NOT_FOUND",
        )


class ExternalAPIError(TripAPIException):
    """Raised when an upstream weather/geocoding service is unavailable."""

    def __init__(self, message: str = "External weather service is currently unavailable. Please try again later."):
        super().__init__(
            message=message,
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            error_code="EXTERNAL_SERVICE_ERROR",
        )
