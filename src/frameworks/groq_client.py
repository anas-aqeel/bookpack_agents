"""
Groq API client for the OneHourBook system.
"""
import asyncio
import json
import os
import time
from typing import Dict, List, Optional, Any, Union
import httpx
import logging
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class RateLimiter:
    """Simple rate limiter for API calls."""
    requests_per_minute: int = 30
    tokens_per_minute: int = 30000
    
    def __post_init__(self):
        self.request_times: List[float] = []
        self.token_counts: List[tuple[float, int]] = []
    
    async def wait_if_needed(self, estimated_tokens: int = 1000):
        """Wait if we would exceed rate limits."""
        now = time.time()
        
        # Clean old entries (older than 1 minute)
        cutoff = now - 60
        self.request_times = [t for t in self.request_times if t > cutoff]
        self.token_counts = [(t, tokens) for t, tokens in self.token_counts if t > cutoff]
        
        # Check request rate limit
        if len(self.request_times) >= self.requests_per_minute:
            wait_time = 60 - (now - self.request_times[0])
            if wait_time > 0:
                logger.info(f"Rate limit reached, waiting {wait_time:.2f} seconds")
                await asyncio.sleep(wait_time)
        
        # Check token rate limit 
        total_tokens = sum(tokens for _, tokens in self.token_counts)
        if total_tokens + estimated_tokens > self.tokens_per_minute:
            wait_time = 60 - (now - self.token_counts[0][0])
            if wait_time > 0:
                logger.info(f"Token limit reached, waiting {wait_time:.2f} seconds")
                await asyncio.sleep(wait_time)
        
        # Record this request
        self.request_times.append(now)
        self.token_counts.append((now, estimated_tokens))


