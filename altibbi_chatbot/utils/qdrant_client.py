"""
Qdrant Client
Handles Qdrant-specific vector database operations
"""

from typing import List, Dict, Any, Optional
from qdrant_client import QdrantClient as QdrantClientBase


class QdrantClient:
    """Client for Qdrant vector database operations"""
    
    def __init__(
        self,
        url: str = "http://localhost:6333",
        api_key: Optional[str] = None,
        collection_name: str = "altibbi_articles"
    ):
        self.url = url
        self.api_key = api_key
        self.collection_name = collection_name
        self.client = None
        self.connected = False
        
        self._connect()
    
    def _connect(self):
        """Establish connection to Qdrant"""
        try:
            # Try different initialization methods
            try:
                # Method 1: Initialize with URL parameter and API key
                if self.api_key:
                    self.client = QdrantClientBase(url=self.url, api_key=self.api_key)
                else:
                    self.client = QdrantClientBase(url=self.url)
            except TypeError:
                # Method 2: Try with host/port if URL doesn't work
                if "http://" in self.url:
                    host = self.url.replace("http://", "").split(":")[0]
                    port = int(self.url.split(":")[-1]) if ":" in self.url else 6333
                    if self.api_key:
                        self.client = QdrantClientBase(host=host, port=port, api_key=self.api_key)
                    else:
                        self.client = QdrantClientBase(host=host, port=port)
                else:
                    # Method 3: Simple initialization without parameters
                    self.client = QdrantClientBase()
            
            # Test connection by getting collection info
            collection_info = self.client.get_collection(self.collection_name)
            self.connected = True
            print(f"[OK] Qdrant connected: {collection_info.points_count} points")
        except Exception as e:
            print(f"[ERROR] Qdrant connection failed: {e}")
            self.connected = False
    
    def search(
        self, 
        query_vector: List[float], 
        top_k: int = 5,
        score_threshold: float = 0.3
    ) -> List[Dict[str, Any]]:
        """
        Search for similar documents in Qdrant
        
        Args:
            query_vector: Query embedding vector
            top_k: Number of results to return
            score_threshold: Minimum similarity score
            
        Returns:
            List of similar documents with metadata
        """
        if not self.connected or not query_vector:
            return []
        
        try:
            search_results = self.client.search(
                collection_name=self.collection_name,
                query_vector=query_vector,
                limit=top_k,
                with_payload=True,
                score_threshold=score_threshold
            )
            
            documents = []
            for result in search_results:
                documents.append({
                    "id": result.payload.get("original_id"),
                    "title": result.payload.get("title"),
                    "content": result.payload.get("body"),
                    "score": result.score,
                    "source": "qdrant"
                })
            
            return documents
            
        except Exception as e:
            print(f"[ERROR] Qdrant search error: {e}")
            return []
    
    def get_count(self) -> int:
        """Get number of points in collection"""
        if self.connected and self.client:
            try:
                collection_info = self.client.get_collection(self.collection_name)
                return collection_info.points_count
            except:
                return 0
        return 0
    
    def is_connected(self) -> bool:
        """Check if connection is active"""
        return self.connected
