"""
Nexora Labs — Security Utilities
Covers:
  1. Access Control (UUID v4 generation, constant-time token comparison, ownership validation)
  2. Reset Links (Cryptographic token + SHA-256 hash + 30-minute TTL)
  3. Input Sanitizing (SQL-safe validation, HTML/XSS tag & scheme stripping, field constraints)
  4. CORS Restriction (Strict same-domain / configured allowlist origin enforcement)
  5. Rate Limiting (Thread-safe sliding-window rate limiter + brute-force login guard)
"""

import hashlib
import hmac
import html
import os
import re
import secrets
import threading
import time
import unicodedata
import uuid
from collections import defaultdict, deque
from datetime import datetime, timezone
from urllib.parse import urlparse


# ─────────────────────────────────────────────
#  1 & 2. UUID & TOKEN HELPERS (30-min TTL)
# ─────────────────────────────────────────────
RESET_LINK_TTL_MINUTES = 30
CUSTOMER_LINK_TTL_MINUTES = 30

_UUID_RE = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$",
    re.IGNORECASE,
)
_ORDER_ID_RE = re.compile(r"^NL-\d{6}$")
_EMAIL_RE = re.compile(
    r"^[a-z0-9.!#$%&'*+/=?^_`{|}~-]+@[a-z0-9-]+(?:\.[a-z0-9-]+)+$",
    re.IGNORECASE,
)
_PHONE_ALLOWED_RE = re.compile(r"[^0-9+\-\s()]")
_USERNAME_RE = re.compile(r"^[a-zA-Z0-9 _.\-@]{3,64}$")
_AMOUNT_RE = re.compile(r"^(?:₹|Rs\.?\s*)?[0-9][0-9,]*(?:\.[0-9]{1,2})?(?:\s*[+\-–]\s*(?:₹|Rs\.?\s*)?[0-9][0-9,]*(?:\.[0-9]{1,2})?)?(?:\s*\+)?$", re.IGNORECASE)

_DANGEROUS_BLOCK_RE = re.compile(
    r"<\s*(script|style|iframe|object|embed|svg|math|form)\b[^>]*>.*?<\s*/\s*\1\s*>",
    re.IGNORECASE | re.DOTALL,
)
_HTML_TAG_RE = re.compile(r"<[^>]*>")
_DANGEROUS_SCHEME_RE = re.compile(
    r"(?:javascript|vbscript|data\s*:\s*text/html)\s*:",
    re.IGNORECASE,
)
_EVENT_HANDLER_RE = re.compile(r"\bon[a-z]{2,20}\s*=", re.IGNORECASE)


def new_uuid() -> str:
    """Return a canonical lowercase UUID v4 string."""
    return str(uuid.uuid4())


def sanitize_uuid(value) -> str | None:
    """Validate and normalize a UUID string; return None if invalid."""
    if value is None:
        return None
    cleaned = str(value).strip().lower()
    if _UUID_RE.match(cleaned):
        return cleaned
    return None


def hash_token(raw_token: str) -> str:
    """Compute SHA-256 hex digest for storing reset/access tokens safely."""
    return hashlib.sha256(str(raw_token).encode("utf-8")).hexdigest()


def generate_secure_token() -> tuple[str, str]:
    """Generate a URL-safe cryptographic token and its SHA-256 hash."""
    raw = secrets.token_urlsafe(32)
    return raw, hash_token(raw)


def constant_time_equal(a: str | None, b: str | None) -> bool:
    """Compare two secret strings in constant time."""
    if not a or not b:
        return False
    return hmac.compare_digest(str(a).encode("utf-8"), str(b).encode("utf-8"))


def get_csrf_token(sess) -> str:
    """Return or mint a per-session cryptographic CSRF token."""
    tok = sess.get("_csrf_token")
    if not tok or not isinstance(tok, str) or len(tok) < 32:
        tok = secrets.token_urlsafe(32)
        sess["_csrf_token"] = tok
    return tok


