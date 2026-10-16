from __future__ import annotations

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from app.core.config import get_settings


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """
    Middleware de segurança que adiciona cabeçalhos HTTP defensivos recomendados
    pela OWASP contra Clickjacking, MIME-sniffing, injeções e ataques de canal.
    """

    async def dispatch(self, request: Request, call_next) -> Response:
        response = await call_next(request)
        settings = get_settings()

        headers = response.headers
        headers["X-Content-Type-Options"] = "nosniff"
        headers["X-Frame-Options"] = "SAMEORIGIN"
        headers["X-XSS-Protection"] = "1; mode=block"
        headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        headers["Permissions-Policy"] = (
            "accelerometer=(), camera=(), geolocation=(), gyroscope=(), "
            "magnetometer=(), microphone=(), payment=(), usb=()"
        )
        headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline'; "
            "style-src 'self' 'unsafe-inline'; "
            "font-src 'self' data:; "
            "img-src 'self' data:; "
            "frame-ancestors 'self';"
        )

        # Se executando em modo seguro/HTTPS, reforça com HSTS
        is_https = request.url.scheme == "https" or request.headers.get("x-forwarded-proto") == "https"
        if settings.cookie_secure or is_https:
            headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"

        return response
