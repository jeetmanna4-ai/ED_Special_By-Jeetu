"""
Centralized backend security controls for Jeetu Drafting Studio:
- Secret/credential redaction in logs and error surfaces
- Configurable sliding-window rate limiting & suspicious bot / probe blocking
- Security audit log & anomaly monitoring with temporary repeat-offender cooldown
- CSRF origin validation, HMAC-signed HttpOnly workspace sessions & admin API key guard
- Strict file upload magic-byte verification, decompression-bomb protection & EXIF sanitization
"""

import hashlib
import hmac
import io
import logging
import os
import re
import secrets
import threading
import time
from collections import deque
from datetime import datetime, timezone
from typing import Any, Deque, Dict, List, Optional, Tuple

from fastapi import HTTPException, Request
from PIL import Image, UnidentifiedImageError
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse, Response

from .config import settings

security_logger = logging.getLogger("security.audit")
if not security_logger.handlers:
    _handler = logging.StreamHandler()
    _handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s"))
    security_logger.addHandler(_handler)
security_logger.setLevel(logging.INFO)
security_logger.propagate = False

ALLOWED_TOPICS = frozenset(
    {
        "intro",
        "scales",
        "conics",
        "curves",
        "points",
        "lines",
        "planes",
        "solids",
        "sections",
        "development",
        "isometric_orthographic",
        "oblique_auxiliary",
        "intersections",
        "mechanisms_gears",
    }
)

ALLOWED_UPLOAD_EXTENSIONS = frozenset({".jpg", ".jpeg", ".png", ".webp", ".pdf"})
DANGEROUS_UPLOAD_EXTENSIONS = frozenset(
    {
        ".exe", ".dll", ".bat", ".cmd", ".ps1", ".sh", ".bash", ".vbs", ".js", ".mjs",
        ".cjs", ".ts", ".jsx", ".tsx", ".php", ".py", ".rb", ".pl", ".jar", ".war",
        ".msi", ".scr", ".com", ".html", ".htm", ".svg", ".xml", ".xhtml", ".tif", ".tiff",
    }
)

SESSION_COOKIE_NAME = "jds_session"

_SECRET_PATTERNS = [
    (re.compile(r"nvapi-[A-Za-z0-9_-]{8,}"), "nvapi-[REDACTED]"),
    (re.compile(r"AIza[0-9A-Za-z_-]{16,}"), "AIza[REDACTED]"),
    (re.compile(r"sk-[A-Za-z0-9_-]{12,}"), "sk-[REDACTED]"),
    (re.compile(r"gh[pou]_[A-Za-z0-9_]{12,}"), "gh_[REDACTED]"),
    (re.compile(r"(Bearer\s+)[A-Za-z0-9._-]+", re.IGNORECASE), r"\1[REDACTED]"),
    (re.compile(r"([?&](?:key|token|api_key|secret)=)[^&\s'\"]+", re.IGNORECASE), r"\1[REDACTED]"),
    (re.compile(r"((?:postgresql|postgres|mysql|sqlite)[^:\s]*://[^:/\s]+:)[^@\s]+(@)", re.IGNORECASE), r"\1[REDACTED]\2"),
]

_SCANNER_UA_FRAGMENTS = (
    "sqlmap",
    "nikto",
    "masscan",
    "zgrab",
    "dirbuster",
    "gobuster",
    "wpscan",
    "acunetix",
    "nessus",
    "openvas",
    "hydra",
)

_PROBE_PATH_FRAGMENTS = (
    "/.env",
    "/.git",
    "/wp-login",
    "/wp-admin",
    "/wp-content",
    "/phpmyadmin",
    "/cgi-bin",
    "/etc/passwd",
    "/.htaccess",
    "/.aws",
    "/actuator",
)


def scrub_sensitive_text(text: Optional[str], max_len: int = 240) -> str:
    if not text:
        return ""
    cleaned = str(text)
    for pat, repl in _SECRET_PATTERNS:
        cleaned = pat.sub(repl, cleaned)
    cleaned = re.sub(r"[\r\n\t]+", " ", cleaned).strip()
    return cleaned[:max_len]


