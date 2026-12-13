import logging

from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse

from .config import get_settings
from .db import init_db
from .routers import auth, billing, chat

s = get_settings()
log = logging.getLogger("app")


@asynccontextmanager
async def lifespan(_: FastAPI):
    await init_db(s)
    yield


# In production there is no /docs, /redoc or /openapi.json, and debug is always off.
app = FastAPI(
    lifespan=lifespan, debug=False,
    docs_url=None if s.is_prod else "/docs",
    redoc_url=None if s.is_prod else "/redoc",
    openapi_url=None if s.is_prod else "/openapi.json",
)

WEBHOOK = "/api/billing/webhook"


@app.middleware("http")
async def guard(request: Request, call_next):
    # CSRF defence for cookie auth: state-changing calls must come from our own origin
    # and carry a custom header (which cross-site forms cannot set).
    if request.method in {"POST", "PUT", "PATCH", "DELETE"} and request.url.path != WEBHOOK:
        if request.headers.get("origin") != s.frontend_origin or request.headers.get("x-requested-with") != "fetch":
            return JSONResponse({"detail": "Forbidden"}, status_code=403)
    cl = request.headers.get("content-length", "")
    if cl.isdigit() and int(cl) > 1_000_000:
        return JSONResponse({"detail": "Payload too large"}, status_code=413)
    resp = await call_next(request)
    resp.headers.update({
        "X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY", "Referrer-Policy": "no-referrer",
        "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'", "Cache-Control": "no-store",
    })
    if s.is_prod:
        resp.headers["Strict-Transport-Security"] = "max-age=63072000; includeSubDomains"
    return resp


app.add_middleware(TrustedHostMiddleware, allowed_hosts=s.allowed_hosts)
app.add_middleware(  # added last = outermost, so CORS headers also appear on guard rejections
    CORSMiddleware, allow_origins=[s.frontend_origin], allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE"], allow_headers=["Content-Type", "X-Requested-With"], max_age=600,
)


@app.exception_handler(RequestValidationError)
async def validation_error(_: Request, exc: RequestValidationError):
    # Report which fields failed, never echo the submitted values back.
    return JSONResponse({"detail": "Invalid input", "fields": [".".join(map(str, e["loc"][1:])) for e in exc.errors()]}, status_code=422)


@app.exception_handler(Exception)
async def unhandled(_: Request, exc: Exception):
    log.exception("unhandled error")
    return JSONResponse({"detail": "Internal error"}, status_code=500)


@app.get("/healthz")
async def healthz():
    return {"ok": True}


app.include_router(auth.router)
app.include_router(chat.router)
app.include_router(billing.router)
