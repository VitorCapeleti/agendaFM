# Modelo de Dados — Agenda FM Cálculos

## 1. Diagrama Entidade-Relacionamento

```mermaid
erDiagram
    CLIENT ||--o{ PROCESS : "possui"
    PROCESS ||--o{ CALCULATION : "possui"
    CALCULATION_TYPE ||--o{ CALCULATION : "classifica"
    USER ||--o{ CALCULATION : "atribuído como calculista"
    USER ||--o{ CALCULATION : "atribuído como revisor"
    USER }o--o{ ROLE : "possui papéis via user_roles"
    USER ||--o{ USER_SESSION : "autentica"
    CALCULATION ||--o{ CALCULATION_HISTORY : "registra eventos"
    CALCULATION ||--o| PRODUCTION_RECORD : "gera (no máximo 1)"
    USER ||--o{ PRODUCTION_RECORD : "computa produção"
    USER ||--o{ PRODUCTION_GOAL : "meta individual (opcional)"
```

---

## 2. Dicionário de Tabelas e Atributos

### 2.1 `roles`
Armazena os perfis de acesso do sistema (populada na migração inicial).
- `id`: INT (PK)
- `code`: VARCHAR(30) UNIQUE NOT NULL (`ADMIN`, `COORDENADOR`, `CALCULISTA`, `REVISOR`)
- `name`: VARCHAR(50) NOT NULL

### 2.2 `users`
Usuários do sistema.
- `id`: INT (PK)
- `name`: VARCHAR(150) NOT NULL
- `email`: VARCHAR(255) UNIQUE NOT NULL (normalizado em minúsculas)
- `password_hash`: VARCHAR(255) NOT NULL (Argon2)
- `is_active`: BOOLEAN NOT NULL DEFAULT TRUE
- `created_at`: TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
- `updated_at`: TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP

### 2.3 `user_roles`
Tabela associativa de papéis por usuário.
- `user_id`: INT (FK -> users.id ON DELETE CASCADE)
- `role_id`: INT (FK -> roles.id ON DELETE CASCADE)
- *PK Composta:* `(user_id, role_id)`

### 2.4 `user_sessions`
Sessões ativas no servidor.
- `id`: INT (PK)
- `token_hash`: VARCHAR(64) UNIQUE NOT NULL (SHA-256 do token de cookie)
- `user_id`: INT (FK -> users.id ON DELETE CASCADE)
- `expires_at`: TIMESTAMPTZ NOT NULL
- `created_at`: TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
- `revoked_at`: TIMESTAMPTZ NULL

### 2.5 `clients`
Clientes contratantes da FM Cálculos (escritórios de advocacia ou empresas).
- `id`: INT (PK)
- `name`: VARCHAR(200) NOT NULL
- `document`: VARCHAR(30) NULL (CPF ou CNPJ)
- `email`: VARCHAR(255) NULL
- `phone`: VARCHAR(50) NULL
- `notes`: TEXT NULL
- `is_active`: BOOLEAN NOT NULL DEFAULT TRUE
- `created_at`: TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
- `updated_at`: TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP

### 2.6 `processes`
Processos judiciais sob gestão.
- `id`: INT (PK)
- `number`: VARCHAR(50) UNIQUE NOT NULL (Número do processo / CNJ)
- `client_id`: INT (FK -> clients.id ON DELETE RESTRICT) NOT NULL
- `claimant`: VARCHAR(200) NOT NULL (Reclamante / Parte Contrária)
- `defendant`: VARCHAR(200) NULL (Reclamada / Parte Principal)
- `phase`: VARCHAR(30) NOT NULL (`CONHECIMENTO`, `RECURSAL`, `LIQUIDACAO`, `EXECUCAO`, `ENCERRADO`)
- `court`: VARCHAR(150) NULL (Tribunal / Comarca / Vara)
- `status`: VARCHAR(30) NOT NULL DEFAULT 'ATIVO' (`ATIVO`, `SUSPENSO`, `ARQUIVADO`)
- `entry_date`: DATE NOT NULL (Data de entrada no escritório)
- `notes`: TEXT NULL
- `is_active`: BOOLEAN NOT NULL DEFAULT TRUE
- `created_at`: TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
- `updated_at`: TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP

