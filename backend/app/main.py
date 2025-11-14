import time
import logging
import traceback
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
import time
import logging
import traceback
import json
from fastapi.security import OAuth2PasswordBearer
from contextlib import asynccontextmanager
from app.api.v1.endpoints.auth import router as auth_router

# CONFIG
from app.core.config import settings
from app.utils.nltk_setup import ensure_nltk_data
ensure_nltk_data()

#from app.database import init_db
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


# ======================================================
# LIFESPAN EVENTS
# ======================================================
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🚀 Application starting...")
    logger.info("✔ Backend ready.")
    yield
    logger.info("🛑 Application shutting down...")


app = FastAPI(
    title=settings.PROJECT_NAME,
    description="Advanced Plagiarism Detection System API",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
    swagger_ui_parameters={"persistAuthorization": True}
)
def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema

    openapi_schema = app.openapi()
    openapi_schema["components"]["securitySchemes"] = {
        "BearerAuth": {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT"
        }
    }
    openapi_schema["security"] = [{"BearerAuth": []}]
    app.openapi_schema = openapi_schema
    return app.openapi_schema

app.openapi = custom_openapi


app.include_router(auth_router, prefix="/api/v1")
#app.include_router(corpus_router, prefix="/api/v1/corpus", tags=["corpus"])
# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# Create FastAPI application
app = FastAPI(
    title=settings.PROJECT_NAME,
    description="Advanced Plagiarism Detection System API",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
    swagger_ui_parameters={"persistAuthorization": True}

)


# ======================================================
# MIDDLEWARE
# ======================================================

# CORS → Allow frontend requests
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,       # ["http://localhost:3000"]
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# GZIP → Compress large JSON results
app.add_middleware(GZipMiddleware, minimum_size=1000)

# Production security
if settings.ENVIRONMENT == "production":
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=settings.ALLOWED_HOSTS
    )


# ------------------------------------------------------
# Logging Middleware
# ------------------------------------------------------
@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_time = time.time()
    logger.info(f"➡️  {request.method} {request.url.path}")

    response = await call_next(request)
    duration = time.time() - start_time

    logger.info(f"⬅️  {response.status_code} ({duration:.4f}s)")
    response.headers["X-Process-Time"] = str(duration)
    return response


# ======================================================
# EXCEPTION HANDLERS
# ======================================================

@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "detail": exc.detail,
            "status_code": exc.status_code,
            "path": str(request.url)
        }
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Clean validation errors so they serialize correctly"""
    safe_errors = []

    for err in exc.errors():
        safe_error = {k: str(v) for k, v in err.items()}
        safe_errors.append(safe_error)

    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "detail": safe_errors,
            "message": "Validation error",
            "path": str(request.url)
        }
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Handle all unexpected exceptions"""
    logger.error(f"❌ Unhandled exception: {exc}", exc_info=True)

    return JSONResponse(
        status_code=500,
        content={
            "detail": "Internal server error",
            "message": str(exc),
            "path": str(request.url)
        }
    )


# ======================================================
# ROUTES
# ======================================================

# Auth router (login/register)
app.include_router(auth_router, prefix="/api/v1", tags=["Authentication"])

# All API routes (documents, analysis, corpus, etc.)
app.include_router(api_router, prefix=settings.API_V1_STR)

# Health check
@app.get("/health", tags=["Health"])
async def health_check():
    return {
        "status": "healthy",
        "version": "1.0.0",
        "service": "Plagiarism Detection API"
    }

# Root
@app.get("/", tags=["Root"])
async def root():
    return {
        "message": "Welcome to Plagiarism Detection API",
        "docs": "/docs",
        "health": "/health"
    }
