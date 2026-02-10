"""
Multi-LLM Provider Module
=========================
Supports OpenAI, Anthropic Claude, and Google Gemini.
Provides a unified interface for text generation, streaming, and cost estimation.
"""

import json
import logging
from abc import ABC, abstractmethod
from typing import AsyncGenerator, Optional

from config import settings

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Cost tables (approximate USD per 1K tokens as of early 2025)
# ---------------------------------------------------------------------------
COST_PER_1K_TOKENS = {
    "openai": {"input": 0.0025, "output": 0.010},       # GPT-4o
    "anthropic": {"input": 0.0003, "output": 0.0015},     # Claude 4.5 Sonnet
    "gemini": {"input": 0.0002, "output": 0.0012},      # Gemini 1.5 Pro
}


# ---------------------------------------------------------------------------
# Abstract Base
# ---------------------------------------------------------------------------
class BaseLLMProvider(ABC):
    """Abstract base class for LLM providers."""

    provider_name: str = ""

    @abstractmethod
    async def generate(
        self,
        prompt: str,
        system_prompt: str = "",
        temperature: float = 0.3,
        max_tokens: int = 2048,
    ) -> str:
        """Generate a text completion."""
        ...

    @abstractmethod
    async def generate_stream(
        self,
        prompt: str,
        system_prompt: str = "",
        temperature: float = 0.3,
        max_tokens: int = 2048,
    ) -> AsyncGenerator[str, None]:
        """Stream a text completion token by token."""
        ...

    def estimate_cost(self, input_tokens: int, output_tokens: int) -> float:
        """Estimate the cost of a request in USD."""
        rates = COST_PER_1K_TOKENS.get(
            self.provider_name, {"input": 0.0025, "output": 0.010}
        )
        return (input_tokens / 1000) * rates["input"] + (
            output_tokens / 1000
        ) * rates["output"]


# ---------------------------------------------------------------------------
# OpenAI Provider
# ---------------------------------------------------------------------------
class OpenAIProvider(BaseLLMProvider):
    """OpenAI GPT provider."""

    provider_name = "openai"

    def __init__(self):
        from openai import AsyncOpenAI
        self.client = AsyncOpenAI(api_key=settings.openai_api_key)
        self.model = settings.openai_model

    async def generate(
        self,
        prompt: str,
        system_prompt: str = "",
        temperature: float = 0.3,
        max_tokens: int = 2048,
    ) -> str:
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        response = await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        return response.choices[0].message.content or ""

    async def generate_stream(
        self,
        prompt: str,
        system_prompt: str = "",
        temperature: float = 0.3,
        max_tokens: int = 2048,
    ) -> AsyncGenerator[str, None]:
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        stream = await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            stream=True,
        )
        async for chunk in stream:
            delta = chunk.choices[0].delta.content
            if delta:
                yield delta


# ---------------------------------------------------------------------------
# Anthropic Claude Provider
# ---------------------------------------------------------------------------
class AnthropicProvider(BaseLLMProvider):
    """Anthropic Claude provider — compatible with SDK >=0.18 and older."""

    provider_name = "anthropic"

    def __init__(self):
        try:
            from anthropic import AsyncAnthropic
            self.client = AsyncAnthropic(api_key=settings.anthropic_api_key)
        except ImportError:
            raise ImportError(
                "anthropic package not installed. Run: pip install anthropic"
            )
        self.model = settings.anthropic_model
        # Detect whether the SDK exposes .messages (>=0.18) or uses legacy API
        self._has_messages = hasattr(self.client, "messages")

    async def generate(
        self,
        prompt: str,
        system_prompt: str = "",
        temperature: float = 0.3,
        max_tokens: int = 2048,
    ) -> str:
        kwargs = {
            "model": self.model,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "messages": [{"role": "user", "content": prompt}],
        }
        if system_prompt:
            kwargs["system"] = system_prompt

        try:
            if self._has_messages:
                response = await self.client.messages.create(**kwargs)
                return response.content[0].text
            else:
                # Legacy SDK fallback — build prompt manually
                full_prompt = ""
                if system_prompt:
                    full_prompt += f"{system_prompt}\n\n"
                full_prompt += prompt
                response = await self.client.completions.create(
                    model=self.model,
                    prompt=f"\n\nHuman: {full_prompt}\n\nAssistant:",
                    max_tokens_to_sample=max_tokens,
                    temperature=temperature,
                )
                return response.completion
        except AttributeError as e:
            logger.error(f"Anthropic SDK attribute error: {e}. Try: pip install --upgrade anthropic")
            raise RuntimeError(
                f"Anthropic SDK incompatible — please upgrade: pip install --upgrade anthropic. Error: {e}"
            )

    async def generate_stream(
        self,
        prompt: str,
        system_prompt: str = "",
        temperature: float = 0.3,
        max_tokens: int = 2048,
    ) -> AsyncGenerator[str, None]:
        kwargs = {
            "model": self.model,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "messages": [{"role": "user", "content": prompt}],
        }
        if system_prompt:
            kwargs["system"] = system_prompt

        try:
            if self._has_messages:
                # Modern SDK — try .stream() first, fall back to create(stream=True)
                try:
                    async with self.client.messages.stream(**kwargs) as stream:
                        async for text in stream.text_stream:
                            yield text
                except AttributeError:
                    response = await self.client.messages.create(**kwargs, stream=True)
                    async for event in response:
                        if hasattr(event, "delta") and hasattr(event.delta, "text"):
                            yield event.delta.text
            else:
                # Legacy SDK fallback
                full_prompt = ""
                if system_prompt:
                    full_prompt += f"{system_prompt}\n\n"
                full_prompt += prompt
                response = await self.client.completions.create(
                    model=self.model,
                    prompt=f"\n\nHuman: {full_prompt}\n\nAssistant:",
                    max_tokens_to_sample=max_tokens,
                    temperature=temperature,
                    stream=True,
                )
                async for event in response:
                    if hasattr(event, "completion"):
                        yield event.completion
        except AttributeError as e:
            logger.error(f"Anthropic SDK streaming error: {e}")
            raise RuntimeError(
                f"Anthropic SDK incompatible — please upgrade: pip install --upgrade anthropic. Error: {e}"
            )