### 2.7 `calculation_types`
Tipos de cálculo cadastráveis exclusivamente pelo Administrador.
- `id`: INT (PK)
- `name`: VARCHAR(100) UNIQUE NOT NULL
- `is_active`: BOOLEAN NOT NULL DEFAULT TRUE
- `created_at`: TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP

### 2.8 `calculations`
Tarefas de cálculo trabalhista vinculadas ao processo.
- `id`: INT (PK)
- `process_id`: INT (FK -> processes.id ON DELETE RESTRICT) NOT NULL
- `type_id`: INT (FK -> calculation_types.id ON DELETE RESTRICT) NOT NULL
- `calculator_id`: INT (FK -> users.id ON DELETE SET NULL) NULL (Calculista)
- `reviewer_id`: INT (FK -> users.id ON DELETE SET NULL) NULL (Revisor)
- `priority`: VARCHAR(20) NOT NULL DEFAULT 'NORMAL' (`BAIXA`, `NORMAL`, `ALTA`, `URGENTE`)
- `status`: VARCHAR(30) NOT NULL DEFAULT 'NAO_INICIADO' (`NAO_INICIADO`, `EM_ANDAMENTO`, `EM_REVISAO`, `CORRECAO`, `CONCLUIDO`, `ENTREGUE`)
- `received_date`: DATE NOT NULL (Data de recebimento da demanda)
- `internal_deadline`: DATE NULL (Prazo interno / "Data da Tarefa")
- `fatal_deadline`: DATE NOT NULL (Prazo fatal / "Data Fatal")
- `description`: TEXT NULL
- `notes`: TEXT NULL
- `first_completed_at`: TIMESTAMPTZ NULL (Carimbo da primeira conclusão)
- `is_deleted`: BOOLEAN NOT NULL DEFAULT FALSE
- `created_at`: TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
- `updated_at`: TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
- *Check Constraint:* `internal_deadline IS NULL OR internal_deadline <= fatal_deadline`

### 2.9 `calculation_history`
Trilha de auditoria imutável dos cálculos.
- `id`: INT (PK)
- `calculation_id`: INT (FK -> calculations.id ON DELETE CASCADE) NOT NULL
- `user_id`: INT (FK -> users.id ON DELETE SET NULL) NULL
- `action`: VARCHAR(30) NOT NULL (`CREATED`, `FIELD_CHANGED`, `ASSIGNMENT_CHANGED`, `STATUS_CHANGED`, `DELETED`)
- `field_name`: VARCHAR(50) NULL
- `old_value`: TEXT NULL
- `new_value`: TEXT NULL
- `created_at`: TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP

### 2.10 `production_records`
Registro de produção individual, com garantia de unicidade estrita por cálculo.
- `id`: INT (PK)
- `calculation_id`: INT (FK -> calculations.id ON DELETE RESTRICT) UNIQUE NOT NULL
- `calculator_id`: INT (FK -> users.id ON DELETE RESTRICT) NOT NULL
- `client_id`: INT (FK -> clients.id ON DELETE RESTRICT) NOT NULL (Snapshot do cliente no momento da conclusão)
- `completed_at`: TIMESTAMPTZ NOT NULL
- `reference_month`: DATE NOT NULL (Primeiro dia do mês no timezone `America/Sao_Paulo`)
- *Restrição Unique:* `UNIQUE(calculation_id)`
- *Índice Composto:* `(reference_month, calculator_id)`

### 2.11 `production_goals`
Metas de produção mensais para calculistas ou para o escritório global.
- `id`: INT (PK)
- `reference_month`: DATE NOT NULL (Primeiro dia do mês)
- `user_id`: INT (FK -> users.id ON DELETE CASCADE) NULL (NULL = Meta global do escritório)
- `target_count`: INT NOT NULL
- *Restrição Unique:* `UNIQUE NULLS NOT DISTINCT (reference_month, user_id)` (PostgreSQL 15+)
