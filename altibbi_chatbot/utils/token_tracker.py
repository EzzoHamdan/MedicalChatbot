"""
Token Usage and Cost Tracker
Tracks token usage and costs across all AI calls in the chatbot pipeline.

Pricing (GPT-4o-mini per 1M tokens):
- Input: $0.15
- Cached: $0.075
- Output: $0.60
"""

from typing import Dict, Any, Optional
from dataclasses import dataclass, field, asdict


@dataclass
class TokenUsage:
    """Detailed token usage breakdown"""
    input_tokens: int = 0
    output_tokens: int = 0
    cached_tokens: int = 0
    
    @property
    def total_tokens(self) -> int:
        """Total tokens used (input + output, cached counted as input)"""
        return self.input_tokens + self.output_tokens
    
    @property
    def uncached_input_tokens(self) -> int:
        """Input tokens that were not cached"""
        return max(0, self.input_tokens - self.cached_tokens)
    
    def to_dict(self) -> Dict[str, int]:
        """Convert to dictionary"""
        return {
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "cached_tokens": self.cached_tokens,
            "total_tokens": self.total_tokens
        }


@dataclass
class CostBreakdown:
    """Cost breakdown by token type"""
    input_cost: float = 0.0
    cached_cost: float = 0.0
    output_cost: float = 0.0
    
    @property
    def total_cost(self) -> float:
        """Total cost in USD"""
        return self.input_cost + self.cached_cost + self.output_cost
    
    def to_dict(self) -> Dict[str, float]:
        """Convert to dictionary"""
        return {
            "input_cost": round(self.input_cost, 6),
            "cached_cost": round(self.cached_cost, 6),
            "output_cost": round(self.output_cost, 6),
            "total_cost": round(self.total_cost, 6)
        }


@dataclass
class CallStats:
    """Statistics for a single AI call"""
    call_type: str  # 'classification', 'refinement', 'generation'
    tokens: TokenUsage = field(default_factory=TokenUsage)
    cost: CostBreakdown = field(default_factory=CostBreakdown)
    model: str = "gpt-4o-mini"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "call_type": self.call_type,
            "model": self.model,
            "tokens": self.tokens.to_dict(),
            "cost": self.cost.to_dict()
        }


