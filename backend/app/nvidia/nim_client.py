"""
Dedicated NVIDIA NIM API Client.
Handles:
- Secure backend-only Bearer token authentication
- SSRF-guarded configurable base URL and model selection
- Timeout management & exponential backoff retries
- API health monitoring & sanitized usage logging (never logs secrets)
"""

import asyncio
import time
from collections import deque
from datetime import datetime, timezone
from typing import Any, Deque, Dict, List, Optional
from urllib.parse import urlparse
import httpx
from ..config import settings
from ..security import scrub_sensitive_text


class NvidiaNimError(Exception):
    pass


def _validated_nim_base_url() -> str:
    raw = (settings.NVIDIA_BASE_URL or "https://integrate.api.nvidia.com/v1").strip().rstrip("/")
    parsed = urlparse(raw)
    if parsed.scheme == "https" and parsed.netloc:
        return raw
    if parsed.scheme == "http" and (parsed.hostname or "") in ("localhost", "127.0.0.1"):
        return raw
    raise NvidiaNimError("NVIDIA_BASE_URL must use HTTPS in non-local environments.")


class NvidiaNimClient:
    def __init__(self) -> None:
        self._usage_logs: Deque[Dict[str, Any]] = deque(maxlen=50)

    @property
    def is_configured(self) -> bool:
        return bool(settings.NVIDIA_API_KEY and settings.NVIDIA_API_KEY.strip())

    def _headers(self) -> Dict[str, str]:
        if not self.is_configured:
            raise NvidiaNimError("NVIDIA_API_KEY is not configured in backend/.env.")
        return {
            "Authorization": f"Bearer {settings.NVIDIA_API_KEY.strip()}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    def _log_usage(self, model: str, endpoint: str, latency_ms: float, status: str, error: Optional[str] = None) -> None:
        self._usage_logs.appendleft({
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "model": model,
            "endpoint": endpoint,
            "latency_ms": round(latency_ms, 1),
            "status": status,
            "error": scrub_sensitive_text(error, max_len=120) if error else None,
        })

    def get_usage_logs(self) -> List[Dict[str, Any]]:
        return list(self._usage_logs)

    async def chat_completion(
        self,
        messages: List[Dict[str, Any]],
        model: Optional[str] = None,
        temperature: float = 0.15,
        max_tokens: int = 1200,
    ) -> str:
        target_model = model or settings.NVIDIA_MODEL
        base_url = _validated_nim_base_url()
        url = f"{base_url}/chat/completions"
        payload = {
            "model": target_model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "chat_template_kwargs": {"enable_thinking": False},
        }

        last_err: Optional[Exception] = None
        for attempt in range(settings.NVIDIA_MAX_RETRIES + 1):
            t0 = time.perf_counter()
            try:
                async with httpx.AsyncClient(timeout=settings.effective_nvidia_timeout_sec, follow_redirects=False) as client:
                    resp = await client.post(url, headers=self._headers(), json=payload)
                    latency = (time.perf_counter() - t0) * 1000.0
                    if resp.status_code in (429, 500, 502, 503, 504) and attempt < settings.NVIDIA_MAX_RETRIES:
                        self._log_usage(target_model, "/chat/completions", latency, f"retry_{resp.status_code}")
                        await asyncio.sleep(0.75 * (attempt + 1))
                        continue
                    resp.raise_for_status()
                    data = resp.json()
                    msg = data["choices"][0]["message"]
                    content = msg.get("content") or msg.get("reasoning_content")
                    if not content or not isinstance(content, str):
                        raise NvidiaNimError(f"Empty content returned by model {target_model}")
                    self._log_usage(target_model, "/chat/completions", latency, "ok")
                    return content
            except Exception as exc:
                latency = (time.perf_counter() - t0) * 1000.0
                safe_err = scrub_sensitive_text(str(exc), max_len=160)
                last_err = exc
                self._log_usage(target_model, "/chat/completions", latency, "error", safe_err)
                if attempt < settings.NVIDIA_MAX_RETRIES:
                    await asyncio.sleep(0.75 * (attempt + 1))
                    continue
                raise NvidiaNimError(f"NVIDIA NIM request failed: {safe_err}") from exc

        raise NvidiaNimError(f"NVIDIA NIM request failed: {scrub_sensitive_text(str(last_err), max_len=160)}")

    async def check_health(self) -> Dict[str, Any]:
        if not self.is_configured:
            return {
                "configured": False,
                "reachable": False,
                "models": {
                    "default": settings.NVIDIA_MODEL,
                    "vision": settings.NVIDIA_VISION_MODEL,
                    "reasoning": settings.NVIDIA_REASONING_MODEL,
                },
                "message": "NVIDIA_API_KEY not configured",
            }

        url = f"{_validated_nim_base_url()}/models"
        t0 = time.perf_counter()
        try:
            async with httpx.AsyncClient(timeout=8.0, follow_redirects=False) as client:
                resp = await client.get(url, headers=self._headers())
                latency = (time.perf_counter() - t0) * 1000.0
                ok = resp.status_code == 200
                self._log_usage("system", "/models", latency, "ok" if ok else f"http_{resp.status_code}")
                return {
                    "configured": True,
                    "reachable": ok,
                    "latency_ms": round(latency, 1),
                    "models": {
                        "default": settings.NVIDIA_MODEL,
                        "vision": settings.NVIDIA_VISION_MODEL,
                        "reasoning": settings.NVIDIA_REASONING_MODEL,
                    },
                }
        except Exception as exc:
            return {
                "configured": True,
                "reachable": False,
                "error": scrub_sensitive_text(str(exc), max_len=120),
            }


nim_client = NvidiaNimClient()
