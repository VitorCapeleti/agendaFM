import hashlib
import secrets

from pwdlib import PasswordHash
from pwdlib.hashers.argon2 import Argon2Hasher

_password_hash = PasswordHash((Argon2Hasher(),))

MIN_PASSWORD_LENGTH = 8


def hash_password(password: str) -> str:
    return _password_hash.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return _password_hash.verify(password, password_hash)
    except Exception:  # hash corrompido ou formato desconhecido
        return False


# Hash fixo usado para equalizar o tempo de resposta quando o e-mail não existe.
DUMMY_PASSWORD_HASH = hash_password(secrets.token_urlsafe(16))


def generate_token() -> str:
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    """Tokens de sessão são armazenados apenas como SHA-256."""
    return hashlib.sha256(token.encode()).hexdigest()


def validate_password_strength(password: str) -> list[str]:
    errors: list[str] = []
    if len(password) < MIN_PASSWORD_LENGTH:
        errors.append(f"A senha deve ter pelo menos {MIN_PASSWORD_LENGTH} caracteres.")
    if password.isdigit() or password.isalpha():
        errors.append("A senha deve combinar letras e números ou símbolos.")
    return errors
