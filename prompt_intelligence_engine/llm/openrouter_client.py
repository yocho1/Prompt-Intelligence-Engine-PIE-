"""
OpenRouter LLM Client
Centralized client for interacting with OpenRouter API.
Supports multiple models with graceful fallback and retry logic.
"""

import os
import time
import json
from typing import Dict, Any, Optional, List
from dataclasses import dataclass
import requests
from enum import Enum


class ModelTier(Enum):
    """Model tier for fallback strategy"""
    PRIMARY = "primary"
    SECONDARY = "secondary"
    FALLBACK = "fallback"


@dataclass
class LLMResponse:
    """Structured LLM response"""
    content: str
    model: str
    tokens_in: int
    tokens_out: int
    latency_ms: float
    cost_usd: Optional[float] = None
    success: bool = True
    error: Optional[str] = None


class OpenRouterClient:
    """
    Production-grade OpenRouter API client.
    
    Features:
    - Automatic retry with exponential backoff
    - Model fallback on failure
    - Token and cost tracking
    - Configurable timeouts and rate limits
    """
    
    # Model configurations with fallback tiers
    MODELS = {
        ModelTier.PRIMARY: [
            "anthropic/claude-3.5-sonnet",
            "openai/gpt-4-turbo",
        ],
        ModelTier.SECONDARY: [
            "anthropic/claude-3-haiku",
            "openai/gpt-3.5-turbo",
        ],
        ModelTier.FALLBACK: [
            "meta-llama/llama-3.1-8b-instruct",
        ]
    }
    
    BASE_URL = "https://openrouter.ai/api/v1/chat/completions"
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        default_model: Optional[str] = None,
        timeout: int = 60,
        max_retries: int = 3,
        enable_fallback: bool = True
    ):
        """
        Initialize OpenRouter client.
        
        Args:
            api_key: OpenRouter API key (reads from OPENROUTER_API_KEY env var if not provided)
            default_model: Default model to use
            timeout: Request timeout in seconds
            max_retries: Maximum number of retries on failure
            enable_fallback: Enable automatic model fallback
        """
        self.api_key = api_key or os.getenv("OPENROUTER_API_KEY")
        if not self.api_key:
            raise ValueError(
                "OpenRouter API key not found. Set OPENROUTER_API_KEY environment variable "
                "or pass api_key parameter."
            )
        
        self.default_model = default_model or self.MODELS[ModelTier.PRIMARY][0]
        self.timeout = timeout
        self.max_retries = max_retries
        self.enable_fallback = enable_fallback
        
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/prompt-intelligence-engine",
            "X-Title": "Prompt Intelligence Engine (PIE)"
        }
    
    def complete(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        top_p: float = 1.0,
        response_format: Optional[Dict[str, str]] = None,
        **kwargs
    ) -> LLMResponse:
        """
        Generate completion from OpenRouter.
        
        Args:
            messages: List of message dictionaries with 'role' and 'content'
            model: Model to use (defaults to configured default)
            temperature: Sampling temperature (0.0 - 2.0)
            max_tokens: Maximum tokens to generate
            top_p: Nucleus sampling parameter
            response_format: Optional format specification (e.g., {"type": "json_object"})
            **kwargs: Additional model-specific parameters
        
        Returns:
            LLMResponse object with completion and metadata
        """
        model = model or self.default_model
        start_time = time.time()
        
        # Try primary model with retries
        response = self._complete_with_retry(
            messages=messages,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
            top_p=top_p,
            response_format=response_format,
            **kwargs
        )
        
        # If primary fails and fallback enabled, try fallback models
        if not response.success and self.enable_fallback:
            response = self._fallback_completion(
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                top_p=top_p,
                response_format=response_format,
                original_error=response.error,
                **kwargs
            )
        
        # Calculate total latency
        response.latency_ms = (time.time() - start_time) * 1000
        
        return response
    
    def _complete_with_retry(
        self,
        messages: List[Dict[str, str]],
        model: str,
        temperature: float,
        max_tokens: Optional[int],
        top_p: float,
        response_format: Optional[Dict[str, str]],
        **kwargs
    ) -> LLMResponse:
        """Execute completion with exponential backoff retry logic."""
        last_error = None
        
        for attempt in range(self.max_retries):
            try:
                return self._execute_request(
                    messages=messages,
                    model=model,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    top_p=top_p,
                    response_format=response_format,
                    **kwargs
                )
            except Exception as e:
                last_error = str(e)
                if attempt < self.max_retries - 1:
                    # Exponential backoff: 1s, 2s, 4s
                    wait_time = 2 ** attempt
                    time.sleep(wait_time)
        
        # All retries failed
        return LLMResponse(
            content="",
            model=model,
            tokens_in=0,
            tokens_out=0,
            latency_ms=0,
            success=False,
            error=f"Failed after {self.max_retries} retries: {last_error}"
        )
    
    def _execute_request(
        self,
        messages: List[Dict[str, str]],
        model: str,
        temperature: float,
        max_tokens: Optional[int],
        top_p: float,
        response_format: Optional[Dict[str, str]],
        **kwargs
    ) -> LLMResponse:
        """Execute single API request to OpenRouter."""
        start_time = time.time()
        
        payload = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "top_p": top_p,
            **kwargs
        }
        
        if max_tokens is not None:
            payload["max_tokens"] = max_tokens
        
        if response_format is not None:
            payload["response_format"] = response_format
        
        response = requests.post(
            self.BASE_URL,
            headers=self.headers,
            json=payload,
            timeout=self.timeout
        )
        
        # Handle HTTP errors
        if response.status_code != 200:
            error_msg = f"HTTP {response.status_code}: {response.text}"
            raise Exception(error_msg)
        
        data = response.json()
        
        # Extract response data
        content = data["choices"][0]["message"]["content"]
        usage = data.get("usage", {})
        tokens_in = usage.get("prompt_tokens", 0)
        tokens_out = usage.get("completion_tokens", 0)
        latency_ms = (time.time() - start_time) * 1000
        
        return LLMResponse(
            content=content,
            model=model,
            tokens_in=tokens_in,
            tokens_out=tokens_out,
            latency_ms=latency_ms,
            success=True
        )
    
    def _fallback_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: float,
        max_tokens: Optional[int],
        top_p: float,
        response_format: Optional[Dict[str, str]],
        original_error: str,
        **kwargs
    ) -> LLMResponse:
        """Try fallback models in order."""
        # Try secondary tier
        for model in self.MODELS[ModelTier.SECONDARY]:
            response = self._complete_with_retry(
                messages=messages,
                model=model,
                temperature=temperature,
                max_tokens=max_tokens,
                top_p=top_p,
                response_format=response_format,
                **kwargs
            )
            if response.success:
                return response
        
        # Try fallback tier
        for model in self.MODELS[ModelTier.FALLBACK]:
            response = self._complete_with_retry(
                messages=messages,
                model=model,
                temperature=temperature,
                max_tokens=max_tokens,
                top_p=top_p,
                response_format=response_format,
                **kwargs
            )
            if response.success:
                return response
        
        # All fallbacks failed
        return LLMResponse(
            content="",
            model="none",
            tokens_in=0,
            tokens_out=0,
            latency_ms=0,
            success=False,
            error=f"All models failed. Original error: {original_error}"
        )
    
    def validate_connection(self) -> bool:
        """Validate API connection with a simple test request."""
        try:
            response = self.complete(
                messages=[{"role": "user", "content": "Hello"}],
                max_tokens=5
            )
            return response.success
        except Exception:
            return False
