# Roadmap de Desenvolvimento do MVP — Agenda FM Cálculos

Status de acompanhamento das fases do projeto definidas no `CONTEXT.md`.

---

## 🏁 Progresso das Fases

- [x] **Fase 0: Planejamento & Arquitetura**
  - [x] Inspeção do documento `.docx` de requisitos
  - [x] Análise dos prints reais da reunião com o Legal Manager (`imagesHelp/`)
  - [x] Alinhamento e aprovação do plano de implementação
  - [x] Estrutura da documentação em `docs/` (`REQUISITOS`, `ARQUITETURA`, `MODELO_DE_DADOS`, `REGRAS_DE_NEGOCIO`, `DECISOES_TECNICAS`, `PLANO_DE_TESTES`, `ROADMAP_MVP`, `ROTEIRO_TESTE_USUARIOS`)
  - [x] Download e vendorização de assets de frontend (Bootstrap 5, Icons, FullCalendar, TomSelect, HTMX, Inter)

- [ ] **Fase 1: Fundação & Infraestrutura**
  - [x] Dockerfile multi-stage e `docker-compose.yml` (Postgres 16 + App + Test)
  - [x] Configurações de ambiente (`.env.example`, `app/core/config.py`)
  - [x] Conexão com banco de dados, Base e SessionLocal (`app/core/db.py`)
  - [x] Clock injetável (`app/core/clock.py`), Hashing Argon2 (`app/core/security.py`), Erros e Logging
  - [ ] Modelos de banco de dados (`roles`, `users`, `user_roles`, `user_sessions`, `clients`)
  - [ ] Configuração do Alembic e Migração Inicial
  - [ ] Comandos CLI (`create-admin`, `seed-demo`)

- [ ] **Fase 2: Processos e Cálculos**
  - [ ] Modelos `processes`, `calculation_types`, `calculations`, `calculation_history`
  - [ ] CRUD e telas de Clientes e Processos (com indicador de dias e atalhos)
  - [ ] CRUD e telas de Cálculos (atribuição de calculista/revisor, prazos interno e fatal)
  - [ ] Histórico auditável de alterações no cálculo

- [ ] **Fase 3: Agenda e Fluxo Operacional**
  - [ ] Tela de Agenda com FullCalendar (visão diária, semanal e mensal)
  - [ ] Visão em Lista de Prazos com filtros e alertas de vencimento sem sobreposição
  - [ ] Máquina de estados e transições de status com validação RBAC
  - [ ] Restrição estrita de modificação de agenda para Coordenador/Admin

- [ ] **Fase 4: Produção e Dashboard**
  - [ ] Registro de produção idempotente na conclusão (1 cálculo = exatamente 1 produção)
  - [ ] Cadastro e gestão de Metas Mensais
  - [ ] Dashboard com indicadores em tempo real (vencidas, hoje, amanhã, por calculista, meta vs. realizado)

- [ ] **Fase 5: Relatórios, Exportação Excel e Validação**
  - [ ] Relatório 1: Produção por calculista
  - [ ] Relatório 2: Casos por cliente (sem duplicação por cálculos)
  - [ ] Relatório 3: Cálculos por cliente no mês
  - [ ] Exportação dos 3 relatórios em planilha Excel (`.xlsx`) via OpenPyXL
  - [ ] Execução e validação dos 14 cenários de teste automatizados
  - [ ] Validação do container Docker e persistência
