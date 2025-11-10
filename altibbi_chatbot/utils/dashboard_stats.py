"""
Dashboard Statistics Module
Aggregates token and cost statistics from MongoDB chat messages
"""

from typing import Dict, Any, Optional
from pymongo import MongoClient
from bson import ObjectId


class DashboardStats:
    """
    Calculate aggregate statistics for dashboard display
    """
    
    def __init__(self, mongodb_client):
        """
        Initialize with MongoDB client
        
        Args:
            mongodb_client: MongoDBChatClient instance
        """
        self.mongodb_client = mongodb_client
    
    def get_overall_stats(self) -> Dict[str, Any]:
        """
        Calculate overall token and cost statistics from all messages
        
        Returns:
            Dictionary with aggregated stats
        """
        if not self.mongodb_client or not self.mongodb_client.is_connected():
            return self._empty_stats()
        
        try:
            # Initialize counters
            total_input_tokens = 0
            total_cached_tokens = 0
            total_output_tokens = 0
            total_tokens = 0
            
            total_input_cost = 0.0
            total_cached_cost = 0.0
            total_output_cost = 0.0
            total_cost = 0.0
            
            total_messages_with_stats = 0
            total_response_time = 0.0
            total_documents_used = 0
            
            # Get all active chat sessions
            sessions = self.mongodb_client.get_all_chats(include_deleted=False)
            
            # Iterate through each session
            for session in sessions:
                chat_id = session['_id']
                
                # Get all messages for this chat
                messages = self.mongodb_client.get_messages_for_chat(chat_id, include_deleted=True)
                
                # Process each message
                for message in messages:
                    stats = message.get('stats')
                    
                    if stats and isinstance(stats, dict):
                        # Check if we have new enhanced stats format
                        if 'tokens' in stats and 'cost' in stats:
                            # New format
                            tokens = stats.get('tokens', {})
                            cost = stats.get('cost', {})
                            
                            total_input_tokens += tokens.get('input_tokens', 0)
                            total_cached_tokens += tokens.get('cached_tokens', 0)
                            total_output_tokens += tokens.get('output_tokens', 0)
                            total_tokens += tokens.get('total_tokens', 0)
                            
                            total_input_cost += cost.get('input_cost', 0.0)
                            total_cached_cost += cost.get('cached_cost', 0.0)
                            total_output_cost += cost.get('output_cost', 0.0)
                            total_cost += cost.get('total_cost', 0.0)
                            
                            total_response_time += stats.get('response_time', 0.0)
                            total_documents_used += stats.get('documents_used', 0)
                            
                            total_messages_with_stats += 1
                        
                        # Handle comparison messages (qdrant and milvus)
                        elif 'qdrant' in message or 'milvus' in message:
                            # Comparison message - aggregate both
                            for db_type in ['qdrant', 'milvus']:
                                db_data = message.get(db_type, {})
                                db_stats = db_data.get('stats', {})
                                
                                if db_stats and isinstance(db_stats, dict):
                                    tokens = db_stats.get('tokens', {})
                                    cost = db_stats.get('cost', {})
                                    
                                    total_input_tokens += tokens.get('input_tokens', 0)
                                    total_cached_tokens += tokens.get('cached_tokens', 0)
                                    total_output_tokens += tokens.get('output_tokens', 0)
                                    total_tokens += tokens.get('total_tokens', 0)
                                    
                                    total_input_cost += cost.get('input_cost', 0.0)
                                    total_cached_cost += cost.get('cached_cost', 0.0)
                                    total_output_cost += cost.get('output_cost', 0.0)
                                    total_cost += cost.get('total_cost', 0.0)
                                    
                                    total_response_time += db_stats.get('response_time', 0.0)
                                    total_documents_used += db_stats.get('documents_used', 0)
                                    
                                    total_messages_with_stats += 1
            
            # Calculate averages
            avg_response_time = total_response_time / total_messages_with_stats if total_messages_with_stats > 0 else 0.0
            avg_documents_used = total_documents_used / total_messages_with_stats if total_messages_with_stats > 0 else 0
            
            return {
                'tokens': {
                    'input_tokens': total_input_tokens,
                    'cached_tokens': total_cached_tokens,
                    'output_tokens': total_output_tokens,
                    'total_tokens': total_tokens
                },
                'cost': {
                    'input_cost': total_input_cost,
                    'cached_cost': total_cached_cost,
                    'output_cost': total_output_cost,
                    'total_cost': total_cost
                },
                'averages': {
                    'avg_response_time': avg_response_time,
                    'avg_documents_used': avg_documents_used
                },
                'metadata': {
                    'total_messages_with_stats': total_messages_with_stats,
                    'total_sessions': len(sessions)
                }
            }
        
        except Exception as e:
            print(f"Error calculating dashboard stats: {e}")
            return self._empty_stats()
    
    def _empty_stats(self) -> Dict[str, Any]:
        """Return empty stats structure"""
        return {
            'tokens': {
                'input_tokens': 0,
                'cached_tokens': 0,
                'output_tokens': 0,
                'total_tokens': 0
            },
            'cost': {
                'input_cost': 0.0,
                'cached_cost': 0.0,
                'output_cost': 0.0,
                'total_cost': 0.0
            },
            'averages': {
                'avg_response_time': 0.0,
                'avg_documents_used': 0
            },
            'metadata': {
                'total_messages_with_stats': 0,
                'total_sessions': 0
            }
        }
