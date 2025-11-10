"""
Medical Query Classifier
Implements Layer A: Determines if a query is medical-related
"""

import json
from typing import Dict, Any, Optional
from openai import OpenAI

from config.constants import MEDICAL_CLASSIFICATION_PROMPT
from utils.prompt_cache import get_cache_manager
from utils.token_tracker import TokenTracker


class MedicalClassifier:
    """Classifies queries as medical or non-medical"""
    
    def __init__(
        self, 
        client: OpenAI, 
        model: str = "gpt-4o-mini",
        token_tracker: Optional[TokenTracker] = None
    ):
        self.client = client
        self.model = model
        self.cache_manager = get_cache_manager(enable_metrics=True)
        self.token_tracker = token_tracker
    
    def classify(self, query: str) -> Dict[str, Any]:
        """
        Determine if a query is medical-related or not.
        
        Args:
            query: User's question to classify
            
        Returns:
            Dictionary with 'is_medical', 'confidence', and 'reason'
        """
        # Create messages optimized for caching
        messages = self.cache_manager.create_classification_messages(
            MEDICAL_CLASSIFICATION_PROMPT, 
            query
        )
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                max_tokens=150,
                temperature=0.2
            )
            
            # Update cache metrics
            self.cache_manager.update_metrics(response)
            
            # Track token usage and cost
            if self.token_tracker:
                self.token_tracker.track_api_call(
                    response, 
                    call_type="classification", 
                    model=self.model
                )
            
            result_text = response.choices[0].message.content.strip()
            result = json.loads(result_text)
            
            return {
                "is_medical": result.get("is_medical", False),
                "confidence": result.get("confidence", 0.0),
                "reason": result.get("reason", "")
            }
            
        except Exception as e:
            # Safe fallback: treat as medical to avoid blocking valid queries
            return {
                "is_medical": True,
                "confidence": 0.5,
                "reason": f"تعذر التصنيف، تم اعتباره طبياً احتياطياً: {str(e)}"
            }
