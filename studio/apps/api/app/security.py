"""Primitivas de seguridad sin dependencias externas.

- Contraseñas: scrypt (hashlib) con sal aleatoria por usuario.
- Sesiones: token aleatorio que se entrega una sola vez; en la base solo queda su SHA-256.
- Límite de intentos de login en memoria, por correo e IP.
"""

import hashlib
import hmac
import secrets
import threading
import time
from collections import defaultdict, deque

SCRYPT_N = 2**14
SCRYPT_R = 8
SCRYPT_P = 1
SCRYPT_DKLEN = 64


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=SCRYPT_N, r=SCRYPT_R, p=SCRYPT_P, dklen=SCRYPT_DKLEN)
    return f"scrypt${SCRYPT_N}${SCRYPT_R}${SCRYPT_P}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        scheme, n, r, p, salt_hex, digest_hex = stored.split("$")
        if scheme != "scrypt":
            return False
        digest = hashlib.scrypt(
            password.encode("utf-8"),
            salt=bytes.fromhex(salt_hex),
            n=int(n),
            r=int(r),
            p=int(p),
            dklen=len(bytes.fromhex(digest_hex)),
        )
        return hmac.compare_digest(digest.hex(), digest_hex)
    except (ValueError, TypeError):
        return False


# Hash fijo para gastar el mismo tiempo cuando el correo no existe (evita adivinar cuentas por tiempo).
DUMMY_PASSWORD_HASH = hash_password(secrets.token_urlsafe(16))


def new_session_token() -> str:
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def csrf_for(session_token: str) -> str:
    """Token anti-CSRF derivado de la sesión. Otro sitio no puede calcularlo: no puede leer la cookie HttpOnly."""
    return hashlib.sha256(b"sectora-csrf:" + session_token.encode("utf-8")).hexdigest()


class LoginRateLimiter:
    def __init__(self, max_failures: int = 5, window_seconds: int = 15 * 60):
        self.max_failures = max_failures
        self.window_seconds = window_seconds
        self._failures: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def _key(self, email: str, ip: str) -> str:
        return f"{email.strip().lower()}|{ip}"

    def _prune(self, bucket: deque[float], now: float) -> None:
        while bucket and now - bucket[0] > self.window_seconds:
            bucket.popleft()

    def is_blocked(self, email: str, ip: str) -> bool:
        now = time.monotonic()
        with self._lock:
            bucket = self._failures[self._key(email, ip)]
            self._prune(bucket, now)
            return len(bucket) >= self.max_failures

    def record_failure(self, email: str, ip: str) -> None:
        with self._lock:
            self._failures[self._key(email, ip)].append(time.monotonic())

    def reset(self, email: str, ip: str) -> None:
        with self._lock:
            self._failures.pop(self._key(email, ip), None)

    def clear(self) -> None:
        with self._lock:
            self._failures.clear()


login_limiter = LoginRateLimiter()
