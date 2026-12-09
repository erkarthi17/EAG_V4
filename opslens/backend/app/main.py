import logging
import time
import uuid

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.investigations import router as investigations_router
from app.config import get_settings
from app.request_id import request_id_var

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("opslens.access")

app = FastAPI(title="OpsLens API", version="0.1.0")

# Only Chrome extension pages and localhost may call the API from a browser.
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"^(chrome-extension://[a-p]{32}|http://(localhost|127\.0\.0\.1)(:\d+)?)$",
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
    expose_headers=["X-Request-ID"],
)


@app.middleware("http")
async def limit_body_size(request: Request, call_next):
    length = request.headers.get("content-length")
    if length and length.isdigit() and int(length) > get_settings().max_body_bytes:
        return JSONResponse(
            status_code=413,
            content={"error": "payload_too_large", "message": "Request body is too large.", "retryable": False},
        )
    return await call_next(request)


@app.middleware("http")
async def add_request_id(request: Request, call_next):
    rid = uuid.uuid4().hex[:12]
    request_id_var.set(rid)
    start = time.perf_counter()
    response = await call_next(request)
    response.headers["X-Request-ID"] = rid
    # Metadata only: no body, query or incident text is logged.
    logger.info(
        "request_id=%s %s %s -> %s (%.0f ms)",
        rid, request.method, request.url.path, response.status_code, (time.perf_counter() - start) * 1000,
    )
    return response


@app.get("/health")
def health():
    return {"status": "ok"}


app.include_router(investigations_router)
