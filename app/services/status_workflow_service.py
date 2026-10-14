from datetime import date
from sqlalchemy.orm import Session

from app.core.clock import Clock, get_clock
from app.core.errors import ConflictError, InvalidTransitionError, PermissionDeniedError, ValidationError
from app.core.permissions import can_perform_status_transition
from app.models.calculation import Calculation
from app.models.enums import CalculationStatus, HistoryAction, RoleCode
from app.models.history import CalculationHistory
from app.models.production import ProductionRecord
from app.repositories.calculation_repo import CalculationRepository
from app.repositories.history_repo import HistoryRepository
from app.repositories.production_repo import ProductionRepository

# Grafo de transições válidas no domínio
VALID_TRANSITIONS: dict[CalculationStatus, set[CalculationStatus]] = {
    CalculationStatus.NAO_INICIADO: {CalculationStatus.EM_ANDAMENTO},
    CalculationStatus.EM_ANDAMENTO: {CalculationStatus.EM_REVISAO, CalculationStatus.NAO_INICIADO},
    CalculationStatus.EM_REVISAO: {CalculationStatus.CORRECAO, CalculationStatus.CONCLUIDO},
    CalculationStatus.CORRECAO: {CalculationStatus.EM_REVISAO, CalculationStatus.CONCLUIDO},
    CalculationStatus.CONCLUIDO: {
        CalculationStatus.ENTREGUE,
        CalculationStatus.EM_REVISAO,
        CalculationStatus.CORRECAO,
    },
    CalculationStatus.ENTREGUE: {CalculationStatus.CORRECAO},
}


class StatusWorkflowService:
    def __init__(self, db: Session, clock: Clock | None = None) -> None:
        self.db = db
        self.clock = clock or get_clock()
        self.calc_repo = CalculationRepository(db)
        self.history_repo = HistoryRepository(db)
        self.prod_repo = ProductionRepository(db)

    def change_status(
        self,
        calculation_id: int,
        target_status: CalculationStatus,
        user_id: int,
        user_roles: list[str],
        reason_notes: str | None = None,
    ) -> Calculation:
        # Trava pessimista na linha do cálculo para evitar condições de corrida
        calc = self.calc_repo.get_by_id(calculation_id, for_update=True)
        if not calc:
            raise ConflictError("Cálculo não encontrado para atualização de status.")

        current = CalculationStatus(calc.status)
        if current == target_status:
            raise InvalidTransitionError(f"O cálculo já está no status {current.label}.")

        # 1. Validação estrutural do fluxo
        allowed = VALID_TRANSITIONS.get(current, set())
        if target_status not in allowed:
            raise InvalidTransitionError(
                f"Transição não permitida: de '{current.label}' para '{target_status.label}'."
            )

        # 2. Pré-requisitos de atribuição
        if target_status == CalculationStatus.EM_ANDAMENTO and not calc.calculator_id:
            raise ValidationError("É obrigatório atribuir um calculista antes de iniciar a execução.")

        if target_status == CalculationStatus.EM_REVISAO and not calc.reviewer_id:
            raise ValidationError("É obrigatório atribuir um revisor antes de enviar para revisão.")

        # 3. Validação de permissões baseada no perfil e usuário
        if not can_perform_status_transition(
            user_id=user_id,
            user_roles=user_roles,
            current_status=current,
            target_status=target_status,
            calculator_id=calc.calculator_id,
            reviewer_id=calc.reviewer_id,
        ):
            raise PermissionDeniedError(
                f"Você não tem permissão para transitar este cálculo de '{current.label}' para '{target_status.label}'."
            )

        now_utc = self.clock.now()
        local_today = self.clock.today()

        # 4. Atualização de status e carimbo
        calc.status = target_status.value
        old_first_completed = calc.first_completed_at

        # 5. Regra de Produção: Somente no status CONCLUIDO e exatamente 1 vez
        if target_status == CalculationStatus.CONCLUIDO:
            if not calc.first_completed_at:
                calc.first_completed_at = now_utc

            # Computa produção para o calculista atribuído
            if calc.calculator_id:
                reference_month = date(local_today.year, local_today.month, 1)
                prod_record = ProductionRecord(
                    calculation_id=calc.id,
                    calculator_id=calc.calculator_id,
                    client_id=calc.process.client_id,
                    completed_at=now_utc,
                    reference_month=reference_month,
                )
                self.prod_repo.record_production_if_absent(prod_record)

        # 6. Trilha de auditoria
        notes_suffix = f" - Obs: {reason_notes}" if reason_notes else ""
        self.history_repo.add_entry(
            CalculationHistory(
                calculation_id=calc.id,
                user_id=user_id,
                action=HistoryAction.STATUS_CHANGED.value,
                field_name="status",
                old_value=current.value,
                new_value=f"{target_status.value}{notes_suffix}",
                created_at=now_utc,
            )
        )

        self.db.commit()
        self.db.refresh(calc)
        return calc

    def get_allowed_transitions(
        self,
        calculation: Calculation,
        user_id: int,
        user_roles: list[str],
    ) -> list[CalculationStatus]:
        current = CalculationStatus(calculation.status)
        possible = VALID_TRANSITIONS.get(current, set())
        allowed: list[CalculationStatus] = []
        for target in possible:
            if can_perform_status_transition(
                user_id=user_id,
                user_roles=user_roles,
                current_status=current,
                target_status=target,
                calculator_id=calculation.calculator_id,
                reviewer_id=calculation.reviewer_id,
            ):
                allowed.append(target)
        return sorted(allowed, key=lambda s: s.value)
