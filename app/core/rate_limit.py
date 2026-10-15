from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
import threading
import time


@dataclass
class RateLimitEntry:
    failure_timestamps: list[float] = field(default_factory=list)


class LoginRateLimiter:
    """
    Controlador de taxa de requisições de login em memória (thread-safe).
    Bloqueia temporariamente IPs ou contas após excesso de tentativas falhas consecutivas.
    """

    def __init__(self, max_attempts: int = 5, window_seconds: int = 60) -> None:
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds
        self._lock = threading.Lock()
        self._entries: dict[str, RateLimitEntry] = defaultdict(RateLimitEntry)

    def _cleanup_old(self, entry: RateLimitEntry, now: float) -> None:
        threshold = now - self.window_seconds
        entry.failure_timestamps = [t for t in entry.failure_timestamps if t > threshold]

    def is_rate_limited(self, key: str) -> tuple[bool, int]:
        """
        Retorna (True, segundos_restantes) se a chave atingiu o limite de falhas na janela.
        Retorna (False, 0) caso contrário.
        """
        now = time.time()
        with self._lock:
            entry = self._entries[key]
            self._cleanup_old(entry, now)
            if len(entry.failure_timestamps) >= self.max_attempts:
                oldest_in_window = entry.failure_timestamps[0]
                remaining = int(self.window_seconds - (now - oldest_in_window))
                return True, max(1, remaining)
            return False, 0

    def record_failure(self, key: str) -> None:
        """Registra uma tentativa com falha para a chave."""
        now = time.time()
        with self._lock:
            entry = self._entries[key]
            self._cleanup_old(entry, now)
            entry.failure_timestamps.append(now)

    def reset(self, key: str) -> None:
        """Limpa as tentativas falhas ao autenticar com sucesso."""
        with self._lock:
            self._entries.pop(key, None)

    def clear_all(self) -> None:
        """Limpa todas as entradas (útil em testes)."""
        with self._lock:
            self._entries.clear()


# Instância global padrão: máx 5 falhas por 60 segundos
login_rate_limiter = LoginRateLimiter(max_attempts=5, window_seconds=60)