class GroqClient:
    """
    Client for interacting with the Groq API.
    
    Supports multiple models including:
    - llama-3.3-70b-versatile
    - mixtral-8x7b-32768
    - gemma2-9b-it
    - And other Groq-supported models
    """
    
    # Available Groq models
    AVAILABLE_MODELS = {
        # Groq Compound models
        "groq/compound": {"max_tokens": 32768, "context_window": 70000},
        "groq/compound-mini": {"max_tokens": 32768, "context_window": 70000},
        
        # Llama models
        "llama-3.1-8b-instant": {"max_tokens": 8192, "context_window": 6000},
        "llama-3.3-70b-versatile": {"max_tokens": 32768, "context_window": 12000},
        
        # Meta Llama models
        "meta-llama/llama-4-maverick-17b-128e-instruct": {"max_tokens": 32768, "context_window": 6000},
        "meta-llama/llama-4-scout-17b-16e-instruct": {"max_tokens": 32768, "context_window": 30000},
        "meta-llama/llama-guard-4-12b": {"max_tokens": 8192, "context_window": 15000},
        "meta-llama/llama-prompt-guard-2-22m": {"max_tokens": 8192, "context_window": 15000},
        "meta-llama/llama-prompt-guard-2-86m": {"max_tokens": 8192, "context_window": 15000},
        
        # Moonshot AI models
        "moonshotai/kimi-k2-instruct": {"max_tokens": 8192, "context_window": 10000},
        "moonshotai/kimi-k2-instruct-0905": {"max_tokens": 8192, "context_window": 10000},
        
        # OpenAI models (hosted on Groq)
        "openai/gpt-oss-120b": {"max_tokens": 32768, "context_window": 8000},
        "openai/gpt-oss-20b": {"max_tokens": 32768, "context_window": 8000},
        
        # PlayAI
        "playai-tts": {"max_tokens": 4096, "context_window": 1200},
        
        # Legacy models (keeping for backward compatibility)
        "llama-3.1-70b-versatile": {"max_tokens": 32768, "context_window": 131072},
        "mixtral-8x7b-32768": {"max_tokens": 32768, "context_window": 32768},
        "gemma2-9b-it": {"max_tokens": 8192, "context_window": 8192},
        "gemma-7b-it": {"max_tokens": 8192, "context_window": 8192}
    }
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = "llama-3.3-70b-versatile",
        base_url: str = "https://api.groq.com/openai/v1",
        max_retries: int = 3,
        timeout: int = 60,
        rate_limiter: Optional[RateLimiter] = None
    ):
        self.api_key = api_key or os.getenv("GROQ_API_KEY")
        if not self.api_key:
            raise ValueError("GROQ_API_KEY environment variable required")
            
        # Validate model
        if model not in self.AVAILABLE_MODELS:
            logger.warning(f"Model {model} not in known models list. Available: {list(self.AVAILABLE_MODELS.keys())}")
            
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.max_retries = max_retries
        self.timeout = timeout
        self.rate_limiter = rate_limiter or RateLimiter()
        
        self.client = httpx.AsyncClient(
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            },
            timeout=timeout
        )
    
    def get_model_info(self, model_name: Optional[str] = None) -> Dict[str, Any]:
        """Get information about a model."""
        model_name = model_name or self.model
        return self.AVAILABLE_MODELS.get(model_name, {
            "max_tokens": 8192,
            "context_window": 32768
        })
    
    def list_available_models(self) -> List[str]:
        """List all available models."""
        return list(self.AVAILABLE_MODELS.keys())
    
    def set_model(self, model: str) -> None:
        """Change the current model."""
        if model not in self.AVAILABLE_MODELS:
            logger.warning(f"Model {model} not in known models list")
        self.model = model
        logger.info(f"Model changed to: {model}")
    
    async def complete(
        self,
        prompt: str,
        system: Optional[str] = None,
        tools: Optional[List[Dict]] = None,
        json_schema: Optional[Dict] = None,
        max_tokens: int = 4096,
        temperature: float = 0.1,
        model: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Generate a completion using the Groq API.
        
        Args:
            prompt: User prompt
            system: System message (optional)
            tools: Function calling tools (optional - not all models support)
            json_schema: Schema for structured output (optional)  
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature
            model: Override default model for this request
            **kwargs: Additional API parameters
            
        Returns:
            API response dictionary
        """
        # Use specified model or default
        current_model = model or self.model
        
        # Get model constraints
        model_info = self.get_model_info(current_model)
        max_allowed_tokens = model_info.get("max_tokens", 8192)
        max_tokens = min(max_tokens, max_allowed_tokens)
        
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        
        payload = {
            "model": current_model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
            **kwargs
        }
        
        # Note: Not all Groq models support tools/function calling
        if tools and current_model in ["llama-3.3-70b-versatile", "llama-3.1-70b-versatile"]:
            payload["tools"] = tools
            
        if json_schema:
            # Groq uses response_format for JSON mode
            payload["response_format"] = {"type": "json_object"}
        
        # Estimate tokens for rate limiting
        estimated_tokens = len(prompt.split()) * 1.3  # Rough estimate
        
        for attempt in range(self.max_retries):
            try:
                await self.rate_limiter.wait_if_needed(int(estimated_tokens))
                
                response = await self.client.post(
                    f"{self.base_url}/chat/completions",
                    json=payload
                )
                response.raise_for_status()
                
                return response.json()
                
            except httpx.HTTPStatusError as e:
                if e.response.status_code == 429:  # Rate limited
                    wait_time = 2 ** attempt
                    logger.warning(f"Rate limited, waiting {wait_time} seconds")
                    await asyncio.sleep(wait_time)
                    continue
                elif e.response.status_code >= 500 and attempt < self.max_retries - 1:
                    wait_time = 2 ** attempt
                    logger.warning(f"Server error {e.response.status_code}, retrying in {wait_time} seconds")
                    await asyncio.sleep(wait_time)
                    continue
                else:
                    logger.error(f"HTTP error {e.response.status_code}: {e.response.text}")
                    raise
                    
            except Exception as e:
                if attempt < self.max_retries - 1:
                    wait_time = 2 ** attempt
                    logger.warning(f"Request failed: {e}, retrying in {wait_time} seconds")
                    await asyncio.sleep(wait_time)
                    continue
                else:
                    logger.error(f"Request failed after {self.max_retries} attempts: {e}")
                    raise
        
        raise Exception(f"Failed to complete request after {self.max_retries} attempts")
    
    async def complete_structured(
        self,
        prompt: str,
        system: Optional[str] = None,
        schema: Optional[Dict] = None,
        **kwargs
    ) -> Union[Dict, str]:
        """
        Generate a structured completion that conforms to a JSON schema.
        
        Args:
            prompt: User prompt
            system: System message
            schema: Pydantic model or JSON schema dict
            **kwargs: Additional completion parameters
            
        Returns:
            Parsed JSON object or raw text if parsing fails
        """
        response = await self.complete(
            prompt=prompt,
            system=system,
            json_schema=schema,
            **kwargs
        )
        
        content = response["choices"][0]["message"]["content"]
        
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            logger.warning("Failed to parse JSON response, returning raw text")
            return content
    
    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()
    
    async def __aenter__(self):
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()


# Singleton instance for global use
_groq_client: Optional[GroqClient] = None


def get_groq_client(**kwargs) -> GroqClient:
    """Get a singleton Groq client instance."""
    global _groq_client
    if _groq_client is None:
        _groq_client = GroqClient(**kwargs)
    return _groq_client


async def simple_complete(prompt: str, system: Optional[str] = None, **kwargs) -> str:
    """
    Simple wrapper for single completions.
    
    Args:
        prompt: User prompt
        system: System message
        **kwargs: Additional parameters
        
    Returns:
        Generated text content
    """
    client = get_groq_client()
    response = await client.complete(prompt=prompt, system=system, **kwargs)
    return response["choices"][0]["message"]["content"]