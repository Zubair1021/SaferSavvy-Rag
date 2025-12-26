"""Main FastAPI application."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import logging
import uvicorn

from .api.routes import router, initialize_rag_system
from .config import HOST, PORT

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="SafarSavvy RAG Chatbot API",
    description="AI-powered university transport system chatbot",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify allowed origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include router
app.include_router(router, prefix="/api", tags=["api"])


@app.on_event("startup")
async def startup_event():
    """Initialize RAG system on startup."""
    logger.info("Starting up SafarSavvy RAG Chatbot...")
    try:
        initialize_rag_system()
        logger.info("Startup complete!")
    except Exception as e:
        logger.error(f"Startup failed: {e}")
        logger.warning("Server will start but RAG functionality will be unavailable")


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "SafarSavvy RAG Chatbot API",
        "status": "running",
        "docs": "/docs"
    }


if __name__ == "__main__":
    uvicorn.run(
        "src.main:app",
        host=HOST,
        port=PORT,
        reload=True,
        log_level="info"
    )

