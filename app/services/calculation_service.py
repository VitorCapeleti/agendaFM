from __future__ import annotations

from datetime import date
from sqlalchemy.orm import Session

from app.core.clock import Clock, get_clock
from app.core.errors import ConflictError, NotFoundError, ValidationError
from app.models.calculation import Calculation, CalculationType
from app.models.enums import CalculationStatus, HistoryAction
from app.models.history import CalculationHistory
from app.repositories.calculation_repo import CalculationRepository
from app.repositories.history_repo import HistoryRepository
from app.repositories.process_repo import ProcessRepository
from app.repositories.user_repo import UserRepository
from app.schemas.calculation import CalculationCreate, CalculationTypeCreate, CalculationTypeUpdate, CalculationUpdate


class CalculationService:
    def __init__(self, db: Session, clock: Clock | None = None) -> None:
        self.db = db
        self.clock = clock or get_clock()
        self.repo = CalculationRepository(db)
        self.process_repo = ProcessRepository(db)
        self.user_repo = UserRepository(db)
        self.history_repo = HistoryRepository(db)

    def get_by_id(self, calculation_id: int) -> Calculation:
        calc = self.repo.get_by_id(calculation_id)
        if not calc:
            raise NotFoundError("Cálculo não encontrado.")
        return calc

    def list(
        self,
        client_id: int | None = None,
        process_id: int | None = None,
        type_id: int | None = None,
        calculator_id: int | None = None,
        reviewer_id: int | None = None,
        status: str | None = None,
        statuses: list[str] | None = None,
        fatal_date_from: date | None = None,
        fatal_date_to: date | None = None,
        assigned_user_id: int | None = None,
    ) -> list[Calculation]:
        return list(
            self.repo.list(
                client_id=client_id,
                process_id=process_id,
                type_id=type_id,
                calculator_id=calculator_id,
                reviewer_id=reviewer_id,
                status=status,
                statuses=statuses,
                fatal_date_from=fatal_date_from,
                fatal_date_to=fatal_date_to,
                assigned_user_id=assigned_user_id,
            )
        )

    def create(self, data: CalculationCreate, current_user_id: int | None = None) -> Calculation:
        process = self.process_repo.get_by_id(data.process_id)
        if not process:
            raise NotFoundError("Processo não encontrado.")

        ctype = self.repo.get_type_by_id(data.type_id)
        if not ctype:
            raise NotFoundError("Tipo de cálculo não encontrado.")

        if data.internal_deadline and data.internal_deadline > data.fatal_deadline:
            raise ValidationError("O prazo interno não pode ser posterior ao prazo fatal.")

        calc = Calculation(
            process_id=data.process_id,
            type_id=data.type_id,
            calculator_id=data.calculator_id,
            reviewer_id=data.reviewer_id,
            priority=data.priority.value,
            status=CalculationStatus.NAO_INICIADO.value,
            received_date=data.received_date,
            internal_deadline=data.internal_deadline,
            fatal_deadline=data.fatal_deadline,
            description=data.description.strip() if data.description else None,
            notes=data.notes.strip() if data.notes else None,
        )
        saved = self.repo.create(calc)

        # Trilha de auditoria: criação
        self.history_repo.add_entry(
            CalculationHistory(
                calculation_id=saved.id,
                user_id=current_user_id,
                action=HistoryAction.CREATED.value,
                field_name=None,
                old_value=None,
                new_value=f"Cálculo cadastrado (Tipo: {ctype.name})",
                created_at=self.clock.now(),
            )
        )
        self.db.commit()
        return saved

    def update(self, calculation_id: int, data: CalculationUpdate, current_user_id: int | None = None) -> Calculation:
        calc = self.get_by_id(calculation_id)
        now = self.clock.now()

        # Validação cruzada de datas
        new_internal = data.internal_deadline if data.internal_deadline is not None else calc.internal_deadline
        new_fatal = data.fatal_deadline if data.fatal_deadline is not None else calc.fatal_deadline
        if new_internal and new_fatal and new_internal > new_fatal:
            raise ValidationError("O prazo interno não pode ser posterior ao prazo fatal.")

        # Auditoria de mudanças
        if data.type_id is not None and data.type_id != calc.type_id:
            old_type = calc.calculation_type.name if calc.calculation_type else str(calc.type_id)
            new_type = self.repo.get_type_by_id(data.type_id)
            calc.type_id = data.type_id
            self.history_repo.add_entry(
                CalculationHistory(
                    calculation_id=calc.id,
                    user_id=current_user_id,
                    action=HistoryAction.FIELD_CHANGED.value,
                    field_name="tipo_de_calculo",
                    old_value=old_type,
                    new_value=new_type.name if new_type else str(data.type_id),
                    created_at=now,
                )
            )

        if data.calculator_id is not None and data.calculator_id != calc.calculator_id:
            old_calc_name = calc.calculator.name if calc.calculator else "Não atribuído"
            new_calc = self.user_repo.get_by_id(data.calculator_id) if data.calculator_id else None
            calc.calculator_id = data.calculator_id
            self.history_repo.add_entry(
                CalculationHistory(
                    calculation_id=calc.id,
                    user_id=current_user_id,
                    action=HistoryAction.ASSIGNMENT_CHANGED.value,
                    field_name="calculista",
                    old_value=old_calc_name,
                    new_value=new_calc.name if new_calc else "Não atribuído",
                    created_at=now,
                )
            )

        if data.reviewer_id is not None and data.reviewer_id != calc.reviewer_id:
            old_rev_name = calc.reviewer.name if calc.reviewer else "Não atribuído"
            new_rev = self.user_repo.get_by_id(data.reviewer_id) if data.reviewer_id else None
            calc.reviewer_id = data.reviewer_id
            self.history_repo.add_entry(
                CalculationHistory(
                    calculation_id=calc.id,
                    user_id=current_user_id,
                    action=HistoryAction.ASSIGNMENT_CHANGED.value,
                    field_name="revisor",
                    old_value=old_rev_name,
                    new_value=new_rev.name if new_rev else "Não atribuído",
                    created_at=now,
                )
            )

        if data.fatal_deadline is not None and data.fatal_deadline != calc.fatal_deadline:
            self.history_repo.add_entry(
                CalculationHistory(
                    calculation_id=calc.id,
                    user_id=current_user_id,
                    action=HistoryAction.FIELD_CHANGED.value,
                    field_name="prazo_fatal",
                    old_value=str(calc.fatal_deadline),
                    new_value=str(data.fatal_deadline),
                    created_at=now,
                )
            )
            calc.fatal_deadline = data.fatal_deadline

        if data.internal_deadline is not None and data.internal_deadline != calc.internal_deadline:
            self.history_repo.add_entry(
                CalculationHistory(
                    calculation_id=calc.id,
                    user_id=current_user_id,
                    action=HistoryAction.FIELD_CHANGED.value,
                    field_name="prazo_interno",
                    old_value=str(calc.internal_deadline) if calc.internal_deadline else "Nenhum",
                    new_value=str(data.internal_deadline) if data.internal_deadline else "Nenhum",
                    created_at=now,
                )
            )
            calc.internal_deadline = data.internal_deadline

        if data.priority is not None and data.priority.value != calc.priority:
            calc.priority = data.priority.value

        if data.received_date is not None:
            calc.received_date = data.received_date
        if data.description is not None:
            calc.description = data.description.strip() if data.description else None
        if data.notes is not None:
            calc.notes = data.notes.strip() if data.notes else None

        updated = self.repo.update(calc)
        return updated

    # Tipos de Cálculo
    def list_types(self, active_only: bool = True) -> list[CalculationType]:
        return list(self.repo.list_types(active_only=active_only))

    def create_type(self, data: CalculationTypeCreate) -> CalculationType:
        name = data.name.strip()
        existing = self.repo.get_type_by_name(name)
        if existing:
            raise ConflictError("Já existe um tipo de cálculo com este nome.")
        ctype = CalculationType(name=name, is_active=True)
        return self.repo.create_type(ctype)

    def update_type(self, type_id: int, data: CalculationTypeUpdate) -> CalculationType:
        ctype = self.repo.get_type_by_id(type_id)
        if not ctype:
            raise NotFoundError("Tipo de cálculo não encontrado.")
        if data.name:
            name = data.name.strip()
            existing = self.repo.get_type_by_name(name)
            if existing and existing.id != ctype.id:
                raise ConflictError("Já existe outro tipo de cálculo com este nome.")
            ctype.name = name
        if data.is_active is not None:
            ctype.is_active = data.is_active
        return self.repo.update_type(ctype)
