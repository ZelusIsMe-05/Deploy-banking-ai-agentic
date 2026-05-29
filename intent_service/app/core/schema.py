"""app/core/schema.py – Pydantic schemas for the gRPC Intent Service.

These are intentionally minimal: the intent service only needs an internal
dataclass (IntentPrediction) for passing data between its own nodes.
The gRPC contract (IntentRequest / IntentResponse) is defined in
intent_service.proto and compiled into intent_service_pb2.py.
"""
# No additional Pydantic schemas are required for the intent service.
# The service's single node (IntentDetectionNode) uses the
# IntentPrediction dataclass defined in app/nodes/intent_node.py.
