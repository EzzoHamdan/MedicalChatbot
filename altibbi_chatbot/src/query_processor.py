"""
Query Processor
Implements Layer B: Refines queries based on conversation context
"""

from typing import Dict, Any, List, Optional
from openai import OpenAI

from config.constants import (
    QUERY_REFINEMENT_PROMPT,
    MAX_RECENT_QUESTIONS,
    MAX_QUERY_LENGTH,
    MIN_QUERY_LENGTH
)
from .medical_classifier import MedicalClassifier
from utils.prompt_cache import get_cache_manager
from utils.token_tracker import TokenTracker


class QueryProcessor:
    """Handles query refinement and context integration"""
    
    def __init__(
        self, 
        client: OpenAI, 
        classifier: MedicalClassifier, 
        model: str = "gpt-4o-mini",
        token_tracker: Optional[TokenTracker] = None
    ):
        self.client = client
        self.classifier = classifier
        self.model = model
        self.cache_manager = get_cache_manager(enable_metrics=True)
        self.token_tracker = token_tracker
    
    def refine_query(
        self, 
        user_question: str, 
        conversation_history: List[Dict[str, str]]
    ) -> Dict[str, Any]:
        """
        Refine query with medical relevance check.
        
        IMPORTANT: Checks if query is medical BEFORE refining to save LLM calls.
        
        Args:
            user_question: Current user question
            conversation_history: List of previous conversation messages
            
        Returns:
            Dictionary with refined query and medical classification
        """
        # Step 1: Check if original query is medical FIRST (before refinement)
        # This saves an LLM call if the query is non-medical
        medical_check = self.classifier.classify(user_question)
        
        # If not medical, return immediately without refinement
        if not medical_check["is_medical"]:
            return {
                "refined_query": user_question,
                "original_query": user_question,
                "was_refined": False,
                "is_medical": False,
                "confidence": medical_check["confidence"],
                "reason": medical_check["reason"]
            }
        
        # Step 2: If medical, proceed with refinement (only if there's conversation history)
        
        # If no history, just return the original query (already checked as medical)
        if not conversation_history:
            return {
                "refined_query": user_question,
                "original_query": user_question,
                "was_refined": False,
                "is_medical": True,
                "confidence": medical_check["confidence"],
                "reason": medical_check["reason"]
            }
        
        # Extract previous user questions from history
        user_questions = []
        for i in range(0, len(conversation_history), 2):
            if i < len(conversation_history) and conversation_history[i]['role'] == 'user':
                user_questions.append(conversation_history[i]['content'])
        
        recent_questions = user_questions[-MAX_RECENT_QUESTIONS:] if len(user_questions) > MAX_RECENT_QUESTIONS else user_questions
        
        if not recent_questions:
            return {
                "refined_query": user_question,
                "original_query": user_question,
                "was_refined": False,
                "is_medical": True,
                "confidence": medical_check["confidence"],
                "reason": medical_check["reason"]
            }
        
        # Build refinement prompt
        previous_questions = "\n".join([f"- {q}" for q in recent_questions])
        
        # Create messages optimized for caching
        messages = self.cache_manager.create_refinement_messages(
            QUERY_REFINEMENT_PROMPT,
            previous_questions,
            user_question
        )
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                max_tokens=200,
                temperature=0.1
            )
            
            # Update cache metrics
            self.cache_manager.update_metrics(response)
            
            # Track token usage and cost
            if self.token_tracker:
                self.token_tracker.track_api_call(
                    response, 
                    call_type="refinement", 
                    model=self.model
                )
            
            refined_query = response.choices[0].message.content.strip()
            
            # Validate refined query
            if len(refined_query) < MIN_QUERY_LENGTH or len(refined_query) > MAX_QUERY_LENGTH:
                refined_query = user_question
            
            # Return with medical classification (already verified as medical from Step 1)
            return {
                "refined_query": refined_query,
                "original_query": user_question,
                "was_refined": refined_query != user_question,
                "is_medical": True,
                "confidence": medical_check["confidence"],
                "reason": medical_check["reason"]
            }
                
        except Exception:
            # If refinement fails, return original query (already verified as medical)
            return {
                "refined_query": user_question,
                "original_query": user_question,
                "was_refined": False,
                "is_medical": True,
                "confidence": medical_check["confidence"],
                "reason": medical_check["reason"]
            }
