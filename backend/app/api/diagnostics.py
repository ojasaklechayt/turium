import json
import logging
from time import perf_counter
from uuid import uuid4

from fastapi import Request
from fastapi.responses import JSONResponse

logger = logging.getLogger("uvicorn.error.api")


async def log_request(request: Request, call_next):
    request.state.request_id = uuid4().hex
    started = perf_counter()
    error_type = None
    try:
        response = await call_next(request)
    except Exception as exc:
        error_type = type(exc).__name__
        response = JSONResponse(
            status_code=500,
            content={"detail": "The server could not complete the request."},
        )

    response.headers["X-Request-ID"] = request.state.request_id
    event = {
        "event": "http_request",
        "request_id": request.state.request_id,
        "method": request.method,
        "route": getattr(request.scope.get("route"), "path", None),
        "status": response.status_code,
        "duration_ms": round((perf_counter() - started) * 1000, 1),
    }
    if error_type:
        event["error_type"] = error_type
    logger.log(logging.ERROR if response.status_code >= 500 else logging.INFO, "%s", json.dumps(event))
    return response
