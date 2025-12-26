"""Build FAISS vector store index from route documents."""
import re
from pathlib import Path
from typing import List, Dict
import logging

from ..config import (
    ROUTES_DATA_FILE,
    GUIDE_DATA_FILE,
    REGISTRATION_DATA_FILE,
    DATA_DIR,
    VECTOR_STORE_PATH,
    EMBEDDING_MODEL,
    CHUNK_SIZE,
    CHUNK_OVERLAP
)
from .embeddings import EmbeddingModel
from .vector_store import FAISSVectorStore

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def parse_routes_document(file_path: Path) -> List[Dict[str, str]]:
    """
    Parse the routes markdown document into structured chunks.
    
    Args:
        file_path: Path to routes.md file
        
    Returns:
        List of dictionaries with 'text', 'route', 'section', and 'source' keys
    """
    if not file_path.exists():
        logger.warning(f"Routes file not found: {file_path}")
        return []
    
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    chunks = []
    
    # Split by route sections
    route_pattern = r'##\s*(Route\s+\d+[A-Z]?\s*—[^\n]+)'
    routes = re.split(route_pattern, content)
    
    for i in range(1, len(routes), 2):
        if i < len(routes):
            route_header = routes[i].strip()
            route_content = routes[i + 1] if i + 1 < len(routes) else ""
            
            # Extract route number
            route_match = re.match(r'Route\s+(\d+[A-Z]?)', route_header)
            route_num = route_match.group(1) if route_match else "Unknown"
            
            # Split into morning and afternoon sections
            sections = re.split(r'\*\*(Morning|Afternoon)\s*\([^)]+\)\*\*', route_content)
            
            for j in range(1, len(sections), 2):
                if j < len(sections):
                    section_type = sections[j].strip()
                    section_content = sections[j + 1] if j + 1 < len(sections) else ""
                    
                    # Extract table content
                    table_pattern = r'\|[^\n]+\|'
                    table_lines = re.findall(table_pattern, section_content)
                    
                    if table_lines:
                        # Create chunk with full route context
                        chunk_text = f"Route {route_num} - {section_type} Schedule\n\n{route_header}\n\n"
                        
                        # Add table header and rows
                        if len(table_lines) > 1:
                            chunk_text += "\n".join(table_lines[:min(15, len(table_lines))])
                        
                        chunks.append({
                            'text': chunk_text,
                            'route': f"Route {route_num}",
                            'section': section_type,
                            'source': 'routes',
                            'category': 'Route Information'
                        })
    
    # Also create general chunks for the entire document
    words = content.split()
    for i in range(0, len(words), CHUNK_SIZE - CHUNK_OVERLAP):
        chunk_words = words[i:i + CHUNK_SIZE]
        chunk_text = ' '.join(chunk_words)
        
        route_match = re.search(r'Route\s+(\d+[A-Z]?)', chunk_text)
        route_info = f"Route {route_match.group(1)}" if route_match else "General"
        
        chunks.append({
            'text': chunk_text,
            'route': route_info,
            'section': 'General',
            'source': 'routes',
            'category': 'Route Information'
        })
    
    logger.info(f"Parsed {len(chunks)} chunks from routes document")
    return chunks


