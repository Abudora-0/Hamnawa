import asyncio
import logging
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from .config import Settings
from .database import create_session_factory, dispose
from .repository import cleanup_expired
from .routes import documents, speech

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("hamnawa")

CLEANUP_INTERVAL_SECONDS = 3600
# Room for the multipart boundary and the form fields around the file.
MULTIPART_OVERHEAD_BYTES = 64 * 1024


class BodyTooLarge(BaseException):
    """A BaseException, so FastAPI's form parser does not turn it into a 400."""


class UploadLimitMiddleware:
    """Reject uploads over the limit early instead of reading them to the end."""

    def __init__(self, app, max_bytes: int):
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] != "POST" or scope["path"] != "/documents":
            await self.app(scope, receive, send)
            return

        headers = dict(scope["headers"])
        content_length = headers.get(b"content-length", b"")
        if content_length.isdigit() and int(content_length) > self.max_bytes:
            response = _too_large_response(self.max_bytes)
            await response(scope, receive, send)
            return

        received = 0

        async def limited_receive():
            nonlocal received
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > self.max_bytes:
                    raise BodyTooLarge()
            return message

        response_started = False

        async def tracking_send(message):
            nonlocal response_started
            response_started = response_started or message["type"] == "http.response.start"
            await send(message)

        try:
            await self.app(scope, limited_receive, tracking_send)
        except BodyTooLarge:
            if not response_started:
                await _too_large_response(self.max_bytes)(scope, receive, send)


def _too_large_response(max_bytes: int) -> JSONResponse:
    megabytes = (max_bytes - MULTIPART_OVERHEAD_BYTES) // (1024 * 1024)
    return JSONResponse({"detail": f"The file must be {megabytes} MB or smaller."}, status_code=413)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    max_body = settings.max_upload_bytes + MULTIPART_OVERHEAD_BYTES

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.session_factory = create_session_factory(settings.database_url)
        settings.upload_dir.mkdir(parents=True, exist_ok=True)
        task = asyncio.create_task(_cleanup_forever(app))
        try:
            yield
        finally:
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task
            dispose(app.state.session_factory)

    app = FastAPI(title="Hamnawa API", version="2.0.0", lifespan=lifespan)
    app.state.settings = settings

    app.add_middleware(UploadLimitMiddleware, max_bytes=max_body)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.origins,
        allow_methods=["GET", "POST", "DELETE"],
        allow_headers=["Content-Type"],
    )

    @app.exception_handler(StarletteHTTPException)
    async def http_error(_request: Request, error: StarletteHTTPException):
        detail = error.detail if isinstance(error.detail, str) else "Something went wrong."
        return JSONResponse({"detail": detail}, status_code=error.status_code)

    @app.exception_handler(RequestValidationError)
    async def validation_error(_request: Request, _error: RequestValidationError):
        return JSONResponse({"detail": "The request was not valid."}, status_code=422)

    @app.exception_handler(Exception)
    async def unexpected_error(_request: Request, error: Exception):
        logger.error("Unexpected error: %s", type(error).__name__)
        return JSONResponse({"detail": "Something went wrong. Please try again."}, status_code=500)

    @app.get("/health")
    def health():
        return {"status": "ok"}

    app.include_router(documents.router)
    app.include_router(speech.router)
    return app


async def _cleanup_forever(app: FastAPI) -> None:
    settings: Settings = app.state.settings
    while True:
        try:
            await asyncio.to_thread(
                cleanup_expired,
                app.state.session_factory,
                settings.upload_dir,
                settings.speech_cache_dir,
                settings.retention_hours,
            )
        except Exception:
            logger.exception("Cleanup failed")
        await asyncio.sleep(CLEANUP_INTERVAL_SECONDS)


app = create_app()
