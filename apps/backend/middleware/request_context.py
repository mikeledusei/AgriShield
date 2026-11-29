"""Per-request correlation id, access logging and unhandled-error reporting."""
import logging
import re
import time
import uuid

from services.logging_service import request_id_var
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

logger = logging.getLogger("agrishield.access")
HEADER = "X-Request-ID"
_SAFE_ID_RE = re.compile(r"[^A-Za-z0-9._-]")


class RequestContextMiddleware(BaseHTTPMiddleware):
    """Bind an id to every request and emit one structured access line.

    An inbound ``X-Request-ID`` is preserved so a proxy or client can correlate,
    but it is sanitized and truncated so user input cannot forge log lines or
    inject response headers.
    """

    async def dispatch(self, request: Request, call_next):
        raw_incoming = (request.headers.get(HEADER) or "").strip()
        incoming = _SAFE_ID_RE.sub("", raw_incoming)[:64]
        request_id = incoming or uuid.uuid4().hex[:16]
        token = request_id_var.set(request_id)
        started = time.perf_counter()
        try:
            response = await call_next(request)
        except Exception:
            duration_ms = (time.perf_counter() - started) * 1000
            logger.exception(
                "%s %s -> 500 (%.1f ms) unhandled error",
                request.method, request.url.path, duration_ms,
            )
            raise
        finally:
            request_id_var.reset(token)

        duration_ms = (time.perf_counter() - started) * 1000
        log = logger.warning if response.status_code >= 500 else logger.info
        log(
            "%s %s -> %s (%.1f ms) request_id=%s",
            request.method, request.url.path, response.status_code, duration_ms, request_id,
        )
        response.headers[HEADER] = request_id
        return response
