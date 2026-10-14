# Arquitetura do Sistema — Agenda FM Cálculos

## 1. Visão Geral da Arquitetura

O sistema adota o padrão **MVC (Model-View-Controller)** adaptado para aplicações web modernas em Python, complementado por camadas explícitas de **Services** (lógica de negócios e fluxos de estado) e **Repositories** (abstração de persistência), garantindo manutenibilidade, separação de responsabilidades e alta cobertura de testes.

```mermaid
flowchart TD
    Client["Navegador (Desktop / Tablet)"]
    
    subgraph AppContainer["Container Docker: app (FastAPI)"]
        direction TB
        MW["Middlewares: Sessão Auth, CSRF, Logging, ErrorHandler"]
        
        subgraph ControllersLayer["Controllers"]
            WebCtrl["Web Controllers (HTML + HTMX via Jinja2)"]
            ApiCtrl["API Controllers (/api/v1 - JSON)"]
        end
        
        subgraph ServicesLayer["Services (Regras de Negócio)"]
            AuthSvc["Auth & User Service"]
            WorkflowSvc["Status Workflow & Audit Service"]
            ProdSvc["Production Service (Idempotente)"]
            DeadlineSvc["Deadline Service (Categorização)"]
            DashSvc["Dashboard & Analytics Service"]
            ReportSvc["Report & Excel Service"]
        end
        
        subgraph RepositoriesLayer["Repositories (Acesso a Dados)"]
            Repos["Client, Process, Calculation, History, Production, Goal Repositories"]
        end
        
        subgraph CoreLayer["Core & Infraestrutura"]
            DB["SQLAlchemy 2.x Engine & SessionLocal"]
            Clock["Clock Service (America/Sao_Paulo)"]
            Security["Argon2 Hash & Session Tokens"]
            Perms["RBAC Permissions Matrix"]
        end
    end
    
    subgraph DataTier["Banco de Dados Relacional"]
        PG[("PostgreSQL 16")]
    end

    Client -->|Requisições HTTP| MW
    MW --> WebCtrl & ApiCtrl
    WebCtrl & ApiCtrl --> ServicesLayer
    ServicesLayer --> RepositoriesLayer
    ServicesLayer --> CoreLayer
    RepositoriesLayer --> DB
    DB --> PG
```

---

## 2. Divisão de Camadas e Responsabilidades

| Camada | Diretório | Responsabilidade |
|---|---|---|
| **Core** | `app/core/` | Configurações (`pydantic-settings`), conexão DB, relógio temporal (`Clock`), segurança (Argon2), matriz de permissões RBAC e proteções CSRF. |
| **Models** | `app/models/` | Entidades mapeadas no SQLAlchemy 2.x com convenção uniforme de constraints e tipagem de enums. |
| **Schemas** | `app/schemas/` | DTOs e contratos de dados tipados com Pydantic v2 para validação e serialização de dados de entrada/saída. |
| **Repositories** | `app/repositories/` | Consultas especializadas, paginação e isolamento do SQLAlchemy. |
| **Services** | `app/services/` | Orquestração das regras de negócio: máquina de estados, idempotência de produção, cálculo de prazos, agregação de métricas e geração de planilhas. |
| **Controllers (Web)** | `app/controllers/web/` | Rotas que renderizam páginas HTML e fragmentos HTMX, tratando formulários e cookies de sessão. |
| **Controllers (API)** | `app/controllers/api/` | Rotas REST em `/api/v1` que retornam JSON (usadas pelo FullCalendar e testes de integração). |
| **Templates & Static** | `app/templates/`, `app/static/` | Apresentação visual limpa, responsiva e semântica com Jinja2, Bootstrap 5 e componentes estáticos vendorizados. |
| **Migrations** | `migrations/` | Versionamento estrutural do esquema do PostgreSQL através do Alembic. |

---

## 3. Segurança e Sessões

- **Autenticação Baseada em Sessão no Servidor:** Ao logar, um token aleatório criptograficamente seguro (`secrets.token_urlsafe(32)`) é gerado. Apenas o hash SHA-256 do token é salvo no banco de dados (`user_sessions`).
- **Cookies Seguros:** O token trafega em cookie com sinalizadores `HttpOnly`, `SameSite=Lax` e `Secure` (configurável para HTTPS em produção).
- **Proteção CSRF:** Formulários POST/PUT/DELETE utilizam token sincronizado validado por middleware.
- **Hash de Senhas:** Algoritmo Argon2 via biblioteca `pwdlib[argon2]`.
- **Filtro de Logs Sensíveis:** Mecanismo de logging configurado para mascarar chaves sensíveis (`senha`, `password`, `token`, `secret`).
- **Segurança RBAC no Backend:** As permissões são validadas na camada de serviço/dependência do FastAPI, garantindo que usuários comuns não alterem prazos ou acessem processos indevidos via chamada direta de API.
