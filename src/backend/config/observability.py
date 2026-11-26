"""Minimal request telemetry with a safe correlation identifier."""

import json
import logging
import time
import uuid
import hashlib


request_logger = logging.getLogger("ticketera.requests")


class RequestCorrelationMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        supplied = request.headers.get("X-Request-ID", "")
        try:
            request_id = str(uuid.UUID(supplied))
        except (ValueError, TypeError, AttributeError):
            request_id = str(uuid.uuid4())
        request.request_id = request_id
        started = time.monotonic()
        try:
            response = self.get_response(request)
        except Exception as error:
            self._log(request, request_id, started, 500, type(error).__name__)
            raise
        response["X-Request-ID"] = request_id
        self._log(request, request_id, started, response.status_code)
        return response

    @staticmethod
    def _log(request, request_id, started, status, error_type=None):
        match = getattr(request, "resolver_match", None)
        route = match.route if match is not None else "<unmatched>"
        event = {
            "event": "http_request", "request_id": request_id,
            "method": request.method, "route": route, "status": status,
            "duration_ms": round((time.monotonic() - started) * 1000),
        }
        if match is not None:
            identifiers = {}
            for key in ("order_pk", "event_pk", "performance_pk", "venue_pk"):
                value = match.kwargs.get(key)
                if isinstance(value, uuid.UUID):
                    identifiers[key] = str(value)
            if identifiers:
                event["resource_ids"] = identifiers
            if route == "api/v1/public/payments/mercadopago/webhook/":
                provider_id = request.GET.get("data.id", "")
                if provider_id and len(provider_id) <= 128:
                    event["provider_order_hash"] = hashlib.sha256(provider_id.encode()).hexdigest()[:16]
        if error_type:
            event["error_type"] = error_type
        request_logger.info(json.dumps(event, separators=(",", ":")))
