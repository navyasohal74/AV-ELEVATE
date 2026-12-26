"""Official Google Gemini API client wrapper using `google-genai`.

Reads GEMINI_API_KEY exclusively from backend/.env via Pydantic settings.
Never exposes keys to callers/frontend and never logs sensitive prompts or keys.
Never silently fabricates answers when unconfigured or failing.
"""

import logging
import time
from typing import Any

from fastapi import HTTPException, status

from app.core.config import get_settings

logger = logging.getLogger("avelevate.gemini")


class GeminiError(HTTPException):
    """Structured HTTP error raised on Gemini configuration or runtime failures."""


def _get_client():
    settings = get_settings()
    api_key = (settings.gemini_api_key or "").strip()
    if not api_key:
        raise GeminiError(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Gemini API is not configured. Set GEMINI_API_KEY in backend/.env "
                "and restart the backend server."
            ),
        )
    try:
        from google import genai
        from google.genai import types

        return genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(timeout=settings.gemini_timeout_seconds * 1000),
        )
    except Exception as exc:
        logger.error("gemini.client_init_failed error_type=%s", type(exc).__name__)
        raise GeminiError(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Failed to initialise Gemini client: {type(exc).__name__}",
        ) from exc


def is_gemini_configured() -> bool:
    return bool((get_settings().gemini_api_key or "").strip())


def list_available_models() -> dict[str, list[str]]:
    """Inspect models accessible to the configured key without exposing the key."""
    client = _get_client()
    chat_models: list[str] = []
    embed_models: list[str] = []
    try:
        for model in client.models.list():
            name = getattr(model, "name", "") or ""
            methods = getattr(model, "supported_actions", None) or []
            short = name.replace("models/", "")
            if "embedContent" in methods or "embed" in short.lower():
                embed_models.append(short)
            if "generateContent" in methods or ("gemini" in short.lower() and "embed" not in short.lower()):
                chat_models.append(short)
    except Exception as exc:
        logger.error("gemini.list_models_failed error_type=%s", type(exc).__name__)
        raise _map_runtime_error(exc, "list_models") from exc
    return {"chat_models": sorted(set(chat_models)), "embedding_models": sorted(set(embed_models))}


def _map_runtime_error(exc: Exception, operation: str) -> GeminiError:
    msg = str(exc)
    low = msg.lower()
    if "api_key_invalid" in low or "api key not valid" in low or "401" in low or "unauthenticated" in low:
        return GeminiError(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="GEMINI_API_KEY was rejected by the Gemini API. Verify your key in backend/.env.",
        )
    if "429" in low or "quota" in low or "resource_exhausted" in low:
        return GeminiError(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Gemini API rate limit or quota reached. Please try again shortly.",
        )
    if "timeout" in low or "deadline" in low:
        return GeminiError(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail=f"Gemini API request timed out during {operation}.",
        )
    if "not found" in low or "404" in low:
        return GeminiError(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Configured Gemini model is unavailable for {operation}. Check GEMINI_CHAT_MODEL / GEMINI_EMBEDDING_MODEL in backend/.env.",
        )
    return GeminiError(
        status_code=status.HTTP_502_BAD_GATEWAY,
        detail=f"Gemini API error during {operation}: {type(exc).__name__}",
    )


def embed_texts(texts: list[str], task_type: str = "RETRIEVAL_DOCUMENT") -> list[list[float]]:
    """Generate vector embeddings for one or more texts via Gemini."""
    if not texts:
        return []
    settings = get_settings()
    client = _get_client()
    started = time.perf_counter()
    try:
        from google.genai import types

        response = client.models.embed_content(
            model=settings.gemini_embedding_model,
            contents=texts,
            config=types.EmbedContentConfig(task_type=task_type),
        )
        embeddings = [list(e.values) for e in (response.embeddings or [])]
        elapsed_ms = int((time.perf_counter() - started) * 1000)
        logger.info(
            "gemini.embed model=%s count=%d latency_ms=%d status=ok",
            settings.gemini_embedding_model,
            len(embeddings),
            elapsed_ms,
        )
        if len(embeddings) != len(texts):
            raise GeminiError(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Gemini embedding response count did not match input count.",
            )
        return embeddings
    except GeminiError:
        raise
    except Exception as exc:
        elapsed_ms = int((time.perf_counter() - started) * 1000)
        logger.error(
            "gemini.embed model=%s latency_ms=%d status=error error_type=%s",
            settings.gemini_embedding_model,
            elapsed_ms,
            type(exc).__name__,
        )
        raise _map_runtime_error(exc, "embedding") from exc


def generate_grounded_response(
    *,
    system_instruction: str,
    user_prompt: str,
    temperature: float = 0.2,
) -> dict[str, Any]:
    """Call Gemini chat generation with system instruction and low temperature for grounding."""
    settings = get_settings()
    client = _get_client()
    started = time.perf_counter()
    from google.genai import types

    last_exc: Exception | None = None
    for attempt in range(3):
        try:
            response = client.models.generate_content(
                model=settings.gemini_chat_model,
                contents=user_prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    temperature=temperature,
                ),
            )
            text = (response.text or "").strip()
            usage = getattr(response, "usage_metadata", None)
            prompt_tokens = getattr(usage, "prompt_token_count", None) if usage else None
            output_tokens = getattr(usage, "candidates_token_count", None) if usage else None
            elapsed_ms = int((time.perf_counter() - started) * 1000)
            logger.info(
                "gemini.chat model=%s attempt=%d latency_ms=%d prompt_tokens=%s output_tokens=%s status=ok",
                settings.gemini_chat_model,
                attempt + 1,
                elapsed_ms,
                prompt_tokens,
                output_tokens,
            )
            if not text:
                raise GeminiError(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail="Gemini returned an empty response.",
                )
            return {
                "text": text,
                "model": settings.gemini_chat_model,
                "latency_ms": elapsed_ms,
                "prompt_tokens": prompt_tokens,
                "output_tokens": output_tokens,
            }
        except GeminiError:
            raise
        except Exception as exc:
            last_exc = exc
            is_transient = type(exc).__name__ == "ServerError" or "503" in str(exc) or "unavailable" in str(exc).lower()
            if is_transient and attempt < 2:
                time.sleep(1.5 * (attempt + 1))
                continue
            elapsed_ms = int((time.perf_counter() - started) * 1000)
            logger.error(
                "gemini.chat model=%s attempt=%d latency_ms=%d status=error error_type=%s",
                settings.gemini_chat_model,
                attempt + 1,
                elapsed_ms,
                type(exc).__name__,
            )
            raise _map_runtime_error(exc, "chat_generation") from exc

    raise _map_runtime_error(last_exc or RuntimeError("Unknown Gemini error"), "chat_generation")
