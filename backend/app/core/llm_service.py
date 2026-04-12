"""
Lightweight LLM service using XAI Grok API via LangChain with caching and cost tracking.
"""
import os
import json
import hashlib
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

try:
    from langchain_xai import ChatXAI
    HAS_LANGCHAIN_XAI = True
except ImportError:
    HAS_LANGCHAIN_XAI = False


class FileCache:
    """Simple file-based cache for LLM responses."""
    
    def __init__(self, cache_dir: Optional[Path] = None):
        if cache_dir is None:
            cache_dir = Path(__file__).parent.parent.parent / "data" / "llm_cache"
        self.cache_dir = cache_dir
        self.cache_dir.mkdir(parents=True, exist_ok=True)
    
    def _get_cache_path(self, cache_key: str) -> Path:
        """Get file path for cache key."""
        return self.cache_dir / f"{cache_key}.json"
    
    def get(self, cache_key: str) -> Optional[str]:
        """Get cached response if not expired."""
        cache_path = self._get_cache_path(cache_key)
        
        if not cache_path.exists():
            return None
        
        try:
            with open(cache_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Check expiration
            expires_at = datetime.fromisoformat(data['expires_at'])
            if datetime.now() > expires_at:
                cache_path.unlink()  # Delete expired cache
                return None
            
            return data['response']
        except Exception as e:
            print(f"Cache read error: {e}")
            return None
    
    def set(self, cache_key: str, response: str, ttl_seconds: int):
        """Cache response with TTL."""
        cache_path = self._get_cache_path(cache_key)
        
        data = {
            'response': response,
            'created_at': datetime.now().isoformat(),
            'expires_at': (datetime.now() + timedelta(seconds=ttl_seconds)).isoformat()
        }
        
        try:
            with open(cache_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            print(f"Cache write error: {e}")
    
    def clear_expired(self):
        """Clear all expired cache entries."""
        for cache_file in self.cache_dir.glob("*.json"):
            try:
                with open(cache_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                expires_at = datetime.fromisoformat(data['expires_at'])
                if datetime.now() > expires_at:
                    cache_file.unlink()
            except Exception:
                pass


class CostTracker:
    """Track LLM usage and costs."""
    
    def __init__(self):
        self.log_file = Path(__file__).parent.parent.parent / "data" / "llm_usage.jsonl"
        self.log_file.parent.mkdir(parents=True, exist_ok=True)
    
    def log_usage(self, task_type: str, tokens: int, cost_usd: float, success: bool = True):
        """Log LLM usage."""
        entry = {
            'timestamp': datetime.now().isoformat(),
            'task_type': task_type,
            'tokens': tokens,
            'cost_usd': cost_usd,
            'success': success
        }
        
        try:
            with open(self.log_file, 'a', encoding='utf-8') as f:
                f.write(json.dumps(entry) + '\n')
        except Exception as e:
            print(f"Cost tracking error: {e}")
    
    def get_daily_cost(self) -> float:
        """Get total cost for today."""
        if not self.log_file.exists():
            return 0.0
        
        today = datetime.now().date()
        total_cost = 0.0
        
        try:
            with open(self.log_file, 'r', encoding='utf-8') as f:
                for line in f:
                    entry = json.loads(line)
                    entry_date = datetime.fromisoformat(entry['timestamp']).date()
                    if entry_date == today and entry.get('success', True):
                        total_cost += entry.get('cost_usd', 0.0)
        except Exception as e:
            print(f"Cost calculation error: {e}")
        
        return total_cost
    
    def get_stats(self, days: int = 7) -> Dict[str, Any]:
        """Get usage statistics for last N days."""
        if not self.log_file.exists():
            return {'total_cost': 0.0, 'total_calls': 0, 'by_task': {}}
        
        cutoff = datetime.now() - timedelta(days=days)
        total_cost = 0.0
        total_calls = 0
        by_task = {}
        
        try:
            with open(self.log_file, 'r', encoding='utf-8') as f:
                for line in f:
                    entry = json.loads(line)
                    entry_time = datetime.fromisoformat(entry['timestamp'])
                    
                    if entry_time > cutoff and entry.get('success', True):
                        total_cost += entry.get('cost_usd', 0.0)
                        total_calls += 1
                        
                        task = entry.get('task_type', 'unknown')
                        if task not in by_task:
                            by_task[task] = {'calls': 0, 'cost': 0.0}
                        by_task[task]['calls'] += 1
                        by_task[task]['cost'] += entry.get('cost_usd', 0.0)
        except Exception as e:
            print(f"Stats calculation error: {e}")
        
        return {
            'total_cost': total_cost,
            'total_calls': total_calls,
            'by_task': by_task,
            'days': days
        }


class LLMService:
    """
    Lightweight LLM service using XAI Grok API via LangChain.
    
    Features:
    - File-based caching for cost optimization
    - Cost tracking and monitoring
    - Graceful fallbacks
    - Rate limiting
    """
    
    # Estimated cost per 1K tokens (adjust based on actual pricing)
    COST_PER_1K_TOKENS = 0.0015  # ~$0.0015 per 1K tokens for Grok
    
    # Cache TTL by task type (seconds)
    CACHE_TTL = {
        'domain_analysis': 7 * 24 * 3600,      # 7 days
        'prediction_explanation': 3600,         # 1 hour
        'feature_suggestion': 30 * 24 * 3600,  # 30 days
        'recommendation': 0,                    # No cache (always fresh)
        'data_quality': 24 * 3600,             # 1 day
        'default': 3600                         # 1 hour
    }
    
    def __init__(self, api_key: Optional[str] = None, daily_limit_usd: float = 10.0):
        self.api_key = api_key or os.getenv('XAI_API_KEY')
        self.daily_limit_usd = daily_limit_usd
        self.client = None
        self.enabled = False
        self.cache = FileCache()
        self.cost_tracker = CostTracker()
        
        if self.api_key and HAS_LANGCHAIN_XAI:
            try:
                self.client = ChatXAI(
                    model='grok-4-fast-reasoning',
                    api_key=self.api_key
                )
                self.enabled = True
                print("✓ LLM Service initialized with XAI Grok (LangChain)")
            except Exception as e:
                print(f"Warning: Could not initialize LLM client: {e}")
        else:
            reason = "missing API key" if not self.api_key else "langchain-xai not installed"
            print(f"Warning: LLM service disabled ({reason})")
    
    def _generate_cache_key(self, prompt: str, task_type: str, model: str) -> str:
        """Generate cache key from prompt and parameters."""
        content = f"{task_type}:{model}:{prompt}"
        return hashlib.md5(content.encode()).hexdigest()
    
    def _estimate_tokens(self, text: str) -> int:
        """Rough token estimation (4 chars ≈ 1 token)."""
        return len(text) // 4
    
    def _check_daily_limit(self) -> bool:
        """Check if daily cost limit is exceeded."""
        daily_cost = self.cost_tracker.get_daily_cost()
        return daily_cost < self.daily_limit_usd
    
    async def generate(
        self,
        prompt: str,
        task_type: str = 'default',
        model: str = 'grok-beta',
        temperature: float = 0.7,
        max_tokens: int = 1000,
        use_cache: bool = True
    ) -> Optional[str]:
        """
        Generate LLM response with caching and cost tracking.
        
        Args:
            prompt: The prompt to send to the LLM
            task_type: Type of task (for caching and tracking)
            model: Model to use
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            use_cache: Whether to use caching
            
        Returns:
            Generated text or None if failed
        """
        if not self.enabled:
            return None
        
        # Check daily limit
        if not self._check_daily_limit():
            print(f"Warning: Daily cost limit (${self.daily_limit_usd}) exceeded")
            return None
        
        # Check cache
        cache_key = self._generate_cache_key(prompt, task_type, model)
        if use_cache:
            cached = self.cache.get(cache_key)
            if cached:
                print(f"✓ Cache hit for {task_type}")
                return cached
        
        # Call LLM using LangChain
        try:
            response = await self.client.ainvoke(prompt)
            result = response.content.strip()
            
            # Track cost (estimate)
            total_tokens = self._estimate_tokens(prompt + result)
            cost = (total_tokens / 1000) * self.COST_PER_1K_TOKENS
            self.cost_tracker.log_usage(task_type, total_tokens, cost, success=True)
            
            # Cache result
            if use_cache:
                ttl = self.CACHE_TTL.get(task_type, self.CACHE_TTL['default'])
                if ttl > 0:
                    self.cache.set(cache_key, result, ttl)
            
            print(f"✓ LLM call successful ({total_tokens} tokens, ${cost:.4f})")
            return result
            
        except Exception as e:
            print(f"LLM generation error: {e}")
            self.cost_tracker.log_usage(task_type, 0, 0.0, success=False)
            return None
    
    def get_usage_stats(self, days: int = 7) -> Dict[str, Any]:
        """Get usage statistics."""
        return self.cost_tracker.get_stats(days)
    
    def clear_cache(self):
        """Clear all cached responses."""
        for cache_file in self.cache.cache_dir.glob("*.json"):
            cache_file.unlink()
        print("✓ Cache cleared")


# Global instance
_llm_service: Optional[LLMService] = None


def get_llm_service() -> LLMService:
    """Get or create the global LLM service instance."""
    global _llm_service
    if _llm_service is None:
        _llm_service = LLMService()
    return _llm_service
