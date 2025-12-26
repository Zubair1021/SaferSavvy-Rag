"""FAISS vector store for fast similarity search."""
import faiss
import numpy as np
import pickle
from pathlib import Path
from typing import List, Tuple, Optional
import logging

logger = logging.getLogger(__name__)


class FAISSVectorStore:
    """FAISS-based vector store for efficient similarity search."""
    
    def __init__(self, dimension: int = 384, index_path: Optional[Path] = None):
        """
        Initialize FAISS vector store.
        
        Args:
            dimension: Dimension of the embeddings
            index_path: Path to load existing index from
        """
        self.dimension = dimension
        self.index_path = index_path
        
        # Use IndexFlatIP for cosine similarity (with normalized embeddings)
        self.index = faiss.IndexFlatIP(dimension)
        self.texts: List[str] = []
        self.metadata: List[dict] = []
        
        if index_path and index_path.exists():
            self.load(index_path)
    
    def add(self, embeddings: np.ndarray, texts: List[str], metadata: Optional[List[dict]] = None):
        """
        Add embeddings and texts to the index.
        
        Args:
            embeddings: numpy array of embeddings (n, dimension)
            texts: List of text strings
            metadata: Optional list of metadata dictionaries
        """
        if embeddings.shape[1] != self.dimension:
            raise ValueError(f"Embedding dimension mismatch: expected {self.dimension}, got {embeddings.shape[1]}")
        
        if len(texts) != embeddings.shape[0]:
            raise ValueError(f"Texts and embeddings count mismatch")
        
        self.index.add(embeddings.astype('float32'))
        self.texts.extend(texts)
        
        if metadata:
            self.metadata.extend(metadata)
        else:
            self.metadata.extend([{}] * len(texts))
    
    def search(self, query_embedding: np.ndarray, k: int = 5) -> List[Tuple[str, float, dict]]:
        """
        Search for similar texts.
        
        Args:
            query_embedding: Query embedding (1, dimension) or (dimension,)
            k: Number of results to return
            
        Returns:
            List of tuples: (text, similarity_score, metadata)
        """
        if query_embedding.ndim == 1:
            query_embedding = query_embedding.reshape(1, -1)
        
        if query_embedding.shape[1] != self.dimension:
            raise ValueError(f"Query embedding dimension mismatch: expected {self.dimension}, got {query_embedding.shape[1]}")
        
        # Normalize query embedding for cosine similarity
        faiss.normalize_L2(query_embedding)
        
        # Search
        scores, indices = self.index.search(query_embedding.astype('float32'), k)
        
        results = []
        for i, (score, idx) in enumerate(zip(scores[0], indices[0])):
            if idx < len(self.texts) and idx >= 0:
                results.append((
                    self.texts[idx],
                    float(score),
                    self.metadata[idx] if idx < len(self.metadata) else {}
                ))
        
        return results
    
    def save(self, index_path: Path):
        """Save the index and texts to disk."""
        index_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Save FAISS index
        faiss.write_index(self.index, str(index_path))
        
        # Save texts and metadata
        data_path = index_path.with_suffix('.pkl')
        with open(data_path, 'wb') as f:
            pickle.dump({
                'texts': self.texts,
                'metadata': self.metadata,
                'dimension': self.dimension
            }, f)
        
        logger.info(f"Vector store saved to {index_path}")
    
    def load(self, index_path: Path):
        """Load the index and texts from disk."""
        if not index_path.exists():
            raise FileNotFoundError(f"Index file not found: {index_path}")
        
        # Load FAISS index
        self.index = faiss.read_index(str(index_path))
        
        # Load texts and metadata
        data_path = index_path.with_suffix('.pkl')
        if data_path.exists():
            with open(data_path, 'rb') as f:
                data = pickle.load(f)
                self.texts = data['texts']
                self.metadata = data.get('metadata', [{}] * len(self.texts))
                self.dimension = data.get('dimension', self.dimension)
        
        logger.info(f"Vector store loaded from {index_path} with {len(self.texts)} documents")
    
    def __len__(self):
        """Return number of documents in the index."""
        return len(self.texts)

