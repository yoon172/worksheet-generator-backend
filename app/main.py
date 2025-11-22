"""Main FastAPI application."""
from fastapi import FastAPI
from app.api.routes import health, upload_stream, worksheet
from app.core.middleware import setup_cors
from app.core.exceptions import global_exception_handler
from app.schemas.responses import HealthResponse

# Initialize FastAPI app
app = FastAPI(
    title="AI Worksheet Generator API",
    description="Generate educational worksheets from documents using AI",
    version="1.0.0"
)

# Setup middleware
setup_cors(app)

# Register exception handlers
app.add_exception_handler(Exception, global_exception_handler)

# Root-level health check (for convenience)
@app.get("/health", response_model=HealthResponse, tags=["health"])
async def root_health_check() -> HealthResponse:
    """Root-level health check endpoint."""
    return HealthResponse(status="healthy", version="1.0.0")

# Include routers
app.include_router(health.router, prefix="/api", tags=["health"])
app.include_router(upload_stream.router, prefix="/api", tags=["upload-stream"])
app.include_router(worksheet.router, prefix="/api", tags=["worksheet"])


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
