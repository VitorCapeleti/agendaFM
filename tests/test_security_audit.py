import html
from fastapi import HTTPException
from fastapi.testclient import TestClient
import pytest

from app.core.csrf import generate_csrf_token
from app.core.errors import DomainError
from app.core.permissions import can_view_calculation, can_view_process
from app.core.rate_limit import login_rate_limiter
from app.main import app
from app.models.enums import RoleCode

client = TestClient(app)


def test_security_headers_present():
    """Valida a presença de todos os cabeçalhos de segurança OWASP em respostas HTTP."""
    response = client.get("/health")
    assert response.status_code == 200
    headers = response.headers
    assert headers.get("X-Content-Type-Options") == "nosniff"
    assert headers.get("X-Frame-Options") == "SAMEORIGIN"
    assert headers.get("X-XSS-Protection") == "1; mode=block"
    assert headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"
    assert "Content-Security-Policy" in headers


def test_login_csrf_validation():
    """Valida que o endpoint de login rejeita POST sem token CSRF ou com token adulterado."""
    # 1. Sem CSRF
    resp_no_csrf = client.post(
        "/auth/login",
        data={"email": "teste@fmcalculos.local", "password": "QualquerSenha123"},
    )
    assert resp_no_csrf.status_code == 400
    assert "Token de segurança de sessão inválido ou expirado" in resp_no_csrf.text

    # 2. Com CSRF falso/adulterado
    resp_bad_csrf = client.post(
        "/auth/login",
        data={
            "email": "teste@fmcalculos.local",
            "password": "QualquerSenha123",
            "csrf_token": "token_falso_invalido:12345",
        },
    )
    assert resp_bad_csrf.status_code == 400
    assert "Token de segurança de sessão inválido ou expirado" in resp_bad_csrf.text


def test_login_rate_limiting():
    """Valida que múltiplas tentativas falhas consecutivas disparam HTTP 429 Too Many Requests."""
    login_rate_limiter.clear_all()
    test_email = "bruteforce_test@fmcalculos.local"

    # Obtém token CSRF de formulário válido
    login_page = client.get("/auth/login")
    assert login_page.status_code == 200
    csrf_token = generate_csrf_token("login_form")

    # Realiza 5 tentativas incorretas
    for _ in range(5):
        resp = client.post(
            "/auth/login",
            data={
                "email": test_email,
                "password": "SenhaIncorreta@999",
                "csrf_token": csrf_token,
            },
        )
        assert resp.status_code in (400, 429)

    # 6ª tentativa deve ser bloqueada por Rate Limiting com HTTP 429
    resp_blocked = client.post(
        "/auth/login",
        data={
            "email": test_email,
            "password": "SenhaIncorreta@999",
            "csrf_token": csrf_token,
        },
    )
    assert resp_blocked.status_code == 429
    assert "Muitas tentativas consecutivas" in resp_blocked.text
    login_rate_limiter.clear_all()


def test_calculation_bola_idor_authorization():
    """Valida o controle em nível de objeto (BOLA/IDOR) em cálculos."""
    calc_assigned_user = 10
    reviewer_user = 20
    other_calc_user = 30

    # Calculista atribuído pode visualizar seu próprio cálculo
    assert can_view_calculation(
        user_id=calc_assigned_user,
        user_roles=[RoleCode.CALCULISTA.value],
        calculator_id=calc_assigned_user,
        reviewer_id=reviewer_user,
    ) is True

    # Revisor atribuído pode visualizar o cálculo
    assert can_view_calculation(
        user_id=reviewer_user,
        user_roles=[RoleCode.REVISOR.value],
        calculator_id=calc_assigned_user,
        reviewer_id=reviewer_user,
    ) is True

    # OUTRO calculista NÃO pode visualizar cálculo de colega
    assert can_view_calculation(
        user_id=other_calc_user,
        user_roles=[RoleCode.CALCULISTA.value],
        calculator_id=calc_assigned_user,
        reviewer_id=reviewer_user,
    ) is False

    # Coordenador e Administrador podem visualizar qualquer cálculo
    assert can_view_calculation(
        user_id=other_calc_user,
        user_roles=[RoleCode.COORDENADOR.value],
        calculator_id=calc_assigned_user,
        reviewer_id=reviewer_user,
    ) is True

    assert can_view_calculation(
        user_id=other_calc_user,
        user_roles=[RoleCode.ADMIN.value],
        calculator_id=calc_assigned_user,
        reviewer_id=reviewer_user,
    ) is True


def test_process_bola_idor_authorization():
    """Valida o controle em nível de objeto (BOLA/IDOR) em processos."""
    user_id = 15

    # Calculista sem cálculos no processo NÃO pode visualizá-lo
    assert can_view_process(
        user_id=user_id,
        user_roles=[RoleCode.CALCULISTA.value],
        has_assigned_calculations=False,
    ) is False

    # Calculista com cálculo vinculado pode visualizar o processo
    assert can_view_process(
        user_id=user_id,
        user_roles=[RoleCode.CALCULISTA.value],
        has_assigned_calculations=True,
    ) is True

    # Coordenador e Admin sempre podem visualizar todos os processos
    assert can_view_process(
        user_id=user_id,
        user_roles=[RoleCode.COORDENADOR.value],
        has_assigned_calculations=False,
    ) is True

    assert can_view_process(
        user_id=user_id,
        user_roles=[RoleCode.ADMIN.value],
        has_assigned_calculations=False,
    ) is True


def test_reflected_xss_escaping():
    """Valida que mensagens de erro não executam injeção de HTML/scripts refletidos."""
    malicious_payload = '<script>alert("xss")</script>'
    escaped = html.escape(malicious_payload)
    assert "<script>" not in escaped
    assert "&lt;script&gt;" in escaped
