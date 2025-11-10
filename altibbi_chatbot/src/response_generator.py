"""
Response Generator
Implements Layer C: Generates RAG-based responses
"""

import time
from typing import Dict, Any, List, Optional
from openai import OpenAI

from config.constants import (
    SYSTEM_PROMPT,
    NON_MEDICAL_RESPONSE,
    ERROR_RESPONSE,
    MAX_CONVERSATION_HISTORY
)
from utils.prompt_cache import get_cache_manager
from utils.token_tracker import TokenTracker


class ResponseGenerator:
    """Generates responses using RAG (Retrieval-Augmented Generation)"""
    
    def __init__(
        self, 
        client: OpenAI, 
        model: str = "gpt-4o-mini",
        token_tracker: Optional[TokenTracker] = None
    ):
        self.client = client
        self.model = model
        self.system_prompt = SYSTEM_PROMPT
        self.cache_manager = get_cache_manager(enable_metrics=True)
        self.token_tracker = token_tracker
    
    def create_rag_prompt(
        self, 
        user_question: str, 
        retrieved_documents: List[Dict[str, Any]]
    ) -> str:
        """
        Create a RAG prompt combining user question with retrieved documents
        
        Args:
            user_question: User's original question
            retrieved_documents: List of relevant documents from vector search
            
        Returns:
            Formatted prompt string
        """
        if not retrieved_documents:
            return f"""
**سؤال المستخدم:** {user_question}

**الوثائق المتاحة:** لا توجد وثائق ذات صلة

يرجى الإجابة وفقاً للقواعد المحددة في التعليمات.
"""
        
        documents_text = ""
        for i, doc in enumerate(retrieved_documents, 1):
            documents_text += f"""
**الوثيقة {i}:**
**العنوان:** {doc.get('title', 'غير متوفر')}
**المحتوى:** {doc.get('content', '')}...
**درجة التطابق:** {doc.get('score', 0):.3f}

---
"""
        
        rag_prompt = f"""
**سؤال المستخدم:** {user_question}

**الوثائق ذات الصلة من منصة الطبي:**
{documents_text}

يرجى الإجابة على سؤال المستخدم بناءً على المعلومات الموجودة في الوثائق أعلاه فقط. اتبع جميع القواعد المحددة في التعليمات.
"""
        
        return rag_prompt
    
    def generate(
        self,
        user_question: str,
        retrieved_documents: List[Dict[str, Any]],
        conversation_history: List[Dict[str, str]],
        is_medical: bool = True,
        medical_info: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        Generate response using OpenAI with RAG
        
        Args:
            user_question: Original user question
            retrieved_documents: Documents from vector search
            conversation_history: Previous conversation messages
            is_medical: Whether query is medical (from classification)
            medical_info: Additional medical classification info
            
        Returns:
            Dictionary with response and metadata
        """
        try:
            # If not medical, return early
            if not is_medical:
                return {
                    "response": NON_MEDICAL_RESPONSE,
                    "model_used": self.model,
                    "response_time": 0.0,
                    "tokens_used": 0,
                    "documents_used": 0,
                    "skipped_rag": True,
                    "success": True,
                    **(medical_info if medical_info else {})
                }
            
            # Create RAG prompt
            user_prompt = self.create_rag_prompt(user_question, retrieved_documents)
            
            # Build messages with conversation history using cache-optimized structure
            # This ensures the static system prompt is cached by OpenAI
            messages = self.cache_manager.create_messages_with_cache(
                system_prompt=self.system_prompt,
                user_prompt=user_prompt,
                conversation_history=conversation_history,
                max_history=8
            )
            
            # Generate response
            start_time = time.time()
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                max_tokens=1000,
                temperature=0.1,
                top_p=0.9,
                frequency_penalty=0.0,
                presence_penalty=0.0
            )
            
            end_time = time.time()
            
            # Update cache metrics
            self.cache_manager.update_metrics(response)
            
            # Track token usage and cost
            if self.token_tracker:
                self.token_tracker.track_api_call(
                    response, 
                    call_type="generation", 
                    model=self.model
                )
            
            ai_response = response.choices[0].message.content
            
            result = {
                "response": ai_response,
                "model_used": self.model,
                "response_time": end_time - start_time,
                "tokens_used": response.usage.total_tokens,
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens,
                "documents_used": len(retrieved_documents),
                "skipped_rag": False,
                "success": True
            }
            
            # Add cache information if available
            if hasattr(response.usage, 'prompt_tokens_details'):
                details = response.usage.prompt_tokens_details
                if hasattr(details, 'cached_tokens'):
                    result["cached_tokens"] = details.cached_tokens
            
            # Add medical classification info if available
            if medical_info:
                result.update(medical_info)
            
            return result
        
        except Exception as e:
            return {
                "response": ERROR_RESPONSE,
                "error": str(e),
                "success": False
            }
    
    def get_cache_metrics(self) -> Dict[str, Any]:
        """
        Get prompt caching metrics
        
        Returns:
            Dictionary with caching statistics
        """
        metrics = self.cache_manager.get_metrics_summary()
        return metrics if metrics else {}
