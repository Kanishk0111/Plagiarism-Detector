import time
import logging
from contextlib import asynccontextmanager
from starlette.responses import Response
import app.models
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from fastapi.openapi.utils import get_openapi
from fastapi.security import OAuth2PasswordBearer

# ==========================
# INTERNAL IMPORTS
# ==========================
from app.core.config import settings
from app.utils.nltk_setup import ensure_nltk_data
from app.api.v1.endpoints.auth import router as auth_router
from app.api.v1.api import api_router
from app.api.v1.endpoints.batch_analysis import router as batch_router

# Make sure NLTK data exists
ensure_nltk_data()

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/v1/auth/login")


# ======================================================
# LIFESPAN EVENTS
# ======================================================
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🚀 Backend starting...")
    yield
    logger.info("🛑 Backend shutting down...")


# ======================================================
# FASTAPI APP
# ======================================================
app = FastAPI(
    title=settings.PROJECT_NAME,
    description="Advanced Plagiarism Detection System API",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    swagger_ui_parameters={"persistAuthorization": True}
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:3001",
        "http://127.0.0.1:3001",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
# ======================================================
# FIXED CUSTOM OPENAPI (Swagger login works!)
# ======================================================
def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema

    openapi_schema = get_openapi(
        title=settings.PROJECT_NAME,
        version="1.0.0",
        description="Advanced Plagiarism Detection API",
        routes=app.routes,
    )

    # Correct OAuth2 password flow for Swagger
    openapi_schema["components"]["securitySchemes"] = {
        "OAuth2PasswordBearer": {
            "type": "oauth2",
            "flows": {
                "password": {
                    "tokenUrl": "api/v1/auth/login",
                    "scopes": {}
                }
            }
        }
    }

    openapi_schema["security"] = [{"OAuth2PasswordBearer": []}]

    app.openapi_schema = openapi_schema
    return app.openapi_schema


app.openapi = custom_openapi


# ======================================================
# MIDDLEWARE
# ======================================================


app.add_middleware(GZipMiddleware, minimum_size=1000)

#if settings.ENVIRONMENT == "production":
 #   app.add_middleware(
  #      TrustedHostMiddleware,
   #     allowed_hosts=settings.ALLOWED_HOSTS
   # )


# ======================================================
# LOGGING MIDDLEWARE
# ======================================================
#@app.middleware("http")
#async def log_requests(request: Request, call_next):
    # ⭐ Fix: Allow OPTIONS without further processing
#    if request.method == "OPTIONS":
#        return Response(status_code=200)

#    start = time.time()
#    logger.info(f" {request.method} {request.url.path}")
#
#    response = await call_next(request)
#
#    process_time = time.time() - start
#    logger.info(f" {response.status_code} ({process_time:.4f}s)")
#    response.headers["X-Process-Time"] = str(process_time)

#    return response



# ======================================================
# ERROR HANDLERS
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
    safe_errors = [{k: str(v) for k, v in err.items()} for err in exc.errors()]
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
    logger.error(f"❌ Unhandled Exception: {exc}", exc_info=True)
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
app.include_router(auth_router, prefix="/api/v1", tags=["Authentication"])
app.include_router(api_router, prefix=settings.API_V1_STR)
app.include_router(batch_router, prefix="/api/v1/batch", tags=["Batch Analysis"])  # ✅ ADD THIS

@app.get("/health", tags=["Health"])
async def health_check():
    return {"status": "healthy", "version": "1.0.0"}


@app.get("/", tags=["Root"])
async def root():
    return {
        "message": "Welcome to Plagiarism Detection API",
        "docs": "/docs",
        "health": "/health"
    }
