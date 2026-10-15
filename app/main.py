import html
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from app.controllers.api.agenda_api import router as agenda_api_router
from app.controllers.web.admin_web import router as admin_web_router
from app.controllers.web.agenda_web import router as agenda_web_router
from app.controllers.web.auth_web import router as auth_web_router
from app.controllers.web.calculation_web import router as calculation_web_router
from app.controllers.web.client_web import router as client_web_router
from app.controllers.web.dashboard_web import router as dashboard_web_router
from app.controllers.web.process_web import router as process_web_router
from app.controllers.web.report_web import router as report_web_router
from app.core.config import get_settings
from app.core.errors import DomainError
from app.core.logging import configure_logging
from app.core.middleware import SecurityHeadersMiddleware


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging()
    yield


app = FastAPI(
    title="Agenda FM Cálculos",
    description="Sistema web de gestão de processos judiciais, cálculos trabalhistas e produção operacional.",
    version="0.1.0",
    lifespan=lifespan,
)

# Middleware de cabeçalhos de segurança (OWASP)
app.add_middleware(SecurityHeadersMiddleware)

# Arquivos estáticos
app.mount("/static", StaticFiles(directory="app/static"), name="static")


# Tratamento padronizado de exceções de domínio
@app.exception_handler(DomainError)
async def domain_error_handler(request: Request, exc: DomainError):
    if request.url.path.startswith("/api/"):
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.message, "errors": exc.errors},
        )
    safe_message = html.escape(str(exc.message))
    return HTMLResponse(
        content=f"""
        <!DOCTYPE html>
        <html><head><title>Erro</title><link rel="stylesheet" href="/static/vendor/bootstrap/bootstrap.min.css"></head>
        <body class="p-5 bg-light">
          <div class="card p-4 mx-auto" style="max-width: 500px;">
            <h4 class="text-danger mb-2">Atenção</h4>
            <p>{safe_message}</p>
            <a href="javascript:history.back()" class="btn btn-secondary btn-sm">Voltar</a>
          </div>
        </body></html>
        """,
        status_code=exc.status_code,
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    if request.url.path.startswith("/api/"):
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.detail},
            headers=exc.headers,
        )
    if exc.status_code == status.HTTP_401_UNAUTHORIZED:
        return RedirectResponse(url="/auth/login", status_code=status.HTTP_302_FOUND)

    safe_detail = html.escape(str(exc.detail))
    return HTMLResponse(
        content=f"""
        <!DOCTYPE html>
        <html><head><title>Erro {exc.status_code}</title><link rel="stylesheet" href="/static/vendor/bootstrap/bootstrap.min.css"></head>
        <body class="p-5 bg-light">
          <div class="card p-4 mx-auto" style="max-width: 500px;">
            <h4 class="text-danger mb-2">Erro {exc.status_code}</h4>
            <p>{safe_detail}</p>
            <a href="/dashboard" class="btn btn-primary btn-sm">Ir para o Dashboard</a>
          </div>
        </body></html>
        """,
        status_code=exc.status_code,
    )


# Rota raiz
@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse(url="/dashboard", status_code=status.HTTP_302_FOUND)


# Healthcheck para Docker e monitoramento
@app.get("/health", tags=["Infraestrutura"])
def health_check():
    return {"status": "ok", "app": "Agenda FM Calculos", "environment": get_settings().app_env}


# Inclusão dos Roteadores Web
app.include_router(auth_web_router)
app.include_router(dashboard_web_router)
app.include_router(agenda_web_router)
app.include_router(client_web_router)
app.include_router(process_web_router)
app.include_router(calculation_web_router)
app.include_router(report_web_router)
app.include_router(admin_web_router)

# Inclusão dos Roteadores API (/api/v1)
app.include_router(agenda_api_router, prefix="/api/v1")
