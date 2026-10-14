import pytest

from app.core.errors import PermissionDeniedError
from app.core.permissions import assert_can_manage_agenda, can_manage_agenda, can_perform_status_transition
from app.models.enums import CalculationStatus, RoleCode


def test_agenda_modification_permissions():
    """Cenário C06: Apenas coordenadores e administradores podem modificar a agenda."""
    # Administrador pode modificar
    assert can_manage_agenda([RoleCode.ADMIN.value]) is True

    # Coordenador pode modificar
    assert can_manage_agenda([RoleCode.COORDENADOR.value]) is True

    # Calculista e Revisor NÃO podem modificar agenda
    assert can_manage_agenda([RoleCode.CALCULISTA.value]) is False
    assert can_manage_agenda([RoleCode.REVISOR.value]) is False
    assert can_manage_agenda([RoleCode.CALCULISTA.value, RoleCode.REVISOR.value]) is False

    # Validação com exceção
    with pytest.raises(PermissionDeniedError):
        assert_can_manage_agenda([RoleCode.CALCULISTA.value])


def test_status_transition_rbac_restrictions():
    """Cenário C06: Calculistas e revisores só transitam status nos cálculos atribuídos a eles."""
    user_calc_id = 10
    user_rev_id = 20
    other_user_id = 99

    # Calculista atribuído pode iniciar seu cálculo
    assert can_perform_status_transition(
        user_id=user_calc_id,
        user_roles=[RoleCode.CALCULISTA.value],
        current_status=CalculationStatus.NAO_INICIADO,
        target_status=CalculationStatus.EM_ANDAMENTO,
        calculator_id=user_calc_id,
        reviewer_id=user_rev_id,
    ) is True

    # Outro calculista NÃO pode iniciar cálculo alheio
    assert can_perform_status_transition(
        user_id=other_user_id,
        user_roles=[RoleCode.CALCULISTA.value],
        current_status=CalculationStatus.NAO_INICIADO,
        target_status=CalculationStatus.EM_ANDAMENTO,
        calculator_id=user_calc_id,
        reviewer_id=user_rev_id,
    ) is False
