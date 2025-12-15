# app/main.py
import logging
import os
from datetime import datetime, timezone

import geoip2.database
from fastapi import APIRouter, Depends, FastAPI, Header, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

# Import models and schemas
from . import models, schemas
# Import the database dependency
from .core.database import get_db
# Import the logging setup function
from .core.logging_config import setup_logging
# Import the authentication dependency (simplified - no auth required)
from .security import get_current_user, verify_access
# Import routers
from .routers import health, items
from .routers.rag import rag_router, rag_admin_router

# --- Logger Initialization ---
# Get a logger for this module
log = logging.getLogger(__name__)

# --- Database Integration Completed ---
# The mock_db has been replaced with a real PostgreSQL database
# All data is now managed through SQLAlchemy ORM models
# To use Geofencing, you must download the free GeoLite2-Country.mmdb database from MaxMind's website
# and place it in the root directory of your project. Run: pip install geoip2
try:
    geoip_reader = geoip2.database.Reader("/app/app/GeoLite2-Country.mmdb")
except FileNotFoundError:
    geoip_reader = None
    log.warning("GeoLite2-Country.mmdb not found. Geofencing will default to 'US'.")


# --- Pydantic Models for Request Bodies ---
class PurchaseOrder(BaseModel):
    amount: int


class FileUpload(BaseModel):
    size: int


# --- App & Router Initialization ---
# Create the FastAPI app instance
app = FastAPI(title="Web Template API")

# --- ROOT-LEVEL ENDPOINTS ---
# These are outside the /api prefix for Cloud Run health checks

@app.get("/health", tags=["Health"])
def root_health():
    """Root-level health check for Cloud Run and load balancers."""
    return {"status": "healthy", "service": "template-backend"}

@app.get("/", tags=["Root"])
def root():
    """Root endpoint with basic info."""
    return {
        "service": "Web Template API",
        "status": "running",
        "docs": "/docs",
        "health": "/health"
    }

@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    """Return a simple favicon response to avoid 404s."""
    from fastapi import Response
    return Response(content="", media_type="image/x-icon")


@app.on_event("startup")
async def startup_event():
    """
    Actions to take on application startup.
    """
    setup_logging()
    log.info("Application startup complete.")


base_path = os.getenv("BASE_PATH", "")
# The global 'verify_access' dependency is applied here. It will protect every
# endpoint on this router according to the rules in this file.
api_router = APIRouter(prefix=f"{base_path}/api", dependencies=[Depends(verify_access)])

# Add the CORS middleware to the main FastAPI app instance.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, restrict this to your frontend's domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- EXCEPTION HANDLERS ---
@app.exception_handler(StarletteHTTPException)
async def not_found_handler(request: Request, exc: StarletteHTTPException):
    """Custom 404 handler to provide better error messages."""
    if exc.status_code == 404:
        return JSONResponse(
            status_code=404,
            content={
                "error": "Not Found",
                "message": f"The requested path '{request.url.path}' was not found.",
                "suggestion": "Try /docs for API documentation or /health for health check."
            }
        )
    # Re-raise other HTTP exceptions
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": "HTTP Exception", "detail": str(exc.detail)}
    )

# --- SIMPLE ENDPOINTS (Protected Automatically) ---
# These endpoints require no special code because their rules are simple
# and are handled by the global 'verify_access' dependency.


@api_router.get("/test", tags=["Simple Scenarios"])
def read_test_data():
    """Test endpoint - no authentication required."""
    return {"message": "Hello, World! No authentication required."}


@api_router.get("/admin/dashboard", tags=["Simple Scenarios"])
def get_admin_dashboard():
    """Admin dashboard - no authentication required in template."""
    return {
        "message": "Welcome to the admin dashboard! Authentication can be added as needed."
    }


# --- CONTEXT-AWARE ENDPOINTS (Template Examples) ---
# These endpoints show where you can add your own authorization logic:
# 1. Fetch data needed for the context from database
# 2. Build the context for your authorization rules
# 3. Implement your own authorization checks as needed


# Additional context-aware examples (simplified for template clarity)
@api_router.get("/analytics/{region}", tags=["Context Scenarios"])
def get_analytics(region: str, request: Request):
    """Analytics endpoint - no authorization required in template."""
    # No authorization check - developers can add their own logic here
    return {"region": region, "sales": 12345}


@api_router.get("/secure-asset", tags=["Context Scenarios"])
def get_secure_asset(
    request: Request,
    x_forwarded_for: str | None = Header(None),
):
    """Secure asset endpoint - no geofencing required in template."""
    country = "US"  # Default
    if geoip_reader and x_forwarded_for:
        try:
            country = geoip_reader.country(
                x_forwarded_for.split(",")[0]
            ).country.iso_code
        except geoip2.errors.AddressNotFoundError:
            country = "UNKNOWN"
    
    # No authorization check - developers can add geofencing logic here
    return {"asset": "Public Data", "source_country": country}


# For additional context-aware scenarios, see the authorization documentation

# Register microservice routers
app.include_router(health.router, prefix=f"{base_path}/api", dependencies=[Depends(verify_access)])
app.include_router(items.router, prefix=f"{base_path}/api", dependencies=[Depends(verify_access)])
app.include_router(rag_router, prefix=f"{base_path}/api", dependencies=[Depends(verify_access)])
app.include_router(rag_admin_router, prefix=f"{base_path}/api", dependencies=[Depends(verify_access)])

# Include the api_router in the main app
app.include_router(api_router)
