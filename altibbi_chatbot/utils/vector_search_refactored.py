"""
Refactored Vector Search
Orchestrates embedding and database search operations
"""

import os
import sys
from typing import List, Dict, Any, Optional

# Add parent directory to path for imports
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
parent_parent_dir = os.path.dirname(parent_dir)
sys.path.insert(0, parent_parent_dir)

try:
    from pipeline.altibbi_qwan_embed import get_altibbi_embeddings
except ImportError as e:
    print(f"⚠️ Warning: altibbi_qwan_embed not available: {e}")

from .milvus_client import MilvusClient
from .qdrant_client import QdrantClient
from config.constants import MIN_CONTENT_LENGTH


class VectorSearch:
    """Unified vector search across multiple databases"""
    
    def __init__(
        self,
        altibbi_url: Optional[str] = None,
        altibbi_token: Optional[str] = None,
        qdrant_api_key: Optional[str] = None,
        milvus_host: str = "localhost",
        milvus_port: str = "19530",
        qdrant_url: str = "http://localhost:6333",
        milvus_collection: str = "altibbi_articles",
        qdrant_collection: str = "altibbi_articles"
    ):
        self.altibbi_url = altibbi_url or os.getenv("ALTIBBI_URL")
        self.altibbi_token = altibbi_token or os.getenv("ALTIBBI_TOKEN")
        
        # Initialize database clients
        self.milvus_client = MilvusClient(
            host=milvus_host,
            port=milvus_port,
            collection_name=milvus_collection
        )
        
        self.qdrant_client = QdrantClient(
            url=qdrant_url,
            api_key=qdrant_api_key or os.getenv("QDRANT_API_KEY"),
            collection_name=qdrant_collection
        )
    
    def get_user_query_vector(self, query: str) -> List[float]:
        """
        Convert user query to vector using Altibbi embedding API
        
        Args:
            query: User's question
            
        Returns:
            Embedding vector as list of floats
        """
        try:
            if not self.altibbi_url or not self.altibbi_token:
                raise ValueError("Altibbi API credentials not provided")
            
            embedding_resp = get_altibbi_embeddings(
                url=self.altibbi_url,
                api_key=self.altibbi_token,
                docs=[query],
                dense_weight=1.0,
                sparse_weight=0.0,
                convert_to_float32=True,
                normalize_vectors=True
            )
            
            embeddings = embedding_resp.get("embeddings", [])
            if not embeddings:
                raise ValueError("No embeddings returned from API")
            
            return embeddings[0]
            
        except Exception as e:
            print(f"[ERROR] Error generating query vector: {e}")
            return []
    
    def search_similar_documents_milvus(
        self, 
        query_vector: List[float], 
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """Search for similar documents in Milvus"""
        return self.milvus_client.search(query_vector, top_k)
    
    def search_similar_documents_qdrant(
        self, 
        query_vector: List[float], 
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """Search for similar documents in Qdrant"""
        return self.qdrant_client.search(query_vector, top_k)
    
    def search_similar_documents(
        self, 
        query: str, 
        top_k: int = 5, 
        use_qdrant: bool = True
    ) -> List[Dict[str, Any]]:
        """
        Main search function that converts query to vector and finds similar documents
        
        Args:
            query: User's question/query
            top_k: Number of similar documents to return
            use_qdrant: Whether to use Qdrant (True) or Milvus (False)
        
        Returns:
            List of similar documents with metadata
        """
        # Step 1: Convert user query to vector
        print(f"[INFO] Searching for: '{query[:50]}...'")
        query_vector = self.get_user_query_vector(query)
        
        if not query_vector:
            print("[ERROR] Failed to generate query vector")
            return []
        
        print(f"[OK] Query vector generated (dim: {len(query_vector)})")
        
        # Step 2: Search for similar documents
        if use_qdrant and self.qdrant_client.is_connected():
            documents = self.search_similar_documents_qdrant(query_vector, top_k)
            print(f"[INFO] Found {len(documents)} similar documents in Qdrant")
        elif self.milvus_client.is_connected():
            documents = self.search_similar_documents_milvus(query_vector, top_k)
            print(f"[INFO] Found {len(documents)} similar documents in Milvus")
        else:
            print("[ERROR] No vector database connection available")
            return []
        
        # Step 3: Filter and sort results
        filtered_docs = [
            doc for doc in documents 
            if doc.get("content") and len(doc["content"].strip()) > MIN_CONTENT_LENGTH
        ]
        
        # Sort by similarity score (higher is better)
        filtered_docs.sort(key=lambda x: x.get("score", 0), reverse=True)
        
        print(f"[OK] Returning {len(filtered_docs)} relevant documents")
        return filtered_docs[:top_k]
    
    def get_database_stats(self) -> Dict[str, Any]:
        """Get statistics about available databases"""
        return {
            "milvus": {
                "connected": self.milvus_client.is_connected(),
                "count": self.milvus_client.get_count()
            },
            "qdrant": {
                "connected": self.qdrant_client.is_connected(),
                "count": self.qdrant_client.get_count()
            }
        }


# Convenience function for easy usage
def search_documents(query: str, top_k: int = 5, **kwargs) -> List[Dict[str, Any]]:
    """Convenient function to search documents"""
    searcher = VectorSearch(**kwargs)
    return searcher.search_similar_documents(query, top_k)
