import logging
import time
import uuid

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

logger = logging.getLogger("careerprep.middleware")


class RequestLoggingMiddleware(BaseHTTPMiddleware):

    async def dispatch(self, request: Request, call_next):

        request_id = str(uuid.uuid4())
        request.state.request_id = request_id

        start_time = time.perf_counter()

        try:
            response = await call_next(request)

            duration = round(
                (time.perf_counter() - start_time) * 1000, 2
            )

            logger.info(
                "Request completed | ID=%s | Method=%s | Path=%s | Status=%s | Time=%sms",
                request_id,
                request.method,
                request.url.path,
                response.status_code,
                duration
            )

            response.headers["X-Request-ID"] = request_id

            return response

        except Exception:
            logger.exception(
                "Request failed | ID=%s | Path=%s",
                request_id,
                request.url.path
            )
            raise
