"""
Milvus Client
Handles Milvus-specific vector database operations
"""

from typing import List, Dict, Any
from pymilvus import connections, Collection, utility


class MilvusClient:
    """Client for Milvus vector database operations"""
    
    def __init__(
        self, 
        host: str = "localhost", 
        port: str = "19530",
        collection_name: str = "altibbi_articles"
    ):
        self.host = host
        self.port = port
        self.collection_name = collection_name
        self.collection = None
        self.connected = False
        
        self._connect()
    
    def _connect(self):
        """Establish connection to Milvus"""
        try:
            connections.connect(
                alias="default", 
                host=self.host, 
                port=self.port
            )
            
            if utility.has_collection(self.collection_name):
                self.collection = Collection(self.collection_name)
                self.collection.load()
                self.connected = True
                print(f"[OK] Milvus connected: {self.collection_name}")
            else:
                print(f"[WARNING] Milvus collection '{self.collection_name}' not found")
        except Exception as e:
            print(f"[ERROR] Milvus connection failed: {e}")
            self.connected = False
    
    def search(
        self, 
        query_vector: List[float], 
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Search for similar documents in Milvus
        
        Args:
            query_vector: Query embedding vector
            top_k: Number of results to return
            
        Returns:
            List of similar documents with metadata
        """
        if not self.connected or not query_vector:
            return []
        
        try:
            search_results = self.collection.search(
                data=[query_vector],
                anns_field="body_vector",
                param={"metric_type": "COSINE", "params": {"nprobe": 10}},
                limit=top_k,
                output_fields=["id", "title", "body"]
            )
            
            documents = []
            for hits in search_results:
                for hit in hits:
                    documents.append({
                        "id": hit.entity.get("id"),
                        "title": hit.entity.get("title"),
                        "content": hit.entity.get("body"),
                        "score": hit.score,
                        "source": "milvus"
                    })
            
            return documents
            
        except Exception as e:
            print(f"[ERROR] Milvus search error: {e}")
            return []
    
    def get_count(self) -> int:
        """Get number of entities in collection"""
        if self.connected and self.collection:
            try:
                return self.collection.num_entities
            except:
                return 0
        return 0
    
    def is_connected(self) -> bool:
        """Check if connection is active"""
        return self.connected
