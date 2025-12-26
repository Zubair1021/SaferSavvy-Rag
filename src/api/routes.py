"""API routes for the FastAPI application."""
from fastapi import APIRouter, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import logging

from ..models.schemas import ChatRequest, ChatResponse, HealthResponse
from ..rag.retriever import RAGRetriever
from ..rag.vector_store import FAISSVectorStore
from ..rag.embeddings import EmbeddingModel
from ..config import VECTOR_STORE_PATH, EMBEDDING_MODEL, GEMINI_API_KEY

logger = logging.getLogger(__name__)

router = APIRouter()

# Global RAG system (initialized on startup)
rag_system: RAGRetriever = None
vector_store_loaded = False


def initialize_rag_system():
    """Initialize the RAG system on startup."""
    global rag_system, vector_store_loaded
    
    try:
        logger.info("Initializing RAG system...")
        
        # Load embedding model
        embedding_model = EmbeddingModel(EMBEDDING_MODEL)
        
        # Load vector store
        if VECTOR_STORE_PATH.exists():
            vector_store = FAISSVectorStore(dimension=384, index_path=VECTOR_STORE_PATH)
            logger.info(f"Vector store loaded with {len(vector_store)} documents")
            vector_store_loaded = True
        else:
            raise FileNotFoundError(
                f"Vector store not found at {VECTOR_STORE_PATH}. "
                "Please run 'python -m src.rag.build_index' first."
            )
        
        # Initialize RAG retriever
        rag_system = RAGRetriever(vector_store, embedding_model)
        logger.info("RAG system initialized successfully")
        
    except Exception as e:
        logger.error(f"Failed to initialize RAG system: {e}")
        vector_store_loaded = False
        raise


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    return HealthResponse(
        status="healthy" if vector_store_loaded else "unhealthy",
        vector_store_loaded=vector_store_loaded,
        message="RAG system is ready" if vector_store_loaded else "Vector store not loaded"
    )


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Chat endpoint for RAG-powered responses.
    
    Args:
        request: Chat request with message and optional conversation history
        
    Returns:
        Chat response with AI-generated answer and sources
    """
    if not rag_system:
        raise HTTPException(status_code=503, detail="RAG system not initialized")
    
    if not GEMINI_API_KEY:
        raise HTTPException(
            status_code=500,
            detail="Gemini API key not configured. Please set GEMINI_API_KEY in .env file"
        )
    
    try:
        # Convert conversation history format if needed
        history = None
        if request.conversation_history:
            history = [
                {"role": msg.role, "content": msg.content}
                for msg in request.conversation_history
            ]
        
        # Query RAG system
        response, sources, route_info = rag_system.query(
            query=request.message,
            conversation_history=history
        )
        
        # Ensure route_info is properly formatted (None if empty/invalid)
        final_route_info = None
        if route_info:
            route_info_str = str(route_info).strip()
            # Only set if it's a valid route string
            if route_info_str and route_info_str.lower() not in ['none', 'null', 'undefined', ''] and route_info_str.startswith('Route'):
                final_route_info = route_info_str
        
        logger.info(f"API Response - route_info: {final_route_info} for query: '{request.message}'")
        
        return ChatResponse(
            response=response,
            sources=sources[:3],  # Limit to top 3 sources
            route_info=final_route_info
        )
    
    except Exception as e:
        logger.error(f"Error processing chat request: {e}")
        raise HTTPException(status_code=500, detail=f"Error processing request: {str(e)}")

