"""gRPC client for the standalone Intent Service.

Stubs (intent_service_pb2, intent_service_pb2_grpc) are generated at Docker
build time from intent_service.proto via ``make``.  They live in the
``app/clients/intent_grpc/`` directory which is added to sys.path lazily
inside the class to avoid module-level import errors.
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import TYPE_CHECKING

import grpc

from app.core.settings import settings

# Directory that contains the generated pb2 stubs
_STUB_DIR = Path(__file__).resolve().parent / "intent_grpc"

if TYPE_CHECKING:
    # Only imported by type checkers – avoids module-level E402
    import intent_service_pb2
    import intent_service_pb2_grpc

def _get_stubs():
    """Load gRPC stubs lazily and fix inner import path issues."""
    stub_dir = str(_STUB_DIR)
    if stub_dir not in sys.path:
        sys.path.insert(0, stub_dir)
        
    # Import động sau khi đã chèn stub_dir vào hệ thống path
    import intent_service_pb2
    import intent_service_pb2_grpc
    
    return intent_service_pb2, intent_service_pb2_grpc


class GrpcIntentClient:
    """Small wrapper around the generated IntentService gRPC stub."""

    def __init__(
        self,
        host: str | None = None,
        port: int | None = None,
        timeout: int | None = None,
    ) -> None:
        self.host = host or settings.INTENT_SERVICE_HOST
        self.port = port or settings.INTENT_SERVICE_PORT
        self.timeout = timeout or settings.INTENT_SERVICE_TIMEOUT
        self.target = f"{self.host}:{self.port}"

    def recognize(self, message: str) -> tuple[str, float, str]:
        """Return (intent, confidence, reason) for a customer message."""
        pb2, pb2_grpc = _get_stubs()

        with grpc.insecure_channel(self.target) as channel:
            stub = pb2_grpc.IntentServiceStub(channel)
            response = stub.IntentRecognizer(
                pb2.IntentRequest(message=message),
                timeout=self.timeout,
            )

        return response.intent, float(response.confidence), response.reason
