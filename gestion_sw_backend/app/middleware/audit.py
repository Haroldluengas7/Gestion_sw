import json
import time
from datetime import datetime, timezone

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response


# Rutas que no necesitan registrarse en auditoría
SKIP_PATHS = {
    "/api/health",
    "/api/docs",
    "/api/redoc",
    "/openapi.json",
    "/favicon.ico",
}


class AuditMiddleware(BaseHTTPMiddleware):
    """
    RNF-S04 ISO 27001 — Registro de Auditoría.

    Registra cada request con:
      - Timestamp exacto con zona horaria
      - Usuario autenticado (si aplica)
      - Dirección IP del cliente
      - Método HTTP y endpoint
      - Código de respuesta
      - Tiempo de respuesta en ms

    En desarrollo los logs se imprimen en consola.
    En producción se deben persistir en la tabla audit_logs de PostgreSQL
    usando el servicio de auditoría (ver app/services/auditoria_service.py).
    """

    async def dispatch(self, request: Request, call_next) -> Response:

        # Saltar rutas que no requieren auditoría
        if request.url.path in SKIP_PATHS:
            return await call_next(request)

        # Capturar datos del request antes de procesarlo
        start_time   = time.time()
        ip_address   = self._get_client_ip(request)
        method       = request.method
        path         = request.url.path
        query_params = str(request.query_params) if request.query_params else None

        # Procesar el request
        response = await call_next(request)

        # Calcular duración
        duration_ms = round((time.time() - start_time) * 1000, 2)

        # Extraer usuario del header inyectado por el JWT middleware
        # (el router de auth lo setea con request.state.user_id)
        user_id = getattr(request.state, "user_id", "anonymous")

        # Construir entrada de auditoría
        audit_entry = {
            "timestamp":    datetime.now(timezone.utc).isoformat(),
            "user_id":      user_id,
            "ip_address":   ip_address,
            "method":       method,
            "endpoint":     path,
            "query_params": query_params,
            "status_code":  response.status_code,
            "duration_ms":  duration_ms,
        }

        # Registrar — en producción reemplazar con llamada al servicio de BD
        self._log(audit_entry, response.status_code)

        return response

    # ── Helpers ──────────────────────────────────────────────────────────────

    @staticmethod
    def _get_client_ip(request: Request) -> str:
        """
        Intenta obtener la IP real del cliente.
        Considera proxies y balanceadores de carga.
        """
        # Header estándar de proxies (nginx, cloudflare, etc.)
        forwarded_for = request.headers.get("X-Forwarded-For")
        if forwarded_for:
            # Puede venir como "ip1, ip2, ip3" — la primera es el cliente real
            return forwarded_for.split(",")[0].strip()

        real_ip = request.headers.get("X-Real-IP")
        if real_ip:
            return real_ip

        if request.client:
            return request.client.host

        return "unknown"

    @staticmethod
    def _log(entry: dict, status_code: int) -> None:
        """
        Imprime el log con nivel visual según el código de respuesta.
        Formato: [AUDIT] [NIVEL] json_entry
        """
        if status_code >= 500:
            nivel = "ERROR  "
        elif status_code >= 400:
            nivel = "WARNING"
        else:
            nivel = "INFO   "

        print(f"[AUDIT] [{nivel}] {json.dumps(entry, ensure_ascii=False)}")