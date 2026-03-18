import asyncio
from collections import defaultdict
from datetime import datetime, timedelta

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from app.core.config import settings


class RateLimiterMiddleware(BaseHTTPMiddleware):
    """
    RNF-S07 ISO 27001 — Protección contra ataques de fuerza bruta.

    Comportamiento:
      - Monitorea únicamente el endpoint POST /api/auth/login
      - Cuenta los intentos fallidos (401) por IP en una ventana de 15 minutos
      - Bloquea la IP durante LOCKOUT_MINUTES tras MAX_LOGIN_ATTEMPTS fallidos
      - El bloqueo expira automáticamente sin intervención manual
      - Responde con HTTP 429 y el tiempo restante de bloqueo

    Configuración en .env:
      MAX_LOGIN_ATTEMPTS = 5    (intentos antes del bloqueo)
      LOCKOUT_MINUTES    = 30   (minutos de bloqueo)
    """

    LOGIN_PATH    = "/api/auth/login"
    WINDOW_MINUTES = 15   # ventana de tiempo para contar intentos

    def __init__(self, app):
        super().__init__(app)
        # ip -> lista de timestamps de intentos fallidos
        self._attempts: dict[str, list[datetime]] = defaultdict(list)
        # ip -> datetime hasta cuando está bloqueada
        self._blocked: dict[str, datetime] = {}
        self._lock = asyncio.Lock()

    async def dispatch(self, request: Request, call_next) -> Response:

        # Solo aplica al endpoint de login
        if not (request.url.path == self.LOGIN_PATH and request.method == "POST"):
            return await call_next(request)

        ip = self._get_ip(request)

        # ── Verificar si la IP está bloqueada ────────────────────────────────
        async with self._lock:
            is_blocked, retry_after = self._check_blocked(ip)

        if is_blocked:
            return JSONResponse(
                status_code=429,
                content={
                    "detail": (
                        f"Cuenta bloqueada temporalmente por exceso de intentos fallidos. "
                        f"Intenta de nuevo en {retry_after} segundos."
                    ),
                    "retry_after_seconds": retry_after,
                    "code": "ACCOUNT_LOCKED",
                },
                headers={"Retry-After": str(retry_after)},
            )

        # ── Procesar el request de login ─────────────────────────────────────
        response = await call_next(request)

        # ── Registrar intento fallido ─────────────────────────────────────────
        if response.status_code == 401:
            async with self._lock:
                self._register_failed_attempt(ip)

        return response

    # ── Helpers ──────────────────────────────────────────────────────────────

    def _check_blocked(self, ip: str) -> tuple[bool, int]:
        """
        Retorna (está_bloqueada, segundos_restantes).
        Si el bloqueo expiró, lo limpia automáticamente.
        """
        if ip not in self._blocked:
            return False, 0

        now = datetime.now()
        if now < self._blocked[ip]:
            seconds_left = int((self._blocked[ip] - now).total_seconds())
            return True, seconds_left

        # Bloqueo expirado — limpiar
        del self._blocked[ip]
        self._attempts[ip] = []
        return False, 0

    def _register_failed_attempt(self, ip: str) -> None:
        """
        Agrega el intento fallido y bloquea si se superó el límite.
        Limpia intentos fuera de la ventana de tiempo antes de evaluar.
        """
        now = datetime.now()
        window_start = now - timedelta(minutes=self.WINDOW_MINUTES)

        # Descartar intentos fuera de la ventana
        self._attempts[ip] = [
            t for t in self._attempts[ip] if t > window_start
        ]

        # Agregar intento actual
        self._attempts[ip].append(now)

        intentos = len(self._attempts[ip])

        print(
            f"[SECURITY] Intento fallido desde IP {ip} "
            f"({intentos}/{settings.MAX_LOGIN_ATTEMPTS})"
        )

        # Bloquear si se alcanzó el límite
        if intentos >= settings.MAX_LOGIN_ATTEMPTS:
            self._blocked[ip] = now + timedelta(minutes=settings.LOCKOUT_MINUTES)
            self._attempts[ip] = []  # resetear contador
            print(
                f"[SECURITY] IP {ip} BLOQUEADA por {settings.LOCKOUT_MINUTES} minutos "
                f"tras {intentos} intentos fallidos."
            )

    @staticmethod
    def _get_ip(request: Request) -> str:
        forwarded_for = request.headers.get("X-Forwarded-For")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()
        if request.client:
            return request.client.host
        return "0.0.0.0"