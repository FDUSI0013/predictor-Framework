"""
LLM API client for Anthropic Claude.
"""
import json
import hashlib
from typing import Dict, Optional
from dataclasses import dataclass
import logging

from config.settings import settings

logger = logging.getLogger(__name__)

@dataclass
class LLMResponse:
    """Standardized LLM response."""
    content: str
    model: str
    usage: Dict[str, int]
    cached: bool = False

class AnthropicClient:
    """Anthropic Claude API client."""
    
    def __init__(self, api_key: str = None, model: str = None):
        try:
            from anthropic import Anthropic
        except ImportError:
            raise ImportError("Install anthropic: pip install anthropic")
        
        api_key = api_key or settings.ANTHROPIC_API_KEY
        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY is required. Set it in .env or environment.")
        
        self.client = Anthropic(api_key=api_key)
        self.model = model or settings.LLM_MODEL
        self._cache: Dict[str, LLMResponse] = {}
        logger.info(f"Initialized Anthropic client with model: {self.model}")
    
    def generate(
        self, 
        prompt: str, 
        system: str = None,
        max_tokens: int = None,
        temperature: float = None,
        use_cache: bool = True
    ) -> LLMResponse:
        """Generate completion from Claude."""
        cache_key = self._cache_key(prompt, system)
        if use_cache and settings.LLM_CACHE_ENABLED and cache_key in self._cache:
            response = self._cache[cache_key]
            response.cached = True
            logger.debug("Returning cached LLM response")
            return response
        
        messages = [{"role": "user", "content": prompt}]
        
        kwargs = {
            "model": self.model,
            "max_tokens": max_tokens or settings.LLM_MAX_TOKENS,
            "messages": messages,
            "temperature": temperature if temperature is not None else settings.LLM_TEMPERATURE,
        }
        
        if system:
            kwargs["system"] = system
        
        logger.debug(f"Calling LLM with {len(prompt)} char prompt")
        response = self.client.messages.create(**kwargs)
        
        result = LLMResponse(
            content=response.content[0].text,
            model=response.model,
            usage={
                "input_tokens": response.usage.input_tokens,
                "output_tokens": response.usage.output_tokens,
            }
        )
        
        if use_cache and settings.LLM_CACHE_ENABLED:
            self._cache[cache_key] = result
        
        logger.debug(f"LLM response: {result.usage}")
        return result
    
    def generate_json(self, prompt: str, system: str = None, **kwargs) -> Dict:
        """Generate and parse JSON response."""
        response = self.generate(prompt, system, **kwargs)
        content = response.content
        
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0]
        elif "```" in content:
            content = content.split("```")[1].split("```")[0]
        
        return json.loads(content.strip())
    
    def _cache_key(self, prompt: str, system: str) -> str:
        combined = f"{system or ''}:{prompt}"
        return hashlib.sha256(combined.encode()).hexdigest()[:16]
