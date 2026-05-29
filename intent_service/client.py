"""Small CLI client for manually testing the gRPC Intent Service."""
from __future__ import annotations

import argparse

import grpc

import intent_service_pb2
import intent_service_pb2_grpc


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("message", nargs="?", default="I lost my credit card")
    parser.add_argument("--target", default="localhost:50051")
    args = parser.parse_args()

    with grpc.insecure_channel(args.target) as channel:
        stub = intent_service_pb2_grpc.IntentServiceStub(channel)
        response = stub.IntentRecognizer(intent_service_pb2.IntentRequest(message=args.message))

    print(
        {
            "intent": response.intent,
            "confidence": response.confidence,
            "reason": response.reason,
        }
    )


if __name__ == "__main__":
    main()