def get_client_ip(request: Request) -> str:
    if settings.use_proxy_headers:
        xff = request.headers.get("x-forwarded-for", "")
        if xff:
            candidate = xff.split(",")[0].strip()
            if re.match(r"^[0-9a-fA-F:.]{3,45}$", candidate):
                return candidate
    if request.client and request.client.host:
        return request.client.host
    return "unknown"


class SecurityMonitor:
    """In-memory security telemetry ring buffer + abuse detection & temporary IP blocking."""

    def __init__(self, max_events: int = 500) -> None:
        self._lock = threading.Lock()
        self._events: Deque[Dict[str, Any]] = deque(maxlen=max_events)
        self._violations: Dict[str, Deque[float]] = {}
        self._blocked_until: Dict[str, float] = {}
        self._event_seq = 0

    def record(
        self,
        event_type: str,
        severity: str,
        client_ip: str,
        path: str,
        detail: str,
        count_violation: bool = False,
    ) -> None:
        safe_detail = scrub_sensitive_text(detail, max_len=180)
        safe_path = scrub_sensitive_text(path, max_len=120)
        now = time.time()
        with self._lock:
            self._event_seq += 1
            entry = {
                "id": self._event_seq,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "event_type": event_type,
                "severity": severity,
                "client_ip": client_ip,
                "path": safe_path,
                "detail": safe_detail,
            }
            self._events.appendleft(entry)

            if count_violation and client_ip not in ("unknown",):
                q = self._violations.setdefault(client_ip, deque())
                cutoff = now - 120.0
                while q and q[0] < cutoff:
                    q.popleft()
                q.append(now)
                if len(q) >= 18:
                    self._blocked_until[client_ip] = now + 300.0
                    self._events.appendleft(
                        {
                            "id": self._event_seq + 1,
                            "timestamp": datetime.now(timezone.utc).isoformat(),
                            "event_type": "ip_temp_blocked",
                            "severity": "high",
                            "client_ip": client_ip,
                            "path": safe_path,
                            "detail": "Temporary 300s block triggered due to repeated suspicious requests.",
                        }
                    )
                    self._event_seq += 1
                if len(self._violations) > 5000:
                    self._violations.clear()

        log_fn = security_logger.warning if severity in ("high", "critical") else security_logger.info
        log_fn("event=%s severity=%s ip=%s path=%s detail=%s", event_type, severity, client_ip, safe_path, safe_detail)

    def is_blocked(self, client_ip: str) -> Optional[int]:
        now = time.time()
        with self._lock:
            until = self._blocked_until.get(client_ip)
            if not until:
                return None
            if until <= now:
                self._blocked_until.pop(client_ip, None)
                return None
            return max(1, int(until - now))

    def unblock_all(self) -> None:
        with self._lock:
            self._violations.clear()
            self._blocked_until.clear()

    def get_events(self, limit: int = 100) -> List[Dict[str, Any]]:
        capped = min(max(1, limit), 500)
        with self._lock:
            return list(self._events)[:capped]

    def get_summary(self) -> Dict[str, Any]:
        now = time.time()
        with self._lock:
            active_blocks = sum(1 for v in self._blocked_until.values() if v > now)
            by_severity: Dict[str, int] = {"critical": 0, "high": 0, "medium": 0, "low": 0}
            for ev in self._events:
                sev = str(ev.get("severity", "low")).lower()
                if sev in by_severity:
                    by_severity[sev] += 1
            return {
                "total_recorded_events": len(self._events),
                "active_temp_blocks": active_blocks,
                "events_by_severity": by_severity,
            }


