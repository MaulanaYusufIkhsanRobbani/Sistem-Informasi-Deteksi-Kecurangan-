"""Main FastAPI application"""
import logging
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
from fastapi.openapi.utils import get_openapi

from .config import settings
from .api.customers import router as customers_router
# from .api.employee import router as employee_router
from .api.gemini import router as gemini_router
from .api.user_mngt import router as user_mngt_router
# from .api.minio import router as minio_router
from .api.chat import router as chat_router


# konfigurasi logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    # Startup
    logger.info("🚀 Starting Suspicious Customer Analysis API")
    yield
    # Shutdown
    logger.info("🛑 Shutting down Suspicious Customer Analysis API")


# Bangun FastAPI app
app = FastAPI(
    title=settings.app_name,
    version=settings.version,
    description="API for analyzing suspicious customers from BigQuery data",
    lifespan=lifespan
)

# Tambah CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure this properly for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(customers_router)
# app.include_router(employee_router)
app.include_router(gemini_router)
app.include_router(user_mngt_router)
# app.include_router(minio_router)
app.include_router(chat_router)


def _is_security_exempt(operation):
    if not isinstance(operation, dict) or "operationId" not in operation:
        return True
    operation_id = operation.get("operationId", "").lower()
    if "login" in operation_id:
        return True
    if any(exempt in operation_id for exempt in ["root", "health"]):
        return True
    return False


def _apply_security_to_openapi(openapi_schema):
    for path in openapi_schema.get("paths", {}).values():
        for operation in path.values():
            if _is_security_exempt(operation):
                continue
            operation["security"] = [
                {"HTTPBasic": []},
                {"HTTPBearer": []}
            ]


# Kustom OpenAPI schema untuk menambahkan skema keamanan
def custom_openapi():
    """Kustom OpenAPI schema untuk menambahkan skema keamanan"""
    if app.openapi_schema:
        return app.openapi_schema
    
    openapi_schema = get_openapi(
        title=settings.app_name,
        version=settings.version,
        description="API SIDIK dari BigQuery dan Postgres data",
        routes=app.routes,
    )
    
    # Menambahkan skema keamanan untuk Basic Auth dan JWT Bearer
    openapi_schema["components"]["securitySchemes"] = {
        "HTTPBasic": {
            "type": "http",
            "scheme": "basic",
            "description": "HTTP Basic Authentication\nCredentials: data-user / 1234567891"
        },
        "HTTPBearer": {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT",
            "description": "JWT Bearer Token (get from /api/customers/auth/login)"
        }
    }
    
    _apply_security_to_openapi(openapi_schema)

    app.openapi_schema = openapi_schema
    return app.openapi_schema

app.openapi = custom_openapi

# Muncul ketika akses url langsung
@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "Suspicious Customer Analysis API",
        "version": settings.version,
        "status": "running"
    }


# pengecekan standar kesehatan API
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "version": settings.version
    }


# pembuatan eksepsi kustom untuk HTTPException
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    """Custom HTTP exception handler"""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "message": exc.detail,
            "error": f"HTTP {exc.status_code}"
        }
    )


@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    """General exception handler"""
    logger.error(f"Unhandled exception: {exc}")
    if "Unable to serialize unknown type" in str(exc) or "pandas.core.frame.DataFrame" in str(exc):
        return JSONResponse(
            status_code=500,
            content={
                "success": False,
                "message": "Internal server error: unable to serialize DataFrame response",
                "error": str(exc)
            }
        )
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "message": "Internal server error",
            "error": "Internal server error"
        }
    )

# print("Autodynatrace enabled:", settings.autodynatrace_enabled)
print('host:--',settings.host)
print('port:--',settings.port)

# Menjalankan aplikasi dengan file main.py sebagai entry point
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug
    )
