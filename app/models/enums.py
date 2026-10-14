from enum import StrEnum


class RoleCode(StrEnum):
    ADMIN = "ADMIN"
    COORDENADOR = "COORDENADOR"
    CALCULISTA = "CALCULISTA"
    REVISOR = "REVISOR"

    @property
    def label(self) -> str:
        return ROLE_LABELS[self]


ROLE_LABELS = {
    RoleCode.ADMIN: "Administrador",
    RoleCode.COORDENADOR: "Coordenador",
    RoleCode.CALCULISTA: "Calculista",
    RoleCode.REVISOR: "Revisor",
}


class CalculationStatus(StrEnum):
    NAO_INICIADO = "NAO_INICIADO"
    EM_ANDAMENTO = "EM_ANDAMENTO"
    EM_REVISAO = "EM_REVISAO"
    CORRECAO = "CORRECAO"
    CONCLUIDO = "CONCLUIDO"
    ENTREGUE = "ENTREGUE"

    @property
    def label(self) -> str:
        return STATUS_LABELS[self]

    @property
    def is_closed(self) -> bool:
        """Cálculos fechados não geram alertas de prazo."""
        return self in (CalculationStatus.CONCLUIDO, CalculationStatus.ENTREGUE)


STATUS_LABELS = {
    CalculationStatus.NAO_INICIADO: "Não iniciado",
    CalculationStatus.EM_ANDAMENTO: "Em andamento",
    CalculationStatus.EM_REVISAO: "Em revisão",
    CalculationStatus.CORRECAO: "Correção",
    CalculationStatus.CONCLUIDO: "Concluído",
    CalculationStatus.ENTREGUE: "Entregue",
}

OPEN_STATUSES = tuple(s for s in CalculationStatus if not s.is_closed)
CLOSED_STATUSES = tuple(s for s in CalculationStatus if s.is_closed)


class Priority(StrEnum):
    BAIXA = "BAIXA"
    NORMAL = "NORMAL"
    ALTA = "ALTA"
    URGENTE = "URGENTE"

    @property
    def label(self) -> str:
        return {"BAIXA": "Baixa", "NORMAL": "Normal", "ALTA": "Alta", "URGENTE": "Urgente"}[self.value]

    @property
    def weight(self) -> int:
        return {"BAIXA": 0, "NORMAL": 1, "ALTA": 2, "URGENTE": 3}[self.value]


class ProcessPhase(StrEnum):
    CONHECIMENTO = "CONHECIMENTO"
    RECURSAL = "RECURSAL"
    LIQUIDACAO = "LIQUIDACAO"
    EXECUCAO = "EXECUCAO"
    ENCERRADO = "ENCERRADO"

    @property
    def label(self) -> str:
        return {
            "CONHECIMENTO": "Conhecimento",
            "RECURSAL": "Recursal",
            "LIQUIDACAO": "Liquidação",
            "EXECUCAO": "Execução",
            "ENCERRADO": "Encerrado",
        }[self.value]


class ProcessStatus(StrEnum):
    ATIVO = "ATIVO"
    SUSPENSO = "SUSPENSO"
    ARQUIVADO = "ARQUIVADO"

    @property
    def label(self) -> str:
        return {"ATIVO": "Ativo", "SUSPENSO": "Suspenso", "ARQUIVADO": "Arquivado"}[self.value]


class HistoryAction(StrEnum):
    CREATED = "CREATED"
    FIELD_CHANGED = "FIELD_CHANGED"
    ASSIGNMENT_CHANGED = "ASSIGNMENT_CHANGED"
    STATUS_CHANGED = "STATUS_CHANGED"
    DELETED = "DELETED"

    @property
    def label(self) -> str:
        return {
            "CREATED": "Criação",
            "FIELD_CHANGED": "Alteração de dado",
            "ASSIGNMENT_CHANGED": "Alteração de responsável",
            "STATUS_CHANGED": "Mudança de status",
            "DELETED": "Exclusão",
        }[self.value]


class DeadlineCategory(StrEnum):
    VENCIDO = "VENCIDO"
    HOJE = "HOJE"
    AMANHA = "AMANHA"
    ATE_3_DIAS = "ATE_3_DIAS"
    FUTURO = "FUTURO"

    @property
    def label(self) -> str:
        return {
            "VENCIDO": "Vencido",
            "HOJE": "Vence hoje",
            "AMANHA": "Vence amanhã",
            "ATE_3_DIAS": "Vence em até 3 dias",
            "FUTURO": "Futuro",
        }[self.value]


class DeadlineKind(StrEnum):
    INTERNO = "INTERNO"
    FATAL = "FATAL"

    @property
    def label(self) -> str:
        return "Prazo interno" if self is DeadlineKind.INTERNO else "Prazo fatal"
