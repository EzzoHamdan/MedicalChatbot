"""
Prompt Caching Utility
Implements OpenAI prompt caching for static prompts to reduce token costs and improve response times.

OpenAI automatically caches the system prompt and conversation history when using models 
that support prompt caching (like gpt-4o, gpt-4o-mini). The cache is automatically used 
when the same prefix of messages is sent in subsequent requests.

Benefits:
- Reduces API costs by ~50% for cached tokens
- Faster response times
- No code changes needed after initial setup
"""

from typing import List, Dict, Any, Optional
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)


@dataclass
class CachedPromptMetrics:
    """Metrics for tracking prompt caching efficiency"""
    total_prompt_tokens: int = 0
    cached_prompt_tokens: int = 0
    total_completion_tokens: int = 0
    total_requests: int = 0
    
    @property
    def cache_hit_rate(self) -> float:
        """Calculate the cache hit rate as a percentage"""
        if self.total_prompt_tokens == 0:
            return 0.0
        return (self.cached_prompt_tokens / self.total_prompt_tokens) * 100
    
    @property
    def total_tokens(self) -> int:
        """Total tokens used across all requests"""
        return self.total_prompt_tokens + self.total_completion_tokens
    
    def update_from_response(self, response: Any) -> None:
        """
        Update metrics from an OpenAI API response
        
        Args:
            response: OpenAI API response object
        """
        self.total_requests += 1
        
        if hasattr(response, 'usage'):
            usage = response.usage
            
            # Standard token counts
            self.total_prompt_tokens += getattr(usage, 'prompt_tokens', 0)
            self.total_completion_tokens += getattr(usage, 'completion_tokens', 0)
            
            # Check for cached tokens (if API provides this information)
            # Note: OpenAI may provide this in usage.prompt_tokens_details
            if hasattr(usage, 'prompt_tokens_details'):
                details = usage.prompt_tokens_details
                if hasattr(details, 'cached_tokens'):
                    self.cached_prompt_tokens += details.cached_tokens
    
    def get_summary(self) -> Dict[str, Any]:
        """Get a summary of caching metrics"""
        return {
            "total_requests": self.total_requests,
            "total_prompt_tokens": self.total_prompt_tokens,
            "cached_prompt_tokens": self.cached_prompt_tokens,
            "total_completion_tokens": self.total_completion_tokens,
            "total_tokens": self.total_tokens,
            "cache_hit_rate": f"{self.cache_hit_rate:.2f}%",
            "estimated_cost_savings": self.calculate_cost_savings()
        }
    
    def calculate_cost_savings(self) -> str:
        """
        Calculate estimated cost savings from caching
        Cached tokens typically cost 50% less than regular prompt tokens
        """
        if self.cached_prompt_tokens == 0:
            return "$0.00"
        
        # Approximate pricing for gpt-4o-mini (adjust based on your model)
        # Regular prompt tokens: ~$0.15 per 1M tokens
        # Cached prompt tokens: ~$0.075 per 1M tokens (50% discount)
        regular_cost = (self.cached_prompt_tokens / 1_000_000) * 0.15
        cached_cost = (self.cached_prompt_tokens / 1_000_000) * 0.075
        savings = regular_cost - cached_cost
        
        return f"${savings:.4f}"


