"""FastAPI application entry point."""
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.dependencies import get_memory_repository
from app.routers import catalog, lineage, observability, incidents, trust, governance


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup/shutdown events."""
    # Startup: Seed the in-memory repository
    if settings.storage_backend == "memory":
        repo = get_memory_repository()
        await repo.seed()
        print(f"✅ In-memory repository seeded with synthetic estate data")
    
    yield
    
    # Shutdown: cleanup if needed
    print("🔻 Application shutting down")


app = FastAPI(
    title=settings.api_title,
    version=settings.api_version,
    description="Intelligent Enterprise Data Trust & Autonomous Operations Platform",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(catalog.router, prefix=settings.api_v1_prefix)
app.include_router(lineage.router, prefix=settings.api_v1_prefix)
app.include_router(observability.router, prefix=settings.api_v1_prefix)
app.include_router(incidents.router, prefix=settings.api_v1_prefix)
app.include_router(trust.router, prefix=settings.api_v1_prefix)
app.include_router(governance.router, prefix=settings.api_v1_prefix)


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "environment": settings.app_env,
        "storage_backend": settings.storage_backend
    }
