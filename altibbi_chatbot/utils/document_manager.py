"""
Document Manager for Medical Content Uploads
Handles storing and retrieving uploaded medical documents with AI interactions

Document Session Schema (document_sessions collection):
{
    "_id": ObjectId,
    "created_at": datetime,
    "updated_at": datetime,
    "is_deleted": bool,
    "title": str,
    "document_type": str,  # "pdf", "image", "text"
    "file_name": str,
    "file_size": int,
    "file_content": Binary/str,  # For PDFs and images (base64 encoded)
    "extracted_text": str,  # Extracted text from document
    "is_medical": bool,
    "medical_confidence": float,
    "medical_reason": str,
    "initial_analysis": str,  # AI's first analysis/insight
    "message_count": int
}

Document Message Schema (document_messages collection):
{
    "_id": ObjectId,
    "document_id": ObjectId,
    "sequence_number": int,
    "role": "user" | "assistant",
    "content": str,
    "timestamp": datetime,
    "stats": {...}  # Token usage stats
}
"""

from typing import List, Dict, Any, Optional
from datetime import datetime
import os
import base64
from pymongo import MongoClient, DESCENDING, ASCENDING
from bson import ObjectId
from bson.binary import Binary


class DocumentManager:
    """
    MongoDB client for managing document uploads and AI interactions
    """
    
    def __init__(self, connection_string: Optional[str] = None, database_name: str = "altibbi_chatbot"):
        """
        Initialize Document Manager
        
        Args:
            connection_string: MongoDB connection string (defaults to env variable)
            database_name: Database name to use
        """
        self.connection_string = connection_string or os.getenv('MONGODB_URI')
        self.database_name = database_name
        self.documents_collection_name = "document_sessions"
        self.messages_collection_name = "document_messages"
        
        try:
            self.client = MongoClient(self.connection_string, serverSelectionTimeoutMS=5000)
            # Test connection
            self.client.server_info()
            self.db = self.client[self.database_name]
            self.documents_collection = self.db[self.documents_collection_name]
            self.messages_collection = self.db[self.messages_collection_name]
            
            # Create indexes for document sessions
            self.documents_collection.create_index([("created_at", DESCENDING)])
            self.documents_collection.create_index([("is_deleted", ASCENDING)])
            self.documents_collection.create_index([("is_medical", ASCENDING)])
            self.documents_collection.create_index([("document_type", ASCENDING)])
            
            # Create indexes for messages
            self.messages_collection.create_index([("document_id", ASCENDING), ("sequence_number", ASCENDING)])
            self.messages_collection.create_index([("timestamp", DESCENDING)])
            
            self.connected = True
        except Exception as e:
            print(f"MongoDB connection failed: {e}")
            self.connected = False
            self.client = None
            self.db = None
            self.documents_collection = None
            self.messages_collection = None
    
    def is_connected(self) -> bool:
        """Check if MongoDB is connected"""
        return self.connected and self.client is not None
    
    def create_document_session(
        self,
        file_name: str,
        file_content: bytes,
        document_type: str,
        extracted_text: str,
        is_medical: bool,
        medical_confidence: float,
        medical_reason: str,
        initial_analysis: str,
        file_size: int
    ) -> Optional[str]:
        """
        Create a new document session with uploaded file and initial analysis
        
        Args:
            file_name: Name of uploaded file
            file_content: Binary content of file
            document_type: Type of document ("pdf", "image", "text")
            extracted_text: Extracted text from document
            is_medical: Whether content is medical
            medical_confidence: Confidence score of medical classification
            medical_reason: Reason for classification
            initial_analysis: AI's initial analysis/insight
            file_size: Size of file in bytes
        
        Returns:
            Document ID (ObjectId as string) or None if failed
        """
        if not self.is_connected():
            return None
        
        try:
            # Generate title from filename
            title = file_name if len(file_name) <= 50 else file_name[:47] + "..."
            
            # Encode file content as base64 for storage (if binary)
            if document_type in ["pdf", "image"]:
                file_content_encoded = base64.b64encode(file_content).decode('utf-8')
            else:
                file_content_encoded = file_content.decode('utf-8') if isinstance(file_content, bytes) else file_content
            
            document_data = {
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow(),
                "is_deleted": False,
                "title": title,
                "document_type": document_type,
                "file_name": file_name,
                "file_size": file_size,
                "file_content": file_content_encoded,
                "extracted_text": extracted_text,
                "is_medical": is_medical,
                "medical_confidence": medical_confidence,
                "medical_reason": medical_reason,
                "initial_analysis": initial_analysis,
                "message_count": 0
            }
            
            result = self.documents_collection.insert_one(document_data)
            return str(result.inserted_id)
        
        except Exception as e:
            print(f"Error creating document session: {e}")
            return None
    
    def add_document_message(self, document_id: str, message: Dict[str, Any]) -> bool:
        """
        Add a message to a document session
        
        Args:
            document_id: Document session ID
            message: Message dictionary with role, content, and optional stats
        
        Returns:
            True if successful, False otherwise
        """
        if not self.is_connected():
            return False
        
        try:
            doc_obj_id = ObjectId(document_id)
            
            # Check if document exists
            document = self.documents_collection.find_one({"_id": doc_obj_id})
            if not document:
                print(f"Document session {document_id} not found")
                return False
            
            # Get next sequence number
            sequence_number = document.get('message_count', 0) + 1
            
            # Create message document
            message_document = {
                "document_id": doc_obj_id,
                "sequence_number": sequence_number,
                "role": message.get('role', 'user'),
                "content": message.get('content', ''),
                "timestamp": datetime.utcnow()
            }
            
            # Add optional stats field
            if 'stats' in message:
                message_document['stats'] = message['stats']
            
            # Insert message
            self.messages_collection.insert_one(message_document)
            
            # Update document session: increment message count and update timestamp
            self.documents_collection.update_one(
                {"_id": doc_obj_id},
                {
                    "$inc": {"message_count": 1},
                    "$set": {"updated_at": datetime.utcnow()}
                }
            )
            
            return True
        
        except Exception as e:
            print(f"Error adding document message: {e}")
            return False
    
    def get_document_session(self, document_id: str) -> Optional[Dict[str, Any]]:
        """
        Get a specific document session with all its messages
        
        Args:
            document_id: Document session ID
        
        Returns:
            Document with messages array or None if not found
        """
        if not self.is_connected():
            return None
        
        try:
            doc_obj_id = ObjectId(document_id)
            
            # Get document info
            document = self.documents_collection.find_one({"_id": doc_obj_id})
            if not document:
                return None
            
            # Get all messages for this document
            if document.get('is_deleted', False):
                messages = []
            else:
                messages = list(self.messages_collection.find(
                    {"document_id": doc_obj_id}
                ).sort("sequence_number", ASCENDING))
            
            # Convert ObjectIds to strings
            document['_id'] = str(document['_id'])
            
            # Format messages
            formatted_messages = []
            for msg in messages:
                msg_dict = {
                    "role": msg.get("role"),
                    "content": msg.get("content"),
                    "timestamp": msg.get("timestamp")
                }
                if 'stats' in msg:
                    msg_dict['stats'] = msg['stats']
                formatted_messages.append(msg_dict)
            
            document['messages'] = formatted_messages
            
            return document
        
        except Exception as e:
            print(f"Error getting document session: {e}")
            return None
    
    def get_all_document_sessions(self, include_deleted: bool = False) -> List[Dict[str, Any]]:
        """
        Get all document sessions
        
        Args:
            include_deleted: Whether to include soft-deleted documents
        
        Returns:
            List of document session documents
        """
        if not self.is_connected():
            return []
        
        try:
            query = {} if include_deleted else {"is_deleted": False}
            
            # Get documents sorted by last update
            documents = list(self.documents_collection.find(query).sort("updated_at", DESCENDING))
            
            # Convert ObjectId to string
            for doc in documents:
                doc['_id'] = str(doc['_id'])
            
            return documents
        
        except Exception as e:
            print(f"Error getting document sessions: {e}")
            return []
    
    def soft_delete_document(self, document_id: str) -> bool:
        """
        Soft delete a document session
        
        Args:
            document_id: Document session ID
        
        Returns:
            True if successful, False otherwise
        """
        if not self.is_connected():
            return False
        
        try:
            doc_obj_id = ObjectId(document_id)
            
            # Mark document as deleted
            result = self.documents_collection.update_one(
                {"_id": doc_obj_id},
                {
                    "$set": {
                        "is_deleted": True,
                        "updated_at": datetime.utcnow()
                    }
                }
            )
            
            return result.modified_count > 0
        
        except Exception as e:
            print(f"Error deleting document: {e}")
            return False
    
    def get_document_content(self, document_id: str) -> Optional[Dict[str, Any]]:
        """
        Get the file content of a document (decoded from base64 if needed)
        
        Args:
            document_id: Document session ID
        
        Returns:
            Dictionary with file_content, document_type, and file_name
        """
        if not self.is_connected():
            return None
        
        try:
            doc_obj_id = ObjectId(document_id)
            document = self.documents_collection.find_one(
                {"_id": doc_obj_id},
                {"file_content": 1, "document_type": 1, "file_name": 1}
            )
            
            if not document:
                return None
            
            # Decode base64 if needed
            file_content = document.get('file_content', '')
            document_type = document.get('document_type', '')
            
            if document_type in ["pdf", "image"]:
                try:
                    file_content = base64.b64decode(file_content)
                except Exception:
                    pass
            
            return {
                "file_content": file_content,
                "document_type": document_type,
                "file_name": document.get('file_name', '')
            }
        
        except Exception as e:
            print(f"Error getting document content: {e}")
            return None
    
    def get_statistics(self) -> Dict[str, Any]:
        """
        Get document database statistics
        
        Returns:
            Dictionary with statistics
        """
        if not self.is_connected():
            return {
                "connected": False,
                "total_documents": 0,
                "active_documents": 0,
                "deleted_documents": 0,
                "medical_documents": 0,
                "non_medical_documents": 0,
                "total_messages": 0
            }
        
        try:
            total_docs = self.documents_collection.count_documents({})
            active_docs = self.documents_collection.count_documents({"is_deleted": False})
            deleted_docs = self.documents_collection.count_documents({"is_deleted": True})
            medical_docs = self.documents_collection.count_documents({"is_medical": True, "is_deleted": False})
            non_medical_docs = self.documents_collection.count_documents({"is_medical": False, "is_deleted": False})
            total_messages = self.messages_collection.count_documents({})
            
            return {
                "connected": True,
                "total_documents": total_docs,
                "active_documents": active_docs,
                "deleted_documents": deleted_docs,
                "medical_documents": medical_docs,
                "non_medical_documents": non_medical_docs,
                "total_messages": total_messages
            }
        
        except Exception as e:
            print(f"Error getting statistics: {e}")
            return {
                "connected": False,
                "total_documents": 0,
                "active_documents": 0,
                "deleted_documents": 0,
                "medical_documents": 0,
                "non_medical_documents": 0,
                "total_messages": 0
            }
    
    def close(self):
        """Close MongoDB connection"""
        if self.client:
            self.client.close()
