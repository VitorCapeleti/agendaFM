import argparse
from datetime import date, timedelta
import getpass
import sys

from app.core.config import get_settings
from app.core.db import SessionLocal
from app.core.security import hash_password, validate_password_strength
from app.models.calculation import Calculation, CalculationType
from app.models.client import Client
from app.models.enums import CalculationStatus, Priority, ProcessPhase, ProcessStatus, RoleCode
from app.models.history import CalculationHistory
from app.models.process import Process
from app.models.user import Role, User, UserRole
from app.services.status_workflow_service import StatusWorkflowService


def create_admin():
    print("=== Criação de Administrador do Sistema ===")
    name = input("Nome completo: ").strip()
    email = input("E-mail: ").strip().lower()
    password = getpass.getpass("Senha (mínimo 8 caracteres): ").strip()
    confirm_password = getpass.getpass("Confirme a senha: ").strip()

    if password != confirm_password:
        print("Erro: As senhas não conferem.")
        sys.exit(1)

    errors = validate_password_strength(password)
    if errors:
        print("Erro na senha:")
        for e in errors:
            print(f" - {e}")
        sys.exit(1)

    db = SessionLocal()
    try:
        existing = db.query(User).filter(User.email == email).first()
        if existing:
            print("Erro: Já existe um usuário cadastrado com este e-mail.")
            sys.exit(1)

        admin_role = db.query(Role).filter(Role.code == RoleCode.ADMIN.value).first()
        if not admin_role:
            print("Erro: Papel ADMIN não encontrado. Execute as migrações primeiro.")
            sys.exit(1)

        user = User(
            name=name,
            email=email,
            password_hash=hash_password(password),
            is_active=True,
        )
        db.add(user)
        db.flush()
        db.add(UserRole(user_id=user.id, role_id=admin_role.id))
        db.commit()
        print(f"Sucesso! Administrador '{name}' ({email}) criado com sucesso.")
    finally:
        db.close()