# ---------------------------------------------------------------------------
# Google Gemini Provider
# ---------------------------------------------------------------------------
class GeminiProvider(BaseLLMProvider):
    """Google Gemini provider — robust with error handling."""

    provider_name = "gemini"

    def __init__(self):
        try:
            import google.generativeai as genai
            genai.configure(api_key=settings.google_api_key)
            self.model_name = settings.gemini_model
            self.genai = genai
        except ImportError:
            raise ImportError(
                "google-generativeai not installed. Run: pip install google-generativeai"
            )

    async def generate(
        self,
        prompt: str,
        system_prompt: str = "",
        temperature: float = 0.3,
        max_tokens: int = 2048,
    ) -> str:
        try:
            gen_config = self.genai.types.GenerationConfig(
                temperature=temperature,
                max_output_tokens=max_tokens,
            )
        except (AttributeError, TypeError):
            gen_config = {"temperature": temperature, "max_output_tokens": max_tokens}

        try:
            model = self.genai.GenerativeModel(
                model_name=self.model_name,
                system_instruction=system_prompt if system_prompt else None,
                generation_config=gen_config,
            )
            response = await model.generate_content_async(prompt)
            # Handle blocked / empty responses
            if not response or not response.text:
                return "(No response generated — the model may have blocked the request.)"
            return response.text
        except Exception as e:
            logger.error(f"Gemini generation error: {e}")
            raise RuntimeError(f"Gemini API error: {e}")

    async def generate_stream(
        self,
        prompt: str,
        system_prompt: str = "",
        temperature: float = 0.3,
        max_tokens: int = 2048,
    ) -> AsyncGenerator[str, None]:
        try:
            gen_config = self.genai.types.GenerationConfig(
                temperature=temperature,
                max_output_tokens=max_tokens,
            )
        except (AttributeError, TypeError):
            gen_config = {"temperature": temperature, "max_output_tokens": max_tokens}

        try:
            model = self.genai.GenerativeModel(
                model_name=self.model_name,
                system_instruction=system_prompt if system_prompt else None,
                generation_config=gen_config,
            )
            response = await model.generate_content_async(prompt, stream=True)
            async for chunk in response:
                if chunk.text:
                    yield chunk.text
        except Exception as e:
            logger.error(f"Gemini streaming error: {e}")
            raise RuntimeError(f"Gemini API error: {e}")


# ---------------------------------------------------------------------------
# Unified LLM Provider Wrapper
# ---------------------------------------------------------------------------
class LLMProvider:
    """
    Unified LLM provider that delegates to the configured backend.
    Supports dynamic provider switching and cost estimation.
    """

    _instances: dict[str, BaseLLMProvider] = {}

    def __init__(self, provider: Optional[str] = None):
        self.provider_name = provider or settings.get_active_provider()
        if not self.provider_name:
            raise ValueError(
                "No LLM provider configured. Set at least one API key in .env"
            )
        self._provider = self._get_or_create(self.provider_name)

    @classmethod
    def _get_or_create(cls, name: str) -> BaseLLMProvider:
        if name not in cls._instances:
            factory = {
                "openai": OpenAIProvider,
                "anthropic": AnthropicProvider,
                "gemini": GeminiProvider,
            }
            if name not in factory:
                raise ValueError(f"Unknown provider: {name}")
            try:
                cls._instances[name] = factory[name]()
            except Exception as e:
                logger.error(f"Failed to initialize {name} provider: {e}")
                raise
        return cls._instances[name]

    @classmethod
    def clear_cache(cls):
        """Clear cached provider instances (useful after config changes)."""
        cls._instances.clear()

    async def generate(
        self,
        prompt: str,
        system_prompt: str = "",
        temperature: float = 0.3,
        max_tokens: int = 2048,
    ) -> str:
        """Generate a completion using the active provider."""
        try:
            return await self._provider.generate(
                prompt=prompt,
                system_prompt=system_prompt,
                temperature=temperature,
                max_tokens=max_tokens,
            )
        except Exception as e:
            logger.error(f"LLM generation error ({self.provider_name}): {e}")
            raise

    async def generate_stream(
        self,
        prompt: str,
        system_prompt: str = "",
        temperature: float = 0.3,
        max_tokens: int = 2048,
    ) -> AsyncGenerator[str, None]:
        """Stream a completion using the active provider."""
        try:
            async for chunk in self._provider.generate_stream(
                prompt=prompt,
                system_prompt=system_prompt,
                temperature=temperature,
                max_tokens=max_tokens,
            ):
                yield chunk
        except Exception as e:
            logger.error(f"LLM streaming error ({self.provider_name}): {e}")
            raise

    def estimate_cost(self, input_tokens: int, output_tokens: int) -> float:
        """Estimate cost in USD."""
        return self._provider.estimate_cost(input_tokens, output_tokens)


def get_llm_provider(provider: Optional[str] = None) -> LLMProvider:
    """Factory function to get an LLM provider instance."""
    return LLMProvider(provider=provider)
