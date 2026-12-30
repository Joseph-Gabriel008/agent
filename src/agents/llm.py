"""Gemini LLM factory with graceful error handling and retry backoff."""

from __future__ import annotations

from typing import Any

from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from src.config import GOOGLE_API_KEY, MODEL_NAME, is_api_configured


def build_chat_model(model_name: str | None = None, api_key: str | None = None) -> Any | None:
    """Create a ChatGoogleGenerativeAI instance if configured, else return None.

    Intentionally avoids forcing custom `temperature` because newer flash-lite
    variants may manage sampling internally.
    """
    key = (api_key or GOOGLE_API_KEY).strip()
    if not key or not is_api_configured():
        return None
    try:
        from langchain_google_genai import ChatGoogleGenerativeAI

        return ChatGoogleGenerativeAI(
            model=model_name or MODEL_NAME,
            google_api_key=key,
            max_retries=1,
            timeout=20,
        )
    except Exception:
        return None


@retry(
    retry=retry_if_exception_type((TimeoutError, ConnectionError, OSError)),
    stop=stop_after_attempt(2),
    wait=wait_exponential(multiplier=0.5, min=0.5, max=2.0),
    reraise=True,
)
def invoke_llm_safe(llm: Any, prompt: str) -> str:
    """Invoke LLM text generation with bounded transient retry."""
    resp = llm.invoke(prompt)
    content = getattr(resp, "content", resp)
    if isinstance(content, list):
        parts = [p.get("text", "") if isinstance(p, dict) else str(p) for p in content]
        return "\n".join(parts).strip()
    return str(content).strip()


def probe_model_connection() -> dict[str, Any]:
    """Quick connectivity check for CLI / teacher diagnostics."""
    llm = build_chat_model()
    if llm is None:
        return {
            "ok": False,
            "mode": "offline",
            "model": MODEL_NAME,
            "message": "GOOGLE_API_KEY not configured (or offline mode forced). Using offline router.",
        }
    try:
        reply = invoke_llm_safe(llm, "Reply with exactly: OK")
        return {
            "ok": True,
            "mode": "live",
            "model": MODEL_NAME,
            "message": f"Connected! Model replied: {reply[:40]}",
        }
    except Exception as exc:
        return {
            "ok": False,
            "mode": "offline",
            "model": MODEL_NAME,
            "message": f"API check failed gracefully ({type(exc).__name__}). Falling back to offline mode.",
        }