def seed_demo():
    settings = get_settings()
    if settings.is_production:
        print("Erro de Segurança: O comando seed-demo não pode ser executado em ambiente de produção.")
        sys.exit(1)

    print("=== Populando Dados Fictícios de Demonstração ===")
    db = SessionLocal()
    try:
        # 1. Usuários de teste (calculistas e revisores fictícios)
        calc_role = db.query(Role).filter(Role.code == RoleCode.CALCULISTA.value).first()
        rev_role = db.query(Role).filter(Role.code == RoleCode.REVISOR.value).first()
        coord_role = db.query(Role).filter(Role.code == RoleCode.COORDENADOR.value).first()
        admin_role = db.query(Role).filter(Role.code == RoleCode.ADMIN.value).first()

        def get_or_create_user(name: str, email: str, role: Role) -> User:
            u = db.query(User).filter(User.email == email).first()
            if not u:
                u = User(
                    name=name,
                    email=email,
                    password_hash=hash_password("FmCalculos@2026"),
                    is_active=True,
                )
                db.add(u)
                db.flush()
                db.add(UserRole(user_id=u.id, role_id=role.id))
            return u

        admin = get_or_create_user("Administrador do Sistema", "admin@fmcalculos.local", admin_role)
        coord = get_or_create_user("Coordenador Operacional", "coordenador@fmcalculos.local", coord_role)
        calc1 = get_or_create_user("Lucas Calculista Silva", "lucas@fmcalculos.local", calc_role)
        calc2 = get_or_create_user("Mariana Calculista Costa", "mariana@fmcalculos.local", calc_role)
        rev1 = get_or_create_user("Fernanda Revisora Santos", "fernanda@fmcalculos.local", rev_role)

        # 2. Clientes fictícios (escritórios contratantes)
        clients_data = [
            ("Advocacia Mendes & Associados", "12.345.678/0001-90", "contato@mendesadv.com.br"),
            ("Rocha & Oliveira Advogados Trabalhistas", "98.765.432/0001-10", "prazos@rochaoliveira.adv.br"),
            ("Silveira & Castro Consultoria Jurídica", "45.123.789/0001-55", "juridico@silveiracastro.com"),
        ]
        clients: list[Client] = []
        for name, doc, email in clients_data:
            c = db.query(Client).filter(Client.name == name).first()
            if not c:
                c = Client(name=name, document=doc, email=email, is_active=True)
                db.add(c)
                db.flush()
            clients.append(c)

        # 3. Processos fictícios (dados puramente inventados)
        today = date.today()
        processes_data = [
            ("1000123-45.2025.5.02.0001", clients[0], "José Carlos Alcantara", "Banco Exemplo S.A.", ProcessPhase.LIQUIDACAO, today - timedelta(days=20)),
            ("0010456-78.2024.5.15.0010", clients[0], "Maria de Lourdes Ferreira", "Companhia Logística XYZ", ProcessPhase.RECURSAL, today - timedelta(days=15)),
            ("1002789-12.2025.5.02.0044", clients[1], "Antonio Pereira Lima", "Indústria Metalúrgica Fictícia", ProcessPhase.LIQUIDACAO, today - timedelta(days=8)),
            ("0000321-90.2026.5.08.0100", clients[2], "Beatriz Andrade Souza", "Varejo Nacional Ltda", ProcessPhase.CONHECIMENTO, today - timedelta(days=3)),
        ]
        processes: list[Process] = []
        for number, client, claimant, defendant, phase, entry_date in processes_data:
            p = db.query(Process).filter(Process.number == number).first()
            if not p:
                p = Process(
                    number=number,
                    client_id=client.id,
                    claimant=claimant,
                    defendant=defendant,
                    phase=phase.value,
                    court="2ª Vara do Trabalho de São Paulo",
                    status=ProcessStatus.ATIVO.value,
                    entry_date=entry_date,
                    is_active=True,
                )
                db.add(p)
                db.flush()
            processes.append(p)

        # 4. Cálculos com diferentes prazos e categorias
        types = db.query(CalculationType).all()
        type_dict = {t.name: t.id for t in types}

        calcs_to_create = [
            # Vencido
            (processes[0], type_dict.get("Sentença", 1), calc1, rev1, Priority.URGENTE, today - timedelta(days=10), today - timedelta(days=3), today - timedelta(days=1), CalculationStatus.EM_ANDAMENTO),
            # Vence hoje
            (processes[0], type_dict.get("Atualização", 2), calc1, rev1, Priority.ALTA, today - timedelta(days=5), today, today, CalculationStatus.EM_ANDAMENTO),
            # Vence amanhã
            (processes[1], type_dict.get("Embargos à Execução", 3), calc2, rev1, Priority.NORMAL, today - timedelta(days=4), today, today + timedelta(days=1), CalculationStatus.NAO_INICIADO),
            # Vence em até 3 dias
            (processes[2], type_dict.get("Provisão", 1), calc2, rev1, Priority.NORMAL, today - timedelta(days=2), today + timedelta(days=1), today + timedelta(days=3), CalculationStatus.EM_ANDAMENTO),
            # Futuro
            (processes[3], type_dict.get("Agravo de Petição", 4), calc1, rev1, Priority.BAIXA, today - timedelta(days=1), today + timedelta(days=5), today + timedelta(days=8), CalculationStatus.NAO_INICIADO),
        ]

        for proc, t_id, calculator, reviewer, priority, rec_date, int_dead, fat_dead, status in calcs_to_create:
            existing_c = db.query(Calculation).filter(
                Calculation.process_id == proc.id,
                Calculation.type_id == t_id,
                Calculation.fatal_deadline == fat_dead,
            ).first()
            if not existing_c:
                c = Calculation(
                    process_id=proc.id,
                    type_id=t_id,
                    calculator_id=calculator.id,
                    reviewer_id=reviewer.id,
                    priority=priority.value,
                    status=status.value,
                    received_date=rec_date,
                    internal_deadline=int_dead,
                    fatal_deadline=fat_dead,
                    description="Cálculo demonstrativo gerado automaticamente para testes.",
                )
                db.add(c)

        db.commit()

        # 5. Simular um cálculo concluído para gerar produção
        p_extra = processes[1]
        calc_done = db.query(Calculation).filter(
            Calculation.process_id == p_extra.id,
            Calculation.status == CalculationStatus.CONCLUIDO.value,
        ).first()
        if not calc_done:
            new_c = Calculation(
                process_id=p_extra.id,
                type_id=type_dict.get("Sentença", 1),
                calculator_id=calc1.id,
                reviewer_id=rev1.id,
                priority=Priority.NORMAL.value,
                status=CalculationStatus.NAO_INICIADO.value,
                received_date=today - timedelta(days=7),
                internal_deadline=today - timedelta(days=2),
                fatal_deadline=today + timedelta(days=2),
            )
            db.add(new_c)
            db.commit()
            db.refresh(new_c)

            # Executa ciclo completo de status para testar produção
            wf = StatusWorkflowService(db)
            wf.change_status(new_c.id, CalculationStatus.EM_ANDAMENTO, calc1.id, ["CALCULISTA"])
            wf.change_status(new_c.id, CalculationStatus.EM_REVISAO, calc1.id, ["CALCULISTA"])
            wf.change_status(new_c.id, CalculationStatus.CONCLUIDO, rev1.id, ["REVISOR"])

        print("Sucesso! Banco populado com usuários, clientes, processos, cálculos e produção de teste.")
        print("Usuários de teste disponíveis (senha padrão: FmCalculos@2026):")
        print(" - Administrador: admin@fmcalculos.local")
        print(" - Coordenador: coordenador@fmcalculos.local")
        print(" - Calculista: lucas@fmcalculos.local / mariana@fmcalculos.local")
        print(" - Revisor: fernanda@fmcalculos.local")
    finally:
        db.close()


def main():
    parser = argparse.ArgumentParser(description="CLI Agenda FM Cálculos")
    subparsers = parser.add_subparsers(dest="command")

    subparsers.add_parser("create-admin", help="Cria o primeiro usuário administrador interativamente")
    subparsers.add_parser("seed-demo", help="Popula o banco com dados fictícios para testes")

    args = parser.parse_args()
    if args.command == "create-admin":
        create_admin()
    elif args.command == "seed-demo":
        seed_demo()
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