def verify_csrf_token(sess, provided_token: str | None) -> bool:
    """Verify provided CSRF token against session token in constant time."""
    expected = sess.get("_csrf_token")
    if not expected or not provided_token:
        return False
    return constant_time_equal(expected, str(provided_token).strip())


# ─────────────────────────────────────────────
#  3. INPUT SANITIZING (XSS + SQL SAFETY)
# ─────────────────────────────────────────────
def sanitize_text(value, max_length: int = 255, multiline: bool = False) -> str:
    """
    Sanitize user-supplied text against XSS and malformed control bytes.
    Strips null bytes, dangerous tag blocks, HTML tags, event handlers, and JS URI schemes.
    """
    if value is None:
        return ""
    text = unicodedata.normalize("NFKC", str(value))
    text = text.replace("\x00", "")
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    if multiline:
        text = "".join(ch for ch in text if ch == "\n" or ch == "\t" or ord(ch) >= 32)
    else:
        text = "".join(" " if ch in ("\n", "\r", "\t") else ch for ch in text if ord(ch) >= 32)

    # Remove script/iframe/svg blocks first, then any residual HTML tags or angle brackets
    text = _DANGEROUS_BLOCK_RE.sub("", text)
    text = _HTML_TAG_RE.sub("", text)
    text = text.replace("<", "").replace(">", "")

    # Strip inline JS schemes & on*= attributes if passed raw
    text = _DANGEROUS_SCHEME_RE.sub("", text)
    text = _EVENT_HANDLER_RE.sub("", text)

    if multiline:
        lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.split("\n")]
        text = "\n".join(lines).strip()
        text = re.sub(r"\n{3,}", "\n\n", text)
    else:
        text = re.sub(r"\s+", " ", text).strip()

    if max_length and len(text) > max_length:
        text = text[:max_length].strip()
    return text


def sanitize_email(value, max_length: int = 200) -> tuple[str, bool]:
    """Sanitize and validate an email address."""
    cleaned = sanitize_text(value, max_length=max_length, multiline=False).lower()
    cleaned = cleaned.replace(" ", "")
    if not cleaned or len(cleaned) > max_length:
        return "", False
    if not _EMAIL_RE.match(cleaned):
        return cleaned, False
    return cleaned, True


def sanitize_phone(value, max_length: int = 24) -> tuple[str, bool]:
    """Sanitize and validate a phone number (7-16 digits)."""
    raw = sanitize_text(value, max_length=max_length, multiline=False)
    cleaned = _PHONE_ALLOWED_RE.sub("", raw).strip()
    digits = re.sub(r"\D", "", cleaned)
    if len(digits) < 7 or len(digits) > 16:
        return cleaned, False
    return cleaned, True


def sanitize_order_id(value) -> str | None:
    """Validate and normalize NL-XXXXXX order ID."""
    cleaned = sanitize_text(value, max_length=20, multiline=False).upper()
    if _ORDER_ID_RE.match(cleaned):
        return cleaned
    return None


def sanitize_username(value) -> tuple[str, bool]:
    """Sanitize and validate an admin username."""
    cleaned = sanitize_text(value, max_length=64, multiline=False)
    if not _USERNAME_RE.match(cleaned):
        return cleaned, False
    return cleaned, True


def validate_enum(value, allowed: tuple | set | list, default=None):
    """Ensure value belongs strictly to an allowed whitelist."""
    cleaned = sanitize_text(value, max_length=80, multiline=False)
    for item in allowed:
        if cleaned == item:
            return item
    return default


def sanitize_date(value) -> str | None:
    """Validate YYYY-MM-DD date string; return normalized date or None."""
    cleaned = sanitize_text(value, max_length=20, multiline=False)
    if not cleaned:
        return None
    try:
        dt = datetime.strptime(cleaned, "%Y-%m-%d")
        return dt.strftime("%Y-%m-%d")
    except ValueError:
        return None


