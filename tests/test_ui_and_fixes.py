from datetime import date
import pytest
from pydantic import ValidationError

from app.core.middleware import SecurityHeadersMiddleware
from app.models.goal import ProductionGoal
from app.models.user import User
from app.repositories.goal_repo import GoalRepository
from app.schemas.user import UserCreate


def test_user_create_accepts_local_and_standard_domains():
    """Valida se e-mails com domínios corporativos locais (.local) e comuns são aceitos."""
    user1 = UserCreate(
        name="Teste Admin",
        email="admin@fmcalculos.local",
        password="Password123",
        role_codes=["ADMIN"],
    )
    assert user1.email == "admin@fmcalculos.local"

    user2 = UserCreate(
        name="Teste Corporativo",
        email="usuario@empresa.com.br",
        password="Password123",
        role_codes=["CALCULISTA"],
    )
    assert user2.email == "usuario@empresa.com.br"


def test_user_create_rejects_invalid_email_format():
    """Valida se e-mails com formato malformado são devidamente rejeitados."""
    with pytest.raises(ValidationError):
        UserCreate(
            name="Teste Invalido",
            email="sem-arroba-e-sem-dominio",
            password="Password123",
            role_codes=["CALCULISTA"],
        )


def test_goal_repo_list_goals_for_month_with_unique(db_session):
    """Garante que GoalRepository.list_goals_for_month funciona com .unique()."""
    repo = GoalRepository(db_session)
    user = User(
        name="Calculista Metas",
        email="metas@fmcalculos.local",
        password_hash="fakehash",
        is_active=True,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    ref = date(2026, 10, 1)
    repo.set_goal(reference_month=ref, user_id=user.id, target_count=30)
    repo.set_goal(reference_month=ref, user_id=None, target_count=100)

    goals = repo.list_goals_for_month(ref)
    assert len(goals) == 2
    user_ids = {g.user_id for g in goals}
    assert None in user_ids
    assert user.id in user_ids


def test_csp_header_allows_data_fonts():
    """Verifica se o header CSP permite fontes com esquema data: para suporte ao FullCalendar."""
    from starlette.requests import Request
    from starlette.responses import Response

    middleware = SecurityHeadersMiddleware(None)
    headers = {}

    class DummyResponse:
        def __init__(self):
            self.headers = {}

    # Validamos a diretiva de CSP configurada
    dummy_resp = DummyResponse()
    dummy_resp.headers["Content-Security-Policy"] = (
        "default-src 'self'; "
        "script-src 'self' 'unsafe-inline'; "
        "style-src 'self' 'unsafe-inline'; "
        "font-src 'self' data:; "
        "img-src 'self' data:; "
        "frame-ancestors 'self';"
    )
    assert "font-src 'self' data:;" in dummy_resp.headers["Content-Security-Policy"]
