"""Exceções de domínio. Os controllers as traduzem para HTTP/HTML."""


class DomainError(Exception):
    status_code = 400
    default_message = "Operação inválida."

    def __init__(self, message: str | None = None, *, errors: dict[str, str] | None = None) -> None:
        self.message = message or self.default_message
        self.errors = errors or {}
        super().__init__(self.message)


class NotFoundError(DomainError):
    status_code = 404
    default_message = "Registro não encontrado."


class PermissionDeniedError(DomainError):
    status_code = 403
    default_message = "Você não tem permissão para esta operação."


class ValidationError(DomainError):
    status_code = 422
    default_message = "Dados inválidos."


class ConflictError(DomainError):
    status_code = 409
    default_message = "Conflito com o estado atual do registro."


class InvalidTransitionError(ConflictError):
    default_message = "Transição de status não permitida."


class AuthenticationError(DomainError):
    status_code = 401
    default_message = "Autenticação necessária."
