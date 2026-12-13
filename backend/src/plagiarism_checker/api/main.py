"""Run with uvicorn plagiarism_checker.api.main:app --app-dir backend/src --workers 1."""

import logging
from contextlib import asynccontextmanager

import psycopg
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from plagiarism_checker.core.config import (
    allowed_cors_origins, app_name, auth_settings, env_bool, env_choice, environment, secret_key,
)
from plagiarism_checker.db import database
from plagiarism_checker.repositories import reference_repository, user_repository
from plagiarism_checker.services import reference_service, user_service
from plagiarism_checker.services.check_service import CheckResultPersistenceError
from plagiarism_checker.services.resources import get_resources, invalidate_resources
from plagiarism_checker.matching.semantic_matching import SemanticModelLoadError
from plagiarism_checker.matching.profiles import IndexUnavailable, enabled
from . import admin, auth, checks, warehouse


logger = logging.getLogger("uvicorn.error.plagiarism_checker")


@asynccontextmanager
async def lifespan(app):
    mode = environment()
    debug = env_bool("PLAGIARISM_DEBUG", False)
    level = env_choice("PLAGIARISM_LOG_LEVEL", "info", ("debug", "info", "warning", "error", "critical"))
    logger.setLevel("DEBUG" if debug and mode == "development" and level == "info" else level.upper())
    auth_settings()
    secret_key()
    database.verify_database()
    logger.debug("Đã xác minh kết nối và schema PostgreSQL.")
    logger.info("%s đã khởi động ở môi trường %s.", app.title, mode)
    enabled()  # Validate the configured profile before accepting requests.
    # Browser sessions and the published snapshot are process-local. Only one
    # API process may own this database, including during a profile switch.
    with database.get_connection() as owner:
        owner.autocommit = True
        if not owner.execute("SELECT pg_try_advisory_lock(381731025)").fetchone()[0]:
            raise RuntimeError("Đã có API sử dụng kho này. Hãy chạy một worker.")
        invalidate_resources()
        try:
            if enabled():
                get_resources()
            yield
        finally:
            invalidate_resources()


app = FastAPI(title=app_name(), version="1.0", lifespan=lifespan)
allowed_origins = allowed_cors_origins()
if environment() == "production":
    import os
    from starlette.middleware.trustedhost import TrustedHostMiddleware

    host = os.environ["PUBLIC_HOST"]
    if not host or "*" in host or allowed_origins != [f"https://{host}"]:
        raise RuntimeError("Production requires one trusted HTTPS host.")
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=[host, "127.0.0.1"], www_redirect=False)

app.add_middleware(CORSMiddleware, allow_origins=allowed_origins,
                   allow_credentials=True, allow_methods=["GET", "POST", "PATCH", "DELETE"],
                   allow_headers=["Content-Type"], expose_headers=["Content-Disposition"])


@app.middleware("http")
async def check_browser_origin(request: Request, call_next):
    # Browsers can send simple multipart POSTs without a CORS preflight.
    origin = request.headers.get("origin")
    if request.method in {"POST", "PATCH", "DELETE"} and origin:
        same_origin = f"{request.url.scheme}://{request.url.netloc}"
        if origin not in allowed_origins and (environment() == "production" or origin != same_origin):
            return JSONResponse({"detail": "Nguồn yêu cầu không được phép."}, status_code=403)
    return await call_next(request)


def error_handler(status, message=None):
    async def handler(request, exc):
        return JSONResponse({"detail": message or str(exc)}, status_code=status)
    return handler


for error, status in (
    (user_service.UserInputError, 422),
    (user_repository.UserRepositoryError, 409),
    (reference_repository.ReferenceDocumentNotFound, 404),
    (reference_repository.ReferenceDocumentConflict, 409),
    (reference_repository.ReferenceDocumentStateError, 409),
    (reference_service.ReferenceServiceError, 422),
    (PermissionError, 403),
    (CheckResultPersistenceError, 500),
):
    app.add_exception_handler(error, error_handler(status))

app.add_exception_handler(IndexUnavailable, error_handler(503, "Mô hình E5 hoặc chỉ mục chưa sẵn sàng."))
app.add_exception_handler(SemanticModelLoadError, error_handler(503, "Chưa thể khởi tạo mô hình ngữ nghĩa."))
app.add_exception_handler(psycopg.OperationalError, error_handler(503, "Chưa thể truy cập cơ sở dữ liệu."))


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, error: RequestValidationError):
    # Exclude submitted passwords, document content and raw file bytes from diagnostics.
    detail = [{k: item[k] for k in ("loc", "msg", "type")} for item in error.errors()]
    return JSONResponse({"detail": detail}, status_code=422)


@app.get("/api/health")
def health():
    database.verify_database()
    if enabled():
        get_resources()
    return {"status": "ok"}


for router in (auth.router, checks.router, admin.router, warehouse.router):
    app.include_router(router, prefix="/api")
