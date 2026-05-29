"""app/core/settings.py – Environment configuration for the gRPC Intent Service."""
from __future__ import annotations

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Environment-based configuration for the intent microservice.

    Key settings
    ------------
    INTENT_API_URL
        When set, the intent_node will forward inference calls to the
        Colab gRPC server via this address (``host:port``).
        Example: ``scdph-35-252-71-38.run.pinggy-free.link:12345``

        Leave empty to fall back to keyword-rule matching.

    GRPC_PORT
        Port on which *this* service listens for incoming gRPC calls
        from the backend container.
    """

    # Address of the remote Colab gRPC inference server (host:port).
    # Set to an empty string to disable and use keyword-rule fallback.
    INTENT_API_URL: str = ""
    INTENT_API_TIMEOUT: int = 20
    INTENT_CONFIDENCE_THRESHOLD: float = 0.30

    # Port this service binds to inside Docker
    GRPC_PORT: int = 50051

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


settings = Settings()