class TokenTracker:
    """
    Centralized token usage and cost tracker for the entire chatbot pipeline.
    
    Tracks tokens across:
    - Medical classification (Layer A)
    - Query refinement (Layer B)
    - Response generation (Layer C)
    
    Pricing (per 1M tokens):
    - Input: $0.15
    - Cached: $0.075
    - Output: $0.60
    """
    
    # (per 1M tokens)
    PRICE_INPUT = 0.15
    PRICE_CACHED = 0.075
    PRICE_OUTPUT = 0.60
    
    def __init__(self):
        """Initialize token tracker"""
        self.calls: list[CallStats] = []
        self.total_usage = TokenUsage()
        self.total_cost = CostBreakdown()
    
    def track_api_call(
        self,
        response: Any,
        call_type: str,
        model: str = "gpt-4o-mini"
    ) -> CallStats:
        """
        Track token usage and cost from an OpenAI API response.
        
        Args:
            response: OpenAI API response object
            call_type: Type of call ('classification', 'refinement', 'generation')
            model: Model name used
            
        Returns:
            CallStats object with tracked information
        """
        call_stats = CallStats(call_type=call_type, model=model)
        
        if not hasattr(response, 'usage'):
            return call_stats
        
        usage = response.usage
        
        # Extract token counts
        prompt_tokens = getattr(usage, 'prompt_tokens', 0)
        completion_tokens = getattr(usage, 'completion_tokens', 0)
        cached_tokens = 0
        
        # Check for cached tokens
        if hasattr(usage, 'prompt_tokens_details'):
            details = usage.prompt_tokens_details
            if hasattr(details, 'cached_tokens'):
                cached_tokens = details.cached_tokens
        
        # Update call stats
        call_stats.tokens.input_tokens = prompt_tokens
        call_stats.tokens.output_tokens = completion_tokens
        call_stats.tokens.cached_tokens = cached_tokens
        
        # Calculate costs
        uncached_input = call_stats.tokens.uncached_input_tokens
        call_stats.cost.input_cost = (uncached_input / 1_000_000) * self.PRICE_INPUT
        call_stats.cost.cached_cost = (cached_tokens / 1_000_000) * self.PRICE_CACHED
        call_stats.cost.output_cost = (completion_tokens / 1_000_000) * self.PRICE_OUTPUT
        
        # Update totals
        self.total_usage.input_tokens += prompt_tokens
        self.total_usage.output_tokens += completion_tokens
        self.total_usage.cached_tokens += cached_tokens
        
        self.total_cost.input_cost += call_stats.cost.input_cost
        self.total_cost.cached_cost += call_stats.cost.cached_cost
        self.total_cost.output_cost += call_stats.cost.output_cost
        
        # Store call stats
        self.calls.append(call_stats)
        
        return call_stats
    
    def get_summary(self) -> Dict[str, Any]:
        """
        Get a comprehensive summary of all tracked calls.
        
        Returns:
            Dictionary with detailed breakdown and totals
        """
        return {
            "total_calls": len(self.calls),
            "calls_breakdown": {
                "classification": sum(1 for c in self.calls if c.call_type == "classification"),
                "refinement": sum(1 for c in self.calls if c.call_type == "refinement"),
                "generation": sum(1 for c in self.calls if c.call_type == "generation")
            },
            "total_tokens": self.total_usage.to_dict(),
            "total_cost": self.total_cost.to_dict(),
            "calls_detail": [call.to_dict() for call in self.calls]
        }
    
    def get_stats_for_db(self) -> Dict[str, Any]:
        """
        Get stats formatted for MongoDB storage.
        
        Returns:
            Dictionary formatted for database storage
        """
        return {
            "total_calls": len(self.calls),
            "tokens": {
                "input_tokens": self.total_usage.input_tokens,
                "output_tokens": self.total_usage.output_tokens,
                "cached_tokens": self.total_usage.cached_tokens,
                "total_tokens": self.total_usage.total_tokens
            },
            "cost": {
                "input_cost": round(self.total_cost.input_cost, 6),
                "cached_cost": round(self.total_cost.cached_cost, 6),
                "output_cost": round(self.total_cost.output_cost, 6),
                "total_cost": round(self.total_cost.total_cost, 6)
            },
            "breakdown": {
                "classification_calls": sum(1 for c in self.calls if c.call_type == "classification"),
                "refinement_calls": sum(1 for c in self.calls if c.call_type == "refinement"),
                "generation_calls": sum(1 for c in self.calls if c.call_type == "generation")
            }
        }
    
    def reset(self):
        """Reset all tracked data"""
        self.calls = []
        self.total_usage = TokenUsage()
        self.total_cost = CostBreakdown()
    
    @property
    def cache_hit_rate(self) -> float:
        """Calculate cache hit rate as percentage"""
        if self.total_usage.input_tokens == 0:
            return 0.0
        return (self.total_usage.cached_tokens / self.total_usage.input_tokens) * 100
    
    @property
    def estimated_savings(self) -> float:
        """Calculate estimated savings from caching in USD"""
        if self.total_usage.cached_tokens == 0:
            return 0.0
        
        # Cost if cached tokens were charged as regular input
        without_cache = (self.total_usage.cached_tokens / 1_000_000) * self.PRICE_INPUT
        # Actual cost with cache discount
        with_cache = (self.total_usage.cached_tokens / 1_000_000) * self.PRICE_CACHED
        
        return round(without_cache - with_cache, 6)


def create_tracker() -> TokenTracker:
    """
    Factory function to create a new TokenTracker instance.
    
    Returns:
        New TokenTracker instance
    """
    return TokenTracker()