class PromptCacheManager:
    """
    Manages prompt caching for OpenAI API calls
    
    OpenAI automatically caches prompts when:
    1. The same system message is reused
    2. The conversation history prefix is identical
    3. The model supports caching (gpt-4o, gpt-4o-mini, etc.)
    
    Best practices:
    - Keep system prompts static and reuse them
    - Place static content at the beginning of messages
    - Use consistent message formatting
    """
    
    def __init__(self, enable_metrics: bool = True):
        """
        Initialize the prompt cache manager
        
        Args:
            enable_metrics: Whether to track caching metrics
        """
        self.metrics = CachedPromptMetrics() if enable_metrics else None
        self._static_prompts_cache: Dict[str, str] = {}
    
    def create_messages_with_cache(
        self,
        system_prompt: str,
        user_prompt: str,
        conversation_history: Optional[List[Dict[str, str]]] = None,
        max_history: int = 8
    ) -> List[Dict[str, str]]:
        """
        Create a messages list optimized for prompt caching
        
        OpenAI caches based on the prefix of the messages array.
        To maximize cache hits:
        1. System message comes first (most static)
        2. Conversation history follows (changes less frequently)
        3. Current user message comes last (always changes)
        
        Args:
            system_prompt: Static system prompt (will be cached)
            user_prompt: Current user query (not cached)
            conversation_history: Previous conversation messages
            max_history: Maximum number of history messages to include
            
        Returns:
            List of message dictionaries formatted for OpenAI API
        """
        messages = [{"role": "system", "content": system_prompt}]
        
        # Add conversation history (helps with context and can be partially cached)
        if conversation_history:
            # Take the most recent messages up to max_history
            recent_history = conversation_history[-max_history:] if len(conversation_history) > max_history else conversation_history
            messages.extend(recent_history)
        
        # Add current user message (this always changes, so won't be cached)
        messages.append({"role": "user", "content": user_prompt})
        
        return messages
    
    def create_classification_messages(
        self,
        classification_prompt: str,
        query: str
    ) -> List[Dict[str, str]]:
        """
        Create messages for medical classification
        
        For classification tasks, we use a single user message with the prompt
        embedded. This is less optimal for caching but works well for short,
        independent classification tasks.
        
        Args:
            classification_prompt: Template prompt for classification
            query: User query to classify
            
        Returns:
            List of message dictionaries
        """
        # Format the prompt with the query
        formatted_prompt = classification_prompt.format(query=query)
        
        return [{"role": "user", "content": formatted_prompt}]
    
    def create_refinement_messages(
        self,
        refinement_prompt: str,
        previous_questions: str,
        current_question: str
    ) -> List[Dict[str, str]]:
        """
        Create messages for query refinement
        
        Args:
            refinement_prompt: Template prompt for refinement
            previous_questions: Formatted string of previous questions
            current_question: Current user question
            
        Returns:
            List of message dictionaries
        """
        formatted_prompt = refinement_prompt.format(
            previous_questions=previous_questions,
            current_question=current_question
        )
        
        return [{"role": "user", "content": formatted_prompt}]
    
    def update_metrics(self, response: Any) -> None:
        """
        Update caching metrics from an API response
        
        Args:
            response: OpenAI API response object
        """
        if self.metrics:
            self.metrics.update_from_response(response)
            
            # Log cache performance periodically
            if self.metrics.total_requests % 10 == 0:
                logger.info(
                    f"Prompt cache stats - Requests: {self.metrics.total_requests}, "
                    f"Cache hit rate: {self.metrics.cache_hit_rate:.1f}%, "
                    f"Estimated savings: {self.metrics.calculate_cost_savings()}"
                )
    
    def get_metrics_summary(self) -> Optional[Dict[str, Any]]:
        """Get a summary of caching metrics"""
        return self.metrics.get_summary() if self.metrics else None
    
    def reset_metrics(self) -> None:
        """Reset all metrics to zero"""
        if self.metrics:
            self.metrics = CachedPromptMetrics()


# Global cache manager instance
_global_cache_manager: Optional[PromptCacheManager] = None


def get_cache_manager(enable_metrics: bool = True) -> PromptCacheManager:
    """
    Get the global prompt cache manager instance
    
    Args:
        enable_metrics: Whether to enable metrics tracking
        
    Returns:
        PromptCacheManager instance
    """
    global _global_cache_manager
    if _global_cache_manager is None:
        _global_cache_manager = PromptCacheManager(enable_metrics=enable_metrics)
    return _global_cache_manager