def parse_general_document(file_path: Path, source_name: str, category: str) -> List[Dict[str, str]]:
    """
    Parse general markdown documents (guide, registration) into chunks.
    
    Args:
        file_path: Path to markdown file
        source_name: Source identifier (e.g., 'guide', 'registration')
        category: Category name for display
        
    Returns:
        List of dictionaries with text and metadata
    """
    if not file_path.exists():
        logger.warning(f"{category} file not found: {file_path}")
        return []
    
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    chunks = []
    
    # Split by headers (## or ###)
    header_pattern = r'^#{2,3}\s+(.+)$'
    sections = re.split(header_pattern, content, flags=re.MULTILINE)
    
    current_section = "General"
    
    for i in range(1, len(sections), 2):
        if i < len(sections):
            section_title = sections[i].strip()
            section_content = sections[i + 1] if i + 1 < len(sections) else ""
            
            # Create chunks from section content
            words = section_content.split()
            for j in range(0, len(words), CHUNK_SIZE - CHUNK_OVERLAP):
                chunk_words = words[j:j + CHUNK_SIZE]
                chunk_text = f"{section_title}\n\n" + ' '.join(chunk_words)
                
                chunks.append({
                    'text': chunk_text,
                    'route': section_title,
                    'section': 'General',
                    'source': source_name,
                    'category': category
                })
    
    # If no sections found, chunk the whole document
    if not chunks:
        words = content.split()
        for i in range(0, len(words), CHUNK_SIZE - CHUNK_OVERLAP):
            chunk_words = words[i:i + CHUNK_SIZE]
            chunk_text = ' '.join(chunk_words)
            
            chunks.append({
                'text': chunk_text,
                'route': category,
                'section': 'General',
                'source': source_name,
                'category': category
            })
    
    logger.info(f"Parsed {len(chunks)} chunks from {category} document")
    return chunks


def build_index():
    """Build and save the FAISS vector store index from all documents."""
    logger.info("Starting index building process...")
    
    all_chunks = []
    
    # Parse routes document
    if ROUTES_DATA_FILE.exists():
        logger.info(f"Reading routes from {ROUTES_DATA_FILE}")
        routes_chunks = parse_routes_document(ROUTES_DATA_FILE)
        all_chunks.extend(routes_chunks)
    else:
        logger.warning(f"Routes file not found: {ROUTES_DATA_FILE}")
    
    # Parse guide document
    if GUIDE_DATA_FILE.exists():
        logger.info(f"Reading guide from {GUIDE_DATA_FILE}")
        guide_chunks = parse_general_document(GUIDE_DATA_FILE, 'guide', 'User Guide')
        all_chunks.extend(guide_chunks)
    else:
        logger.info(f"Guide file not found (optional): {GUIDE_DATA_FILE}")
    
    # Parse registration document
    if REGISTRATION_DATA_FILE.exists():
        logger.info(f"Reading registration info from {REGISTRATION_DATA_FILE}")
        registration_chunks = parse_general_document(REGISTRATION_DATA_FILE, 'registration', 'Registration')
        all_chunks.extend(registration_chunks)
    else:
        logger.info(f"Registration file not found (optional): {REGISTRATION_DATA_FILE}")
    
    if not all_chunks:
        raise ValueError("No chunks found in any document. Please add at least routes.md to the data folder.")
    
    logger.info(f"Total chunks to index: {len(all_chunks)}")
    
    # Initialize embedding model
    logger.info(f"Loading embedding model: {EMBEDDING_MODEL}")
    embedding_model = EmbeddingModel(EMBEDDING_MODEL)
    
    # Create embeddings
    logger.info("Generating embeddings...")
    texts = [chunk['text'] for chunk in all_chunks]
    embeddings = embedding_model.encode(texts)
    
    # Create vector store
    logger.info("Creating vector store...")
    dimension = embeddings.shape[1]
    vector_store = FAISSVectorStore(dimension=dimension)
    
    # Add to vector store with metadata
    metadata = [
        {
            'route': chunk.get('route', 'General'),
            'section': chunk.get('section', 'General'),
            'source': chunk.get('source', 'unknown'),
            'category': chunk.get('category', 'General')
        }
        for chunk in all_chunks
    ]
    vector_store.add(embeddings, texts, metadata)
    
    # Save index
    logger.info(f"Saving index to {VECTOR_STORE_PATH}")
    vector_store.save(VECTOR_STORE_PATH)
    
    logger.info(f"Index built successfully! Total documents: {len(vector_store)}")
    
    # Print summary
    sources_summary = {}
    for chunk in all_chunks:
        source = chunk.get('source', 'unknown')
        sources_summary[source] = sources_summary.get(source, 0) + 1
    
    logger.info("Indexed documents by source:")
    for source, count in sources_summary.items():
        logger.info(f"  - {source}: {count} chunks")


if __name__ == "__main__":
    build_index()