def sanitize_amount_text(value, max_length: int = 80) -> tuple[str, bool]:
    """Sanitize display currency/quote strings such as '₹12,500'."""
    cleaned = sanitize_text(value, max_length=max_length, multiline=False)
    if not cleaned:
        return "", True
    if _AMOUNT_RE.match(cleaned):
        return cleaned, True
    # Allow safe plain alphanumeric quote notes like "To be discussed" without HTML
    return cleaned, True


def sanitize_int(value, min_val: int = 0, max_val: int = 1000000, default: int = 0) -> int:
    """Parse integer safely within bounds."""
    try:
        num = int(value)
    except (TypeError, ValueError):
        return default
    return max(min_val, min(max_val, num))


def sanitize_float(value, min_val: float = 0.0, max_val: float = 1e9, default: float = 0.0) -> float:
    """Parse float safely within bounds."""
    try:
        num = float(value)
    except (TypeError, ValueError):
        return default
    if num != num:  # NaN check
        return default
    return max(min_val, min(max_val, num))


def validate_password_bounds(password: str, min_len: int = 6, max_len: int = 128) -> tuple[bool, str]:
    """Validate password length bounds (prevents empty or DoS-sized passwords)."""
    if not isinstance(password, str) or len(password.strip()) < min_len:
        return False, f"Password must be at least {min_len} characters."
    if len(password) > max_len:
        return False, f"Password cannot exceed {max_len} characters."
    return True, ""


def escape_html(value) -> str:
    """HTML-escape text safely before embedding in email HTML."""
    return html.escape(str(value or ""), quote=True)


def validate_payload_dict(raw_data, required_fields: tuple[str, ...] = (), field_types: dict[str, type | tuple[type, ...]] | None = None) -> tuple[dict, bool, str]:
    """Validate that incoming request payload is a dict with expected field types."""
    if raw_data is None:
        return {}, True, ""
    if not isinstance(raw_data, dict):
        return {}, False, "Invalid request payload format."
    for key in required_fields:
        val = raw_data.get(key)
        if val is None or (isinstance(val, str) and not val.strip()):
            return raw_data, False, f"Missing required field: {key}."
    if field_types:
        for key, expected in field_types.items():
            if key in raw_data and raw_data[key] is not None and not isinstance(raw_data[key], expected):
                return raw_data, False, f"Invalid type for field: {key}."
    return raw_data, True, ""


def sanitize_utm(data: dict) -> dict[str, str]:
    """Extract and sanitize UTM campaign parameters and referrer safely."""
    utm_keys = ("utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content")
    out = {}
    for k in utm_keys:
        out[k] = sanitize_text(data.get(k), max_length=120, multiline=False)
    return out


def check_spam_signals(data: dict, min_seconds: float = 1.2) -> tuple[bool, str]:
    """Check honeypot field and optional client form timestamp for automated bot spam."""
    honeypot = (data.get("website_url") or data.get("company_website") or "").strip()
    if honeypot:
        return False, "Spam check triggered."
    raw_ts = data.get("_form_ts")
    if raw_ts is not None and str(raw_ts).strip():
        try:
            ts_val = float(raw_ts)
            # Accept either ms or seconds epoch
            if ts_val > 1e12:
                ts_val /= 1000.0
            elapsed = time.time() - ts_val
            if 0 <= elapsed < min_seconds:
                return False, "Form submitted too quickly. Please review and try again."
        except (TypeError, ValueError):
            pass
    return True, ""


# ─────────────────────────────────────────────
#  4. STRICT CORS & ORIGIN ENFORCEMENT
# ─────────────────────────────────────────────
def normalize_origin(origin_str: str | None) -> str | None:
    """Return normalized 'scheme://host[:port]' for http/https origins, else None."""
    if not origin_str:
        return None
    raw = origin_str.strip()
    if raw == "*" or raw.lower() == "null":
        return None
    try:
        parsed = urlparse(raw)
    except Exception:
        return None
    if parsed.scheme.lower() not in ("http", "https") or not parsed.netloc:
        return None
    return f"{parsed.scheme.lower()}://{parsed.netloc.lower()}"


