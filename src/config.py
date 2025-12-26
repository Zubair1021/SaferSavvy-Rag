"""Configuration settings for the application."""
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# Base paths
BASE_DIR = Path(__file__).parent.parent
DATA_DIR = BASE_DIR / "data"
VECTOR_STORE_DIR = BASE_DIR / "vector_store"

# Create directories if they don't exist
VECTOR_STORE_DIR.mkdir(exist_ok=True)
DATA_DIR.mkdir(exist_ok=True)

# Google Gemini Configuration
# Available free-tier models (use exact names as they appear in API):
# - models/gemini-2.5-flash-lite: ~15 req/min, 250k tokens/min, ~1,000 req/day (BEST for rate limits - DEFAULT)
# - models/gemini-1.5-flash: ~15 req/min, 250k tokens/min, ~250 req/day (Fast, good rate limits)
# - models/gemini-2.5-pro: ~5 req/min, 250k tokens/min, ~100 req/day (Most capable, lower limits)
# - models/gemini-1.5-pro: ~5 req/min, 250k tokens/min, ~100 req/day (Good balance)
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "models/gemini-2.5-flash-lite")  # Default: Best rate limits (must include models/ prefix)

# Server Configuration
HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", 8000))

# RAG Configuration
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
VECTOR_STORE_PATH = VECTOR_STORE_DIR / "faiss_index"
MAX_CONTEXT_LENGTH = int(os.getenv("MAX_CONTEXT_LENGTH", 2000))
TOP_K_RESULTS = int(os.getenv("TOP_K_RESULTS", 5))
CHUNK_SIZE = 500
CHUNK_OVERLAP = 50

# Data files
ROUTES_DATA_FILE = DATA_DIR / "routes.md"
GUIDE_DATA_FILE = DATA_DIR / "guide.md"
REGISTRATION_DATA_FILE = DATA_DIR / "registration.md"

