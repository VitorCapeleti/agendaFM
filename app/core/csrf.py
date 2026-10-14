import hmac
import secrets

from app.core.config import get_settings


def generate_csrf_token(session_id: str) -> str:
    """Gera token CSRF assinado vinculado ao identificador de sessão."""
    settings = get_settings()
    salt = secrets.token_hex(8)
    msg = f"{session_id}:{salt}".encode()
    signature = hmac.new(settings.secret_key.encode(), msg, "sha256").hexdigest()
    return f"{salt}:{signature}"


def validate_csrf_token(token: str, session_id: str) -> bool:
    if not token or ":" not in token:
        return False
    salt, signature = token.split(":", 1)
    settings = get_settings()
    msg = f"{session_id}:{salt}".encode()
    expected = hmac.new(settings.secret_key.encode(), msg, "sha256").hexdigest()
    return hmac.compare_digest(signature, expected)