class SlidingWindowRateLimiter:
    """Thread-safe bounded sliding-window rate limiter by client IP and route tier."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._buckets: Dict[Tuple[str, str], Deque[float]] = {}

    def check(self, client_ip: str, tier: str, limit: int, window_sec: float = 60.0) -> Optional[int]:
        now = time.time()
        key = (client_ip, tier)
        with self._lock:
            if len(self._buckets) > 10_000:
                self._buckets.clear()
            dq = self._buckets.setdefault(key, deque())
            cutoff = now - window_sec
            while dq and dq[0] <= cutoff:
                dq.popleft()
            if len(dq) >= limit:
                retry_after = max(1, int(window_sec - (now - dq[0])) + 1)
                return retry_after
            dq.append(now)
            return None

    def reset(self) -> None:
        with self._lock:
            self._buckets.clear()


SECURITY_MONITOR = SecurityMonitor()
RATE_LIMITER = SlidingWindowRateLimiter()


def create_session_cookie_value(session_id: Optional[str] = None) -> tuple[str, str]:
    sid = session_id or secrets.token_urlsafe(24)
    sig = hmac.new(settings.signing_secret.encode("utf-8"), sid.encode("utf-8"), hashlib.sha256).hexdigest()
    return sid, f"{sid}.{sig}"


def verify_session_cookie_value(raw: Optional[str]) -> Optional[str]:
    if not raw or "." not in raw:
        return None
    sid, sig = raw.rsplit(".", 1)
    if not sid or len(sig) != 64:
        return None
    expected = hmac.new(settings.signing_secret.encode("utf-8"), sid.encode("utf-8"), hashlib.sha256).hexdigest()
    if hmac.compare_digest(sig, expected):
        return sid
    return None


def hash_owner_token(session_id: str) -> str:
    return hmac.new(
        settings.signing_secret.encode("utf-8"),
        f"owner:{session_id}".encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def verify_admin_key(request: Request) -> bool:
    configured = (settings.ADMIN_API_KEY or "").strip()
    if not configured:
        return False
    provided = (request.headers.get("x-admin-key") or "").strip()
    if not provided:
        auth = request.headers.get("authorization") or ""
        if auth.lower().startswith("bearer "):
            provided = auth[7:].strip()
    if not provided:
        return False
    return hmac.compare_digest(provided.encode("utf-8"), configured.encode("utf-8"))


def require_admin_access(request: Request) -> None:
    if not (settings.ADMIN_API_KEY or "").strip():
        SECURITY_MONITOR.record(
            "admin_access_denied",
            "medium",
            get_client_ip(request),
            request.url.path,
            "Admin endpoint rejected because ADMIN_API_KEY is not configured.",
            count_violation=False,
        )
        raise HTTPException(status_code=403, detail="Administrative access is disabled on this instance.")
    if not verify_admin_key(request):
        SECURITY_MONITOR.record(
            "admin_auth_failed",
            "high",
            get_client_ip(request),
            request.url.path,
            "Invalid or missing X-Admin-Key credential.",
            count_violation=True,
        )
        raise HTTPException(status_code=401, detail="Unauthorized: invalid administrative credentials.")


def sanitize_filename(filename: Optional[str]) -> str:
    base = os.path.basename(filename or "upload.bin").replace("\x00", "")
    safe = re.sub(r"[^A-Za-z0-9._-]", "_", base).lstrip(".")
    return (safe or "upload")[:120]


def validate_uploaded_file(
    file_bytes: bytes,
    declared_mime: Optional[str],
    filename: Optional[str],
) -> tuple[bytes, str, str]:
    """
    Validate uploaded bytes by size, extension allowlist, magic bytes, and structural parsing.
    Raster images are re-encoded cleanly to strip EXIF metadata and neutralize polyglots.
    """
    safe_name = sanitize_filename(filename)
    if not file_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if len(file_bytes) > settings.MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"Uploaded file exceeds maximum allowed size ({settings.MAX_UPLOAD_BYTES // (1024 * 1024)} MB).",
        )

    ext = os.path.splitext(safe_name)[1].lower()
    if ext in DANGEROUS_UPLOAD_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"File extension '{ext}' is not permitted.")
    if ext and ext not in ALLOWED_UPLOAD_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Unsupported file type. Allowed formats: .jpg, .jpeg, .png, .webp, .pdf.",
        )

    head = file_bytes[:1024]
    if b"%PDF-" in head and (ext == ".pdf" or declared_mime == "application/pdf" or not ext):
        if ext and ext != ".pdf":
            raise HTTPException(status_code=400, detail="File extension does not match PDF signature.")
        return file_bytes, "application/pdf", safe_name

    # Verify raster image magic bytes strictly
    magic_mime: Optional[str] = None
    if file_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
        magic_mime = "image/png"
    elif file_bytes.startswith(b"\xff\xd8\xff"):
        magic_mime = "image/jpeg"
    elif len(file_bytes) >= 12 and file_bytes[:4] == b"RIFF" and file_bytes[8:12] == b"WEBP":
        magic_mime = "image/webp"

    if not magic_mime:
        raise HTTPException(
            status_code=400,
            detail="Invalid or unrecognized file content. Only valid PNG, JPEG, WEBP, or PDF files are accepted.",
        )

    ext_mime_map = {
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".webp": "image/webp",
    }
    if ext in ext_mime_map and ext_mime_map[ext] != magic_mime:
        raise HTTPException(status_code=400, detail="Uploaded file extension does not match image signature.")

    Image.MAX_IMAGE_PIXELS = settings.MAX_UPLOAD_IMAGE_PIXELS
    try:
        with Image.open(io.BytesIO(file_bytes)) as img:
            img.verify()
        with Image.open(io.BytesIO(file_bytes)) as img:
            w, h = img.size
            if w <= 0 or h <= 0 or w > 8000 or h > 8000:
                raise HTTPException(status_code=400, detail="Image dimensions exceed safe bounds (max 8000x8000).")
            fmt = (img.format or "").upper()
            if fmt not in ("PNG", "JPEG", "WEBP"):
                raise HTTPException(status_code=400, detail="Unsupported raster image codec.")
            clean_buf = io.BytesIO()
            if fmt == "JPEG":
                rgb = img.convert("RGB") if img.mode not in ("RGB", "L") else img
                rgb.save(clean_buf, format="JPEG", quality=92, optimize=True)
            elif fmt == "WEBP":
                rgba = img.convert("RGBA") if img.mode not in ("RGB", "RGBA") else img
                rgba.save(clean_buf, format="WEBP", quality=90)
            else:
                rgba = img.convert("RGBA") if img.mode not in ("RGB", "RGBA", "L") else img
                rgba.save(clean_buf, format="PNG", optimize=True)
            return clean_buf.getvalue(), magic_mime, safe_name
    except HTTPException:
        raise
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError, ValueError):
        raise HTTPException(status_code=400, detail="Corrupt, oversized, or unsafe image file rejected.")


_DEV_LAN_ORIGIN_RE = re.compile(
    r"^https?://(?:localhost|127\.0\.0\.1|10\.\d{1,3}\.\d{1,3}\.\d{1,3}|192\.168\.\d{1,3}\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3})(?::\d+)?$"
)


def validate_csrf_origin(request: Request) -> None:
    if request.method.upper() not in ("POST", "PUT", "PATCH", "DELETE"):
        return
    origin = (request.headers.get("origin") or "").strip().rstrip("/")
    if not origin:
        return
    if not settings.is_production and _DEV_LAN_ORIGIN_RE.match(origin):
        return
    allowed = set(settings.cors_origins_list)
    proto = (request.headers.get("x-forwarded-proto") or request.url.scheme or "http").split(",")[0].strip()
    req_host = (request.headers.get("host") or request.url.netloc or "").strip()
    if req_host:
        allowed.add(f"{proto}://{req_host}".rstrip("/"))
        allowed.add(f"https://{req_host}".rstrip("/"))
    allowed.add(f"{request.url.scheme}://{request.url.netloc}".rstrip("/"))
    if settings.is_vercel and req_host.endswith(".vercel.app") and origin == f"https://{req_host}":
        return
    if origin not in allowed:
        raise HTTPException(status_code=403, detail="Cross-site request origin rejected.")


def _route_rate_tier(path: str, method: str) -> tuple[str, int]:
    if path in ("/api/interpret", "/api/interpret-batch", "/api/nvidia/construct", "/api/nvidia/chat"):
        return "ai", settings.AI_RATE_LIMIT_PER_MIN
    if method.upper() in ("POST", "DELETE", "PUT", "PATCH") and path.startswith("/api/solutions"):
        return "write", min(settings.RATE_LIMIT_PER_MIN, 60)
    return "api", settings.RATE_LIMIT_PER_MIN


def _apply_security_headers(response: Response, request: Request) -> Response:
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(self), microphone=(self), geolocation=(), payment=(), usb=()"
    response.headers["X-Permitted-Cross-Domain-Policies"] = "none"
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store, max-age=0"
    if settings.is_production or request.url.scheme == "https":
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response


class SecurityMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        client_ip = get_client_ip(request)
        path = request.url.path
        low_path = path.lower()
        raw_query = (request.url.query or "").lower()
        ua = (request.headers.get("user-agent") or "").lower()

        # 1. Temporary block check for repeated attackers
        block_ttl = SECURITY_MONITOR.is_blocked(client_ip)
        if block_ttl is not None and path != "/api/health":
            resp = JSONResponse(
                status_code=429,
                content={"detail": "Too many suspicious requests. Temporary cooldown active."},
                headers={"Retry-After": str(block_ttl)},
            )
            return _apply_security_headers(resp, request)

        # 2. Detect path traversal, hidden file probes & known exploit scanner signatures
        if (
            ".." in low_path
            or "%2e%2e" in raw_query
            or "\x00" in low_path
            or any(frag in low_path for frag in _PROBE_PATH_FRAGMENTS)
            or any(bot in ua for bot in _SCANNER_UA_FRAGMENTS)
        ):
            SECURITY_MONITOR.record(
                "suspicious_probe_blocked",
                "high",
                client_ip,
                path,
                f"Blocked probe or scanner user-agent: {ua[:60]}",
                count_violation=True,
            )
            resp = JSONResponse(status_code=403, content={"detail": "Request blocked by security policy."})
            return _apply_security_headers(resp, request)

        # 3. Validate CSRF origin on state-changing requests carrying Origin header
        try:
            validate_csrf_origin(request)
        except HTTPException as exc:
            SECURITY_MONITOR.record(
                "csrf_origin_rejected",
                "high",
                client_ip,
                path,
                exc.detail,
                count_violation=True,
            )
            resp = JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})
            return _apply_security_headers(resp, request)

        # 4. Request payload size guardrail
        max_body = (
            26_000_000
            if path in ("/api/knowledge/ingest", "/api/interpret-batch")
            else settings.MAX_REQUEST_BODY_BYTES
            if path in ("/api/interpret", "/api/nvidia/construct")
            else 512_000
        )
        cl = request.headers.get("content-length")
        if cl:
            try:
                if int(cl) > max_body:
                    SECURITY_MONITOR.record(
                        "payload_too_large",
                        "medium",
                        client_ip,
                        path,
                        f"Content-Length {cl} exceeded limit {max_body}",
                        count_violation=True,
                    )
                    resp = JSONResponse(status_code=413, content={"detail": "Request payload exceeds allowed size limit."})
                    return _apply_security_headers(resp, request)
            except ValueError:
                resp = JSONResponse(status_code=400, content={"detail": "Invalid Content-Length header."})
                return _apply_security_headers(resp, request)

        # 5. Configurable rate limiting (skip health probe)
        if settings.RATE_LIMIT_ENABLED and path != "/api/health":
            tier, limit = _route_rate_tier(path, request.method)
            retry_after = RATE_LIMITER.check(client_ip, tier, limit, window_sec=60.0)
            if retry_after is not None:
                SECURITY_MONITOR.record(
                    "rate_limit_exceeded",
                    "medium",
                    client_ip,
                    path,
                    f"Rate limit exceeded on tier={tier} (limit={limit}/min)",
                    count_violation=False,
                )
                resp = JSONResponse(
                    status_code=429,
                    content={"detail": "Rate limit exceeded. Please slow down and try again shortly."},
                    headers={"Retry-After": str(retry_after)},
                )
                return _apply_security_headers(resp, request)

        response = await call_next(request)
        return _apply_security_headers(response, request)
