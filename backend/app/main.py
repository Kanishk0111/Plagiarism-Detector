'''from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os

from config.settings import settings
from config.database import create_tables
from app.api.routes import auth, documents, analysis

# Create FastAPI app
app = FastAPI(
    title="Plagiarism Detection System",
    description="Advanced plagiarism detection with similarity analysis",
    version="1.0.0"
)

# Add psql -U $(whoami)
RS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create upload directory if it doesn't exist
os.makedirs(settings.UPLOAD_DIRECTORY, exist_ok=True)
os.makedirs(settings.CORPUS_DIRECTORY, exist_ok=True)

# Mount static files
app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIRECTORY), name="uploads")

# Include API routes
app.include_router(auth.router, prefix="/api/auth", tags=["Authentication"])
app.include_router(documents.router, prefix="/api/documents", tags=["Documents"])
app.include_router(analysis.router, prefix="/api/analysis", tags=["Analysis"])

@app.on_event("startup")
async def startup_event():
    """Initialize database tables on startup"""
    create_tables()

@app.get("/")
async def root():
    return {
        "message": "Plagiarism Detection System API",
        "version": "1.0.0",
        "status": "running"
    }

@app.get("/health")
async def health_check():
    return {"status": "healthy"}'''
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
from app.api.v1.endpoints.corpus import router as corpus_router
from app.api.v1.api import api_router
from app.core.config import settings
from app.utils.nltk_setup import ensure_nltk_data
ensure_nltk_data()

#from app.database import init_db
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan events for startup and shutdown"""
    # Startup
    logger.info("Starting up application...")
    # init_db()
    logger.info("Database initialized successfully")
    yield
    # Shutdown
    logger.info("Shutting down application...")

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

# ===============================
# MIDDLEWARE CONFIGURATION
# ===============================

# CORS Middleware - Allow frontend to access API
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# GZip Middleware - Compress responses
app.add_middleware(GZipMiddleware, minimum_size=1000)

# Trusted Host Middleware - Security
if settings.ENVIRONMENT == "production":
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=settings.ALLOWED_HOSTS
    )

# Custom Request Logging Middleware
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log all incoming requests"""
    start_time = time.time()
    
    # Log request
    logger.info(f"Request: {request.method} {request.url.path}")
    
    # Process request
    response = await call_next(request)
    
    # Calculate processing time
    process_time = time.time() - start_time
    response.headers["X-Process-Time"] = str(process_time)
    
    # Log response
    logger.info(f"Response: {response.status_code} - {process_time:.4f}s")
    
    return response

# Rate Limiting Middleware (Simple version)
@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    """Simple rate limiting middleware"""
    # In production, use Redis-based rate limiting
    # For now, just pass through
    response = await call_next(request)
    return response

# ===============================
# EXCEPTION HANDLERS
# ===============================

@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    """Handle HTTP exceptions"""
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
    """Handle validation errors safely (avoid ValueError / FormData serialization issues)"""

    # Convert all unserializable values (ValueError, FormData, etc.) to strings
    def make_json_safe(obj):
        try:
            json.dumps(obj)
            return obj
        except (TypeError, ValueError):
            return str(obj)

    safe_errors = []
    for err in exc.errors():
        safe_err = {k: make_json_safe(v) for k, v in err.items()}
        safe_errors.append(safe_err)

    safe_body = make_json_safe(getattr(exc, "body", None))
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Handle validation errors"""
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "detail": exc.errors(),
            "body": exc.body,
            "message": "Validation error"
        }
    )

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    # Safely stringify any ValueError or complex objects inside the validation errors
    processed_errors = []
    for err in exc.errors():
        e = err.copy()
        if "ctx" in e and isinstance(e["ctx"], dict):
            for k, v in e["ctx"].items():
                e["ctx"][k] = str(v)
        processed_errors.append(e)

    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "detail": processed_errors,  # or safe_errors, depending on your logic
            "body": getattr(exc, "body", None),  # or safe_body
            "message": "Validation error",
            "path": str(request.url)
        }
    )

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Handle all uncaught exceptions"""
    # Log the full traceback for debugging
    logger.error(f"❌ Unhandled exception: {exc}", exc_info=True)
    print("❌ Unhandled Exception:", repr(exc))
    traceback.print_exc()

    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "detail": "Internal server error",
            "message": str(exc),  # shows real message (safe for dev)
            "path": str(request.url)
        }
    )
'''
@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    #"""Handle all other exceptions"""
    #logger.error(f"Unhandled exception: {exc}", exc_info=True)
    #return JSONResponse(
    #    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
    #    content={
    #        "detail": "Internal server error",
    #        "message": str(exc) if settings.ENVIRONMENT == "development" else "An error occurred"
    #    }
    #)
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    try:
        message = str(exc)
    except Exception:
        message = "Unknown error"

    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "detail": "Internal server error",
            "message": message
        }
    )
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={
            "detail": "Internal server error",
            "message": str(exc),
            "path": str(request.url)
        }
    )'''



# ===============================
# ROUTES
# ===============================

# Include API router
app.include_router(api_router, prefix=settings.API_V1_STR)

# Health check endpoint
@app.get("/health", tags=["Health"])
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "version": "1.0.0",
        "service": "Plagiarism Detection API"
    }

# Root endpoint
@app.get("/", tags=["Root"])
async def root():
    """Root endpoint"""
    return {
        "message": "Welcome to Plagiarism Detection API",
        "docs": "/docs",
        "health": "/health"
    }

