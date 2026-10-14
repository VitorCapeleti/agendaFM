import logging
import sys

from app.core.config import get_settings

SENSITIVE_KEYS = ("password", "senha", "token", "secret", "csrf")


class RedactingFilter(logging.Filter):
    """Evita que senhas/tokens apareçam em logs por descuido."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.args, dict):
            record.args = {
                k: ("***" if any(s in k.lower() for s in SENSITIVE_KEYS) else v)
                for k, v in record.args.items()
            }
        return True


def configure_logging() -> None:
    settings = get_settings()
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)s [%(name)s] %(message)s")
    )
    handler.addFilter(RedactingFilter())
    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(settings.log_level.upper())
    # Logs de acesso do uvicorn não incluem corpo nem cookies.
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)
