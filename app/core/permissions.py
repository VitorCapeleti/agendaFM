from collections.abc import Iterable

from app.core.errors import PermissionDeniedError
from app.models.enums import CalculationStatus, RoleCode


def has_any_role(user_roles: Iterable[str], *allowed_roles: RoleCode) -> bool:
    role_set = set(user_roles)
    if RoleCode.ADMIN in role_set:
        return True
    return any(r in role_set for r in allowed_roles)


def can_manage_users(user_roles: Iterable[str]) -> bool:
    return RoleCode.ADMIN in set(user_roles)


def can_manage_calculation_types(user_roles: Iterable[str]) -> bool:
    return RoleCode.ADMIN in set(user_roles)


def can_manage_goals(user_roles: Iterable[str]) -> bool:
    return has_any_role(user_roles, RoleCode.COORDENADOR)


def can_manage_clients_and_processes(user_roles: Iterable[str]) -> bool:
    return has_any_role(user_roles, RoleCode.COORDENADOR)


def can_manage_agenda(user_roles: Iterable[str]) -> bool:
    """Apenas administradores e coordenadores podem criar, editar cálculos e alterar prazos/responsáveis."""
    return has_any_role(user_roles, RoleCode.COORDENADOR)


def can_view_reports(user_roles: Iterable[str]) -> bool:
    return has_any_role(user_roles, RoleCode.COORDENADOR)


def can_view_all_calculations(user_roles: Iterable[str]) -> bool:
    return has_any_role(user_roles, RoleCode.COORDENADOR)


def can_view_calculation(
    user_id: int,
    user_roles: Iterable[str],
    calculator_id: int | None,
    reviewer_id: int | None,
) -> bool:
    """Verifica se o usuário tem permissão para visualizar os detalhes de um cálculo específico."""
    if can_view_all_calculations(user_roles):
        return True
    return user_id == calculator_id or user_id == reviewer_id


def can_view_process(
    user_id: int,
    user_roles: Iterable[str],
    has_assigned_calculations: bool,
) -> bool:
    """Verifica se o usuário pode visualizar um processo. Coordenador/Admin vê tudo; calculista/revisor apenas se atua em cálculo vinculado."""
    if can_manage_clients_and_processes(user_roles):
        return True
    return has_assigned_calculations


def can_perform_status_transition(
    user_id: int,
    user_roles: Iterable[str],
    current_status: CalculationStatus,
    target_status: CalculationStatus,
    calculator_id: int | None,
    reviewer_id: int | None,
) -> bool:
    roles = set(user_roles)
    is_coord_or_admin = RoleCode.ADMIN in roles or RoleCode.COORDENADOR in roles
    is_calculator = user_id == calculator_id
    is_reviewer = user_id == reviewer_id

    # Coordenadores e administradores podem realizar qualquer transição válida
    if is_coord_or_admin:
        return True

    # Calculista atribuído
    if is_calculator:
        if current_status == CalculationStatus.NAO_INICIADO and target_status == CalculationStatus.EM_ANDAMENTO:
            return True
        if current_status == CalculationStatus.EM_ANDAMENTO and target_status == CalculationStatus.EM_REVISAO:
            return True
        if current_status == CalculationStatus.CORRECAO and target_status == CalculationStatus.EM_REVISAO:
            return True

    # Revisor atribuído
    if is_reviewer:
        if current_status == CalculationStatus.EM_REVISAO and target_status in (
            CalculationStatus.CORRECAO,
            CalculationStatus.CONCLUIDO,
        ):
            return True
        if current_status == CalculationStatus.CORRECAO and target_status == CalculationStatus.CONCLUIDO:
            return True

    return False


def assert_can_manage_agenda(user_roles: Iterable[str]) -> None:
    if not can_manage_agenda(user_roles):
        raise PermissionDeniedError("Apenas coordenadores e administradores podem modificar a agenda e prazos.")
