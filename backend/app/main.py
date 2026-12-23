from __future__ import annotations

import logging
import mimetypes
import os
import uuid

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from .api.routes import router
from .config import ROOT, get_settings
from .db import session_factory
from .services.core import AppError, trace_id

log = logging.getLogger("capitalflow")
CSP = "default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"

# Một số máy Windows khai .js là text/plain, trình duyệt sẽ từ chối chạy module.
mimetypes.add_type("text/javascript", ".js")

app = FastAPI(title="CapitalFlow AI", version="1.0.0", docs_url=None, redoc_url=None)


def _error(status: int, code: str, message: str, extra: dict | None = None) -> JSONResponse:
    return JSONResponse({"error": {"code": code, "message": message, "trace_id": trace_id.get(), **(extra or {})}}, status_code=status)


@app.middleware("http")
async def context(request: Request, call_next):
    token = trace_id.set(str(uuid.uuid4()))
    try:
        try:
            response = await call_next(request)
        except Exception:
            # Chỉ ghi mã truy vết và loại lỗi; không ghi nội dung yêu cầu.
            log.exception("Lỗi máy chủ trace_id=%s %s", trace_id.get(), request.url.path)
            response = _error(500, "SERVER_ERROR", "Hệ thống gặp lỗi. Gửi mã truy vết cho quản trị viên")
        response.headers["X-Trace-Id"] = trace_id.get()
    finally:
        trace_id.reset(token)
    response.headers.update({"Content-Security-Policy": CSP, "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer", "X-Frame-Options": "DENY",
                             "Permissions-Policy": "camera=(), microphone=(), geolocation=(), payment=()", "Cross-Origin-Opener-Policy": "same-origin"})
    if get_settings().secure_cookies:
        # Chỉ gửi HSTS khi đã chạy sau HTTPS; gửi trên http sẽ khóa trình duyệt vào https chưa có
        response.headers["Strict-Transport-Security"] = "max-age=31536000" + ("; includeSubDomains" if get_settings().hsts_subdomains else "")
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    else:
        response.headers["Cache-Control"] = "no-cache"
    return response


@app.exception_handler(AppError)
async def app_error(_: Request, exc: AppError):
    return _error(exc.status, exc.code, exc.message, exc.extra)


@app.exception_handler(RequestValidationError)
async def invalid(_: Request, exc: RequestValidationError):
    # Không trả lại giá trị đã nhập vì có thể là mật khẩu.
    fields = [{"field": ".".join(str(x) for x in e["loc"][1:]), "problem": e["type"]} for e in exc.errors()]
    return _error(422, "INVALID_INPUT", "Dữ liệu gửi lên chưa hợp lệ", {"fields": fields})


@app.get("/api/v1/health")
def health() -> dict:
    with session_factory()() as db:
        db.execute(text("SELECT 1"))
    return {"status": "ok", "app": "capitalflow-ai", "pid": os.getpid()}


app.include_router(router)
app.mount("/", StaticFiles(directory=ROOT / "frontend", html=True), name="frontend")