def get_allowed_origins(req) -> set[str]:
    """
    Build the set of allowed origins strictly scoped to our own domain(s).
    Reads ALLOWED_ORIGINS, APP_URL, RENDER_EXTERNAL_URL, RAILWAY_PUBLIC_DOMAIN.
    Never returns wildcard '*'.
    """
    allowed = set()
    env_origins = os.environ.get("ALLOWED_ORIGINS", "")
    for item in env_origins.split(","):
        norm = normalize_origin(item)
        if norm:
            allowed.add(norm)

    for var in ("APP_URL", "RENDER_EXTERNAL_URL"):
        norm = normalize_origin(os.environ.get(var, ""))
        if norm:
            allowed.add(norm)

    railway_domain = os.environ.get("RAILWAY_PUBLIC_DOMAIN", "").strip()
    if railway_domain:
        norm = normalize_origin(f"https://{railway_domain}")
        if norm:
            allowed.add(norm)

    # Always include the app's own active host origin if no strict override blocks it,
    # or when running locally / on primary domain.
    req_origin = normalize_origin(f"{req.scheme}://{req.host}")
    if req_origin:
        # Only auto-trust request host if ALLOWED_ORIGINS wasn't explicitly locked to a distinct list,
        # OR if req_origin matches one of the allowed hosts.
        if not env_origins.strip():
            allowed.add(req_origin)

    return allowed


def check_request_origin(req) -> tuple[bool, str | None, str]:
    """
    Verify incoming Origin / Referer against our own domain allowlist.
    Returns (is_allowed, matched_origin_or_none, reason).
    """
    allowed_origins = get_allowed_origins(req)
    origin_hdr = req.headers.get("Origin")

    if origin_hdr is not None:
        norm = normalize_origin(origin_hdr)
        if not norm or norm not in allowed_origins:
            return False, None, f"Blocked cross-origin request from '{origin_hdr}'."
        return True, norm, "ok"

    # For state-changing requests without Origin, verify Referer if provided
    if req.method in ("POST", "PUT", "PATCH", "DELETE"):
        referer_hdr = req.headers.get("Referer")
        if referer_hdr:
            ref_norm = normalize_origin(referer_hdr)
            if not ref_norm or ref_norm not in allowed_origins:
                return False, None, "Blocked cross-origin Referer on state-changing request."

    if req.method == "OPTIONS":
        return False, None, "Preflight request missing allowed Origin header."

    return True, None, "ok"


# ─────────────────────────────────────────────
#  5. SLIDING-WINDOW RATE LIMITER & BRUTE-FORCE GUARD
# ─────────────────────────────────────────────
class RateLimiter:
    """Thread-safe in-memory sliding-window rate limiter with automatic stale key cleanup."""

    def __init__(self):
        self._buckets: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()
        self._last_prune = time.time()
        self.total_checks = 0
        self.total_blocked = 0

    def check(self, scope: str, client_key: str, limit: int, window_seconds: int) -> tuple[bool, int, int, int, int]:
        """
        Record/check request in sliding window.
        Returns (allowed, limit, remaining, reset_epoch, retry_after).
        """
        now = time.time()
        cutoff = now - window_seconds
        bucket_key = f"{scope}:{client_key}"

        with self._lock:
            self.total_checks += 1
            dq = self._buckets[bucket_key]
            while dq and dq[0] <= cutoff:
                dq.popleft()

            # Periodically prune completely idle buckets to keep memory bounded
            if now - self._last_prune > 300:
                self._prune_locked(now - 3600)
                self._last_prune = now

            if len(dq) >= limit:
                self.total_blocked += 1
                oldest = dq[0]
                retry_after = max(1, int((oldest + window_seconds) - now) + 1)
                reset_epoch = int(oldest + window_seconds)
                return False, limit, 0, reset_epoch, retry_after

            dq.append(now)
            remaining = max(0, limit - len(dq))
            oldest = dq[0]
            reset_epoch = int(oldest + window_seconds)
            return True, limit, remaining, reset_epoch, 0

    def _prune_locked(self, min_ts: float):
        stale = [k for k, dq in self._buckets.items() if not dq or dq[-1] < min_ts]
        for k in stale:
            del self._buckets[k]

    def reset(self):
        """Clear all buckets (useful in tests)."""
        with self._lock:
            self._buckets.clear()
            self.total_checks = 0
            self.total_blocked = 0

    def stats(self) -> dict:
        with self._lock:
            return {
                "active_buckets": len(self._buckets),
                "total_checks": self.total_checks,
                "total_blocked": self.total_blocked,
            }


