"""
MongoDB Client for Chat History Management
Handles storing and retrieving chat conversations with soft delete functionality

NEW SCHEMA DESIGN:
- Two collections: 'chat_sessions' and 'messages'
- Each message is an independent document (no nested arrays)
- Messages are linked to sessions via chat_id
- Messages have sequence_number for ordering
- Soft delete at session level cascades to all messages
"""

from typing import List, Dict, Any, Optional
from datetime import datetime
import os
from pymongo import MongoClient, DESCENDING, ASCENDING
from bson import ObjectId


class MongoDBChatClient:
    """
    MongoDB client for managing chat history with independent message documents
    
    Chat Session Schema (chat_sessions collection):
    {
        "_id": ObjectId,
        "created_at": datetime,
        "updated_at": datetime,
        "is_deleted": bool,
        "title": str,
        "message_count": int  
    }
    
    Message Schema (messages collection):
    {
        "_id": ObjectId,
        "chat_id": ObjectId, 
        "sequence_number": int,  
        "role": "user" | "assistant" | "comparison",
        "content": str,
        "timestamp": datetime,
        "sources": [...],  
        "stats": {...},  # Optional
        "qdrant": {...},  # Optional
        "milvus": {...}  # Optional
    }
    """
    
    def __init__(self, connection_string: Optional[str] = None, database_name: str = "altibbi_chatbot"):
        """
        Initialize MongoDB client
        
        Args:
            connection_string: MongoDB connection string (defaults to env variable)
            database_name: Database name to use
        """
        self.connection_string = connection_string or os.getenv('MONGODB_URI')
        self.database_name = database_name
        self.sessions_collection_name = "chat_sessions"
        self.messages_collection_name = "messages"
        
        try:
            self.client = MongoClient(self.connection_string, serverSelectionTimeoutMS=5000)
            # Test connection
            self.client.server_info()
            self.db = self.client[self.database_name]
            self.sessions_collection = self.db[self.sessions_collection_name]
            self.messages_collection = self.db[self.messages_collection_name]
            
            # Create indexes for chat sessions
            self.sessions_collection.create_index([("created_at", DESCENDING)])
            self.sessions_collection.create_index([("is_deleted", ASCENDING)])
            self.sessions_collection.create_index([("updated_at", DESCENDING)])
            
            # Create indexes for messages (optimized for queries)
            self.messages_collection.create_index([("chat_id", ASCENDING), ("sequence_number", ASCENDING)])
            self.messages_collection.create_index([("timestamp", DESCENDING)])
            
            self.connected = True
        except Exception as e:
            print(f"MongoDB connection failed: {e}")
            self.connected = False
            self.client = None
            self.db = None
            self.sessions_collection = None
            self.messages_collection = None
    
    def is_connected(self) -> bool:
        """Check if MongoDB is connected"""
        return self.connected and self.client is not None
    
    def create_chat(self, first_message: str = "") -> Optional[str]:
        """
        Create a new chat session
        
        Args:
            first_message: First user message to use as title
        
        Returns:
            Chat ID (ObjectId as string) or None if failed
        """
        if not self.is_connected():
            return None
        
        try:
            # Generate title from first message or use default
            title = first_message[:50] + "..." if len(first_message) > 50 else first_message
            if not title:
                title = f"New Chat - {datetime.now().strftime('%Y-%m-%d %H:%M')}"
            
            session_document = {
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow(),
                "is_deleted": False,
                "title": title,
                "message_count": 0
            }
            
            result = self.sessions_collection.insert_one(session_document)
            return str(result.inserted_id)
        
        except Exception as e:
            print(f"Error creating chat: {e}")
            return None
    
    def add_message(self, chat_id: str, message: Dict[str, Any]) -> bool:
        """
        Add a message to a chat session as an independent document
        
        Args:
            chat_id: Chat session ID
            message: Message dictionary with role, content, and optional metadata
        
        Returns:
            True if successful, False otherwise
        """
        if not self.is_connected():
            return False
        
        try:
            chat_obj_id = ObjectId(chat_id)
            
            # Check if session exists
            session = self.sessions_collection.find_one({"_id": chat_obj_id})
            if not session:
                print(f"Chat session {chat_id} not found")
                return False
            
            # Get next sequence number (current count + 1)
            sequence_number = session.get('message_count', 0) + 1
            
            # Create message document
            message_document = {
                "chat_id": chat_obj_id,
                "sequence_number": sequence_number,
                "role": message.get('role', 'user'),
                "content": message.get('content', ''),
                "timestamp": datetime.utcnow()
            }
            
            # Add optional fields if present
            optional_fields = ['sources', 'stats', 'qdrant', 'milvus']
            for field in optional_fields:
                if field in message:
                    message_document[field] = message[field]
            
            # Insert message document
            self.messages_collection.insert_one(message_document)
            
            # Update session: increment message count and update timestamp
            self.sessions_collection.update_one(
                {"_id": chat_obj_id},
                {
                    "$inc": {"message_count": 1},
                    "$set": {"updated_at": datetime.utcnow()}
                }
            )
            
            return True
        
        except Exception as e:
            print(f"Error adding message: {e}")
            return False
    
    def update_chat_title(self, chat_id: str, new_title: str) -> bool:
        """
        Update the title of a chat session
        
        Args:
            chat_id: Chat session ID
            new_title: New title for the chat
        
        Returns:
            True if successful, False otherwise
        """
        if not self.is_connected():
            return False
        
        try:
            result = self.sessions_collection.update_one(
                {"_id": ObjectId(chat_id)},
                {
                    "$set": {
                        "title": new_title,
                        "updated_at": datetime.utcnow()
                    }
                }
            )
            
            return result.modified_count > 0
        
        except Exception as e:
            print(f"Error updating chat title: {e}")
            return False
    
    def get_chat(self, chat_id: str) -> Optional[Dict[str, Any]]:
        """
        Get a specific chat session with all its messages
        
        Args:
            chat_id: Chat session ID
        
        Returns:
            Chat document with messages array (for backward compatibility) or None if not found
        """
        if not self.is_connected():
            return None
        
        try:
            chat_obj_id = ObjectId(chat_id)
            
            # Get session info
            session = self.sessions_collection.find_one({"_id": chat_obj_id})
            if not session:
                return None
            
            # Get all messages for this chat, sorted by sequence number
            # Note: Filter by session's is_deleted status
            if session.get('is_deleted', False):
                # If session is deleted, return empty messages (or include them based on include_deleted param)
                messages = []
            else:
                messages = list(self.messages_collection.find(
                    {"chat_id": chat_obj_id}
                ).sort("sequence_number", ASCENDING))
            
            # Convert ObjectIds to strings and remove internal fields
            session['_id'] = str(session['_id'])
            
            # Format messages for backward compatibility (remove _id and chat_id)
            formatted_messages = []
            for msg in messages:
                msg_dict = {
                    "role": msg.get("role"),
                    "content": msg.get("content"),
                    "timestamp": msg.get("timestamp")
                }
                # Add optional fields if present
                for field in ['sources', 'stats', 'qdrant', 'milvus']:
                    if field in msg:
                        msg_dict[field] = msg[field]
                formatted_messages.append(msg_dict)
            
            session['messages'] = formatted_messages
            
            return session
        
        except Exception as e:
            print(f"Error getting chat: {e}")
            return None
    
    def get_all_chats(self, include_deleted: bool = False) -> List[Dict[str, Any]]:
        """
        Get all chat sessions
        
        Args:
            include_deleted: Whether to include soft-deleted chats
        
        Returns:
            List of chat session documents with message count
        """
        if not self.is_connected():
            return []
        
        try:
            query = {} if include_deleted else {"is_deleted": False}
            
            # Get sessions sorted by last update
            sessions = list(self.sessions_collection.find(query).sort("updated_at", DESCENDING))
            
            # Convert ObjectId to string
            for session in sessions:
                session['_id'] = str(session['_id'])
                # message_count is already stored in session document
            
            return sessions
        
        except Exception as e:
            print(f"Error getting chats: {e}")
            return []
    
    def soft_delete_chat(self, chat_id: str) -> bool:
        """
        Soft delete a chat session and all its messages
        
        Args:
            chat_id: Chat session ID
        
        Returns:
            True if successful, False otherwise
        """
        if not self.is_connected():
            return False
        
        try:
            chat_obj_id = ObjectId(chat_id)
            
            # Mark session as deleted
            # Messages inherit deleted status from session (no need to update them)
            session_result = self.sessions_collection.update_one(
                {"_id": chat_obj_id},
                {
                    "$set": {
                        "is_deleted": True,
                        "updated_at": datetime.utcnow()
                    }
                }
            )
            
            return session_result.modified_count > 0
        
        except Exception as e:
            print(f"Error deleting chat: {e}")
            return False
    
    # def restore_chat(self, chat_id: str) -> bool:
    #     """
    #     Restore a soft-deleted chat session and all its messages
        
    #     Args:
    #         chat_id: Chat session ID
        
    #     Returns:
    #         True if successful, False otherwise
    #     """
    #     if not self.is_connected():
    #         return False
        
    #     try:
    #         chat_obj_id = ObjectId(chat_id)
            
    #         # Restore session
    #         # Messages inherit restored status from session (no need to update them)
    #         session_result = self.sessions_collection.update_one(
    #             {"_id": chat_obj_id},
    #             {
    #                 "$set": {
    #                     "is_deleted": False,
    #                     "updated_at": datetime.utcnow()
    #                 }
    #             }
    #         )
            
    #         return session_result.modified_count > 0
        
    #     except Exception as e:
    #         print(f"Error restoring chat: {e}")
    #         return False
    
    # def hard_delete_chat(self, chat_id: str) -> bool:
    #     """
    #     Permanently delete a chat session and all its messages from database
        
    #     Args:
    #         chat_id: Chat session ID
        
    #     Returns:
    #         True if successful, False otherwise
    #     """
    #     if not self.is_connected():
    #         return False
        
    #     try:
    #         chat_obj_id = ObjectId(chat_id)
            
    #         # Delete all messages for this chat
    #         self.messages_collection.delete_many({"chat_id": chat_obj_id})
            
    #         # Delete session
    #         result = self.sessions_collection.delete_one({"_id": chat_obj_id})
            
    #         return result.deleted_count > 0
        
    #     except Exception as e:
    #         print(f"Error hard deleting chat: {e}")
    #         return False
    
    # def clear_all_chats(self) -> bool:
    #     """
    #     soft delete all chat sessions and their messages (for testing/reset purposes)
        
    #     returns:
    #         true if successful, false otherwise
    #     """
    #     if not self.is_connected():
    #         return False
        
    #     try:
    #         # Mark all sessions as deleted
    #         # Messages inherit deleted status from sessions (no need to update them)
    #         self.sessions_collection.update_many(
    #             {"is_deleted": False},
    #             {
    #                 "$set": {
    #                     "is_deleted": True,
    #                     "updated_at": datetime.utcnow()
    #                 }
    #             }
    #         )
            
    #         return True
        
    #     except Exception as e:
    #         print(f"Error clearing chats: {e}")
    #         return False
    
    def get_statistics(self) -> Dict[str, Any]:
        """
        Get database statistics
        
        Returns:
            Dictionary with statistics
        """
        if not self.is_connected():
            return {
                "connected": False,
                "total_chats": 0,
                "active_chats": 0,
                "deleted_chats": 0,
                "total_messages": 0
            }
        
        try:
            total_sessions = self.sessions_collection.count_documents({})
            active_sessions = self.sessions_collection.count_documents({"is_deleted": False})
            deleted_sessions = self.sessions_collection.count_documents({"is_deleted": True})
            total_messages = self.messages_collection.count_documents({})
            
            return {
                "connected": True,
                "total_chats": total_sessions,
                "active_chats": active_sessions,
                "deleted_chats": deleted_sessions,
                "total_messages": total_messages
            }
        
        except Exception as e:
            print(f"Error getting statistics: {e}")
            return {
                "connected": False,
                "total_chats": 0,
                "active_chats": 0,
                "deleted_chats": 0,
                "total_messages": 0
            }
    
    def get_messages_for_chat(self, chat_id: str, include_deleted: bool = False) -> List[Dict[str, Any]]:
        """
        Get all messages for a specific chat session
        
        Args:
            chat_id: Chat session ID
            include_deleted: Whether to include messages from deleted sessions
        
        Returns:
            List of message documents sorted by sequence number
        """
        if not self.is_connected():
            return []
        
        try:
            chat_obj_id = ObjectId(chat_id)
            
            # Check if session is deleted
            session = self.sessions_collection.find_one({"_id": chat_obj_id})
            if not session:
                return []
            
            # If session is deleted and we don't want deleted messages, return empty
            if session.get('is_deleted', False) and not include_deleted:
                return []
            
            # Get all messages for this chat
            messages = list(self.messages_collection.find(
                {"chat_id": chat_obj_id}
            ).sort("sequence_number", ASCENDING))
            
            # Convert ObjectIds to strings
            for msg in messages:
                msg['_id'] = str(msg['_id'])
                msg['chat_id'] = str(msg['chat_id'])
            
            return messages
        
        except Exception as e:
            print(f"Error getting messages: {e}")
            return []
    
    def close(self):
        """Close MongoDB connection"""
        if self.client:
            self.client.close()
