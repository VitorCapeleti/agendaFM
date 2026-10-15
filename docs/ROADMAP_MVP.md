# Roadmap de Desenvolvimento do MVP — Agenda FM Cálculos

Status de acompanhamento das fases do projeto definidas no `CONTEXT.md`.

---

## 🏁 Progresso das Fases (100% Concluído)

- [x] **Fase 0: Planejamento & Arquitetura**
  - [x] Inspeção do documento `.docx` de requisitos
  - [x] Análise dos prints reais da reunião com o Legal Manager (`imagesHelp/`)
  - [x] Alinhamento e aprovação do plano de implementação
  - [x] Estrutura da documentação em `docs/` (`REQUISITOS`, `ARQUITETURA`, `MODELO_DE_DADOS`, `REGRAS_DE_NEGOCIO`, `DECISOES_TECNICAS`, `PLANO_DE_TESTES`, `ROADMAP_MVP`, `ROTEIRO_TESTE_USUARIOS`)
  - [x] Download e vendorização de assets de frontend (Bootstrap 5, Icons, FullCalendar, TomSelect, HTMX, Inter)

- [x] **Fase 1: Fundação & Infraestrutura**
  - [x] Dockerfile multi-stage e `docker-compose.yml` (Postgres 16 + App + Test)
  - [x] Configurações de ambiente (`.env.example`, `app/core/config.py`)
  - [x] Conexão com banco de dados, Base e SessionLocal (`app/core/db.py`)
  - [x] Clock injetável (`app/core/clock.py`), Hashing Argon2 (`app/core/security.py`), Erros e Logging
  - [x] Modelos de banco de dados (`roles`, `users`, `user_roles`, `user_sessions`, `clients`)
  - [x] Configuração do Alembic e Migração Inicial (`0001_initial_schema.py`)
  - [x] Comandos CLI (`create-admin`, `seed-demo`)

- [x] **Fase 2: Processos e Cálculos**
  - [x] Modelos `processes`, `calculation_types`, `calculations`, `calculation_history`
  - [x] CRUD e telas de Clientes e Processos (com indicador de dias e atalhos)
  - [x] CRUD e telas de Cálculos (atribuição de calculista/revisor, prazos interno e fatal)
  - [x] Histórico auditável de alterações no cálculo (`calculation_history`)

- [x] **Fase 3: Agenda e Fluxo Operacional**
  - [x] Tela de Agenda com FullCalendar v6 (visão mensal com eventos coloridos e interativos)
  - [x] Visão em Lista de Prazos com filtros e alertas de vencimento sem sobreposição (`Vencido`, `Hoje`, `Amanhã`, `Até 3 dias`, `Futuro`)
  - [x] Máquina de estados e transições de status com validação RBAC estrita
  - [x] Restrição estrita de modificação de agenda para Coordenador/Admin

- [x] **Fase 4: Produção e Dashboard**
  - [x] Registro de produção idempotente na conclusão (`UNIQUE calculation_id`, 1 cálculo = exatamente 1 produção)
  - [x] Cadastro e gestão de Metas Mensais (globais e individuais)
  - [x] Dashboard com indicadores em tempo real (vencidas, hoje, amanhã, por calculista, meta vs. realizado)

- [x] **Fase 5: Relatórios, Exportação Excel e Validação**
  - [x] Relatório 1: Produção por calculista
  - [x] Relatório 2: Casos por cliente (sem duplicação por cálculos)
  - [x] Relatório 3: Cálculos por cliente no mês
  - [x] Exportação dos 3 relatórios em planilha Excel (`.xlsx`) via OpenPyXL
  - [x] Execução e validação dos 14 cenários de teste automatizados (13 testes no pytest rodando em banco Postgres efêmero)
  - [x] Validação do container Docker e persistência (PostgreSQL 16)
  - [x] Repositório versionado e sincronizado no GitHub: `https://github.com/VitorCapeleti/agendaFM`
