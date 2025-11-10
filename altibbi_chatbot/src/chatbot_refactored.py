"""
Refactored Altibbi ChatBot
Main chatbot orchestrator using modular components
"""

import os
from typing import List, Dict, Any, Optional
import openai

from config.constants import (
    NON_MEDICAL_RESPONSE,
    MAX_CONVERSATION_HISTORY
)
from .medical_classifier import MedicalClassifier
from .query_processor import QueryProcessor
from .response_generator import ResponseGenerator
from utils.token_tracker import TokenTracker, create_tracker


class AltibbiChatBot:
    """
    Altibbi Medical Chatbot with modular architecture
    Orchestrates medical classification, query processing, and response generation
    """
    
    def __init__(self, api_key: Optional[str] = None, model: str = "gpt-4o-mini"):
        """
        Initialize chatbot with OpenAI client and components
        
        Args:
            api_key: OpenAI API key
            model: OpenAI model name to use
        """
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.model = model
        
        if not self.api_key:
            raise ValueError(
                "OpenAI API key not provided. "
                "Set OPENAI_API_KEY environment variable or pass api_key parameter."
            )
        
        # Initialize OpenAI client
        try:
            import httpx
            http_client = httpx.Client()
            self.client = openai.OpenAI(
                api_key=self.api_key,
                http_client=http_client
            )
        except Exception:
            self.client = openai.OpenAI(api_key=self.api_key)
        
        # Initialize modular components with shared token tracker
        self.token_tracker = None  # Will be created per request
        self.classifier = MedicalClassifier(self.client, self.model)
        self.query_processor = QueryProcessor(self.client, self.classifier, self.model)
        self.response_generator = ResponseGenerator(self.client, self.model)
        
        # Conversation state
        self.conversation_history = []
    
    def is_medical_query(self, query: str) -> Dict[str, Any]:
        """
        Layer A: Determine if a query is medical-related or not.
        
        Args:
            query: User's question
            
        Returns:
            Dictionary with 'is_medical', 'confidence', and 'reason'
        """
        return self.classifier.classify(query)
    
    def refine_query(self, user_question: str) -> Dict[str, Any]:
        """
        Layer B: Refine query with medical relevance check.
        
        Args:
            user_question: User's current question
            
        Returns:
            Dictionary with refined query and medical classification
        """
        return self.query_processor.refine_query(user_question, self.conversation_history)
    
    def get_refined_query(self, user_question: str) -> Dict[str, Any]:
        """Public method to get refined query information."""
        return self.refine_query(user_question)
    
    def generate_response(
        self, 
        user_question: str, 
        retrieved_documents: List[Dict[str, Any]] = None, 
        skip_refinement: bool = False
    ) -> Dict[str, Any]:
        """
        Generate response with medical classification and RAG
        
        Args:
            user_question: User's original question
            retrieved_documents: Documents from vector search
            skip_refinement: Skip query refinement if already done
            
        Returns:
            Dictionary with response and metadata (including enhanced stats)
        """
        # Create a fresh token tracker for this request
        token_tracker = create_tracker()
        
        # Inject token tracker into components
        self.classifier.token_tracker = token_tracker
        self.query_processor.token_tracker = token_tracker
        self.response_generator.token_tracker = token_tracker
        
        try:
            # Layer A: Check if the original query is medical
            if not skip_refinement:
                medical_check = self.is_medical_query(user_question)
                
                # If not medical, return early without RAG search
                if not medical_check["is_medical"]:
                    self._update_conversation(user_question, NON_MEDICAL_RESPONSE)
                    
                    # Get stats for non-medical queries
                    stats = token_tracker.get_stats_for_db()
                    
                    return {
                        "response": NON_MEDICAL_RESPONSE,
                        "model_used": self.model,
                        "response_time": 0.0,
                        "stats": stats,
                        "documents_used": 0,
                        "original_query": user_question,
                        "refined_query": user_question,
                        "query_was_refined": False,
                        "is_medical": False,
                        "medical_confidence": medical_check["confidence"],
                        "medical_reason": medical_check["reason"],
                        "skipped_rag": True,
                        "success": True
                    }
            
            # Refine query and check if refined query is also medical (Layer B)
            refined_query = user_question
            refinement_result = None
            
            if not skip_refinement:
                refinement_result = self.refine_query(user_question)
                refined_query = refinement_result["refined_query"]
                
                # Layer B: If refined query is not medical, return early
                if not refinement_result["is_medical"]:
                    self._update_conversation(user_question, NON_MEDICAL_RESPONSE)
                    
                    # Get stats including classification and refinement calls
                    stats = token_tracker.get_stats_for_db()
                    
                    return {
                        "response": NON_MEDICAL_RESPONSE,
                        "model_used": self.model,
                        "response_time": 0.0,
                        "stats": stats,
                        "documents_used": 0,
                        "original_query": user_question,
                        "refined_query": refined_query,
                        "query_was_refined": refinement_result["was_refined"],
                        "is_medical": False,
                        "medical_confidence": refinement_result["confidence"],
                        "medical_reason": refinement_result["reason"],
                        "skipped_rag": True,
                        "success": True
                    }
            
            # Proceed with RAG if query is medical
            is_medical = refinement_result.get("is_medical", True) if refinement_result else True
            medical_info = {
                "is_medical": is_medical,
                "medical_confidence": refinement_result.get("confidence", 1.0) if refinement_result else 1.0,
                "medical_reason": refinement_result.get("reason", "") if refinement_result else "",
                "original_query": user_question,
                "refined_query": refined_query,
                "query_was_refined": refined_query != user_question
            }
            
            result = self.response_generator.generate(
                user_question,
                retrieved_documents or [],
                self.conversation_history,
                is_medical=is_medical,
                medical_info=medical_info
            )
            
            # Add comprehensive stats to result
            stats = token_tracker.get_stats_for_db()
            
            # Include response_time and documents_used in stats
            stats['response_time'] = result.get('response_time', 0.0)
            stats['documents_used'] = len(retrieved_documents or [])
            
            result["stats"] = stats
            
            # Add cache performance metrics
            result["cache_hit_rate"] = round(token_tracker.cache_hit_rate, 2)
            result["estimated_savings"] = token_tracker.estimated_savings
            
            # Update conversation history
            if result.get("success"):
                self._update_conversation(user_question, result["response"])
            
            return result
        
        except Exception as e:
            # Get stats even for errors
            stats = token_tracker.get_stats_for_db() if token_tracker else {}
            
            return {
                "response": "عذراً، حدث خطأ في معالجة استفسارك. يرجى المحاولة مرة أخرى.",
                "error": str(e),
                "stats": stats,
                "success": False
            }
    
    def _update_conversation(self, user_question: str, ai_response: str):
        """Update conversation history"""
        self.conversation_history.extend([
            {"role": "user", "content": user_question},
            {"role": "assistant", "content": ai_response}
        ])
        
        if len(self.conversation_history) > MAX_CONVERSATION_HISTORY:
            self.conversation_history = self.conversation_history[-MAX_CONVERSATION_HISTORY:]
    
    def reset_conversation(self):
        """Reset conversation history"""
        self.conversation_history = []
    
    def get_conversation_stats(self) -> Dict[str, Any]:
        """Get conversation statistics"""
        return {
            "total_exchanges": len(self.conversation_history) // 2,
            "history_length": len(self.conversation_history),
            "model": self.model
        }


# Convenience functions
def quick_chat(question: str, documents: List[Dict[str, Any]] = None, **kwargs) -> str:
    """Quick chat interface"""
    chatbot = AltibbiChatBot(**kwargs)
    result = chatbot.generate_response(question, documents)
    return result.get("response", "خطأ في الاستجابة")


def test_query_refinement_simple(questions: List[str], **kwargs) -> List[Dict[str, str]]:
    """Test query refinement with a list of questions"""
    chatbot = AltibbiChatBot(**kwargs)
    results = []
    
    for question in questions:
        refined_result = chatbot.get_refined_query(question)
        results.append({
            "original": question,
            "refined": refined_result["refined_query"],
            "was_refined": refined_result["was_refined"],
            "is_medical": refined_result["is_medical"],
            "confidence": refined_result["confidence"],
            "reason": refined_result["reason"]
        })
        
        chatbot.conversation_history.extend([
            {"role": "user", "content": question},
            {"role": "assistant", "content": f"Response to: {refined_result['refined_query']}"}
        ])
    
    return results