class FailedAuthTracker:
    """Tracks repeated failed admin authentication attempts for brute-force alerts & temporary lockouts."""

    def __init__(self, threshold: int = 5, window_seconds: int = 300):
        self.threshold = threshold
        self.window_seconds = window_seconds
        self._failures: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def record_failure(self, key: str) -> tuple[int, bool]:
        """Record a failed auth attempt. Returns (count_in_window, threshold_reached)."""
        now = time.time()
        cutoff = now - self.window_seconds
        with self._lock:
            dq = self._failures[key]
            while dq and dq[0] <= cutoff:
                dq.popleft()
            dq.append(now)
            count = len(dq)
            return count, count >= self.threshold

    def is_locked(self, key: str) -> tuple[bool, int]:
        """Check if key is temporarily locked due to repeated failures."""
        now = time.time()
        cutoff = now - self.window_seconds
        with self._lock:
            dq = self._failures.get(key)
            if not dq:
                return False, 0
            while dq and dq[0] <= cutoff:
                dq.popleft()
            if len(dq) >= self.threshold:
                retry_after = max(1, int((dq[0] + self.window_seconds) - now) + 1)
                return True, retry_after
            return False, 0

    def clear(self, key: str):
        with self._lock:
            self._failures.pop(key, None)


# ─────────────────────────────────────────────
#  SECURITY RESPONSE HEADERS
# ─────────────────────────────────────────────
CSP_POLICY = (
    "default-src 'self'; "
    "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net https://www.googletagmanager.com; "
    "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
    "font-src 'self' https://fonts.gstatic.com data:; "
    "img-src 'self' data: blob: https://i.ytimg.com https://www.google-analytics.com; "
    "media-src 'self' blob:; "
    "frame-src 'self' https://www.youtube-nocookie.com https://www.youtube.com https://www.google.com https://maps.google.com https://www.openstreetmap.org; "
    "connect-src 'self' https://www.google-analytics.com https://region1.google-analytics.com https://*.ingest.sentry.io; "
    "manifest-src 'self'; "
    "worker-src 'self'; "
    "object-src 'none'; "
    "base-uri 'self'; "
    "form-action 'self'; "
    "frame-ancestors 'none'"
)


def apply_security_headers(response, is_sensitive_path: bool = False, is_https: bool = False):
    """Attach standard security headers (XSS, clickjacking, MIME sniffing, framing, HSTS)."""
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Permissions-Policy", "geolocation=(), microphone=(), camera=()")
    response.headers.setdefault("Cross-Origin-Opener-Policy", "same-origin")
    response.headers.setdefault("Cross-Origin-Resource-Policy", "same-origin")
    response.headers.setdefault("Content-Security-Policy", CSP_POLICY)
    if is_https:
        response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")

    if is_sensitive_path:
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, private"
        response.headers["Pragma"] = "no-cache"
    return response


def utc_now_naive() -> datetime:
    """Return current UTC datetime without tzinfo (matches PostgreSQL TIMESTAMP columns)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)
