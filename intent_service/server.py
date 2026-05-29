"""gRPC server entrypoint for the Banking Intent Service."""
from __future__ import annotations

from concurrent import futures

import grpc

import intent_service_pb2
import intent_service_pb2_grpc
from app.core.settings import settings
from app.nodes.intent_node import IntentDetectionNode


class IntentServiceServicer(intent_service_pb2_grpc.IntentServiceServicer):
    """Implementation of the IntentService gRPC contract."""

    def __init__(self) -> None:
        self.node = IntentDetectionNode()

    def IntentRecognizer(self, request, context):  # noqa: N802, ANN001, ANN201
        prediction = self.node.run(request.message)
        return intent_service_pb2.IntentResponse(
            intent=prediction.intent,
            confidence=prediction.confidence,
            reason=prediction.reason,
        )


def serve() -> None:
    """Start the gRPC server."""

    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    intent_service_pb2_grpc.add_IntentServiceServicer_to_server(
        IntentServiceServicer(),
        server,
    )
    server.add_insecure_port(f"[::]:{settings.GRPC_PORT}")
    server.start()
    print(f"Intent Service listening on 0.0.0.0:{settings.GRPC_PORT}", flush=True)
    server.wait_for_termination()


if __name__ == "__main__":
    serve()

