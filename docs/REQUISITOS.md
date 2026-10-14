# Requisitos do Sistema — Agenda FM Cálculos

Documento consolidado de requisitos funcionais e não-funcionais, extraído do arquivo `Agenda_FM_Calculos - Estrutura].docx`, do `CONTEXT.md` e das reuniões de alinhamento.

---

## 1. Requisitos Funcionais (RF)

### 1.1 Clientes
- **RF01:** Cadastro e manutenção de Clientes (nome, documento CPF/CNPJ opcional, e-mail, telefone, observações, status ativo/inativo).
- **RF02:** Consulta e listagem de clientes com busca textual.

### 1.2 Processos Judiciais
- **RF03:** Cadastro de Processos vinculados a um Cliente.
- **RF04:** Registro de atributos do processo:
  - Número único do processo (formato CNJ recomendado: `NNNNNNN-DD.AAAA.J.TR.OOOO`).
  - Cliente contratante (escritório ou tomador).
  - Reclamante (parte contrária).
  - Reclamada (parte principal / empresa atendida).
  - Fase processual (Conhecimento, Recursal, Liquidação, Execução, Encerrado).
  - Tribunal e Vara (ex: TRT 2 / 44ª Vara).
  - Situação / Status do Processo (Ativo, Suspenso, Arquivado).
  - Data de entrada no escritório.
  - Observações gerais.
- **RF05:** Listagem de processos com filtros (por cliente, número, fase, status) e indicador visual de "dias desde a entrada".
- **RF06:** Detalhamento do processo exibindo todos os cálculos/tarefas vinculados e atalho para criar novo cálculo direto no processo.

### 1.3 Tarefas / Cálculos
- **RF07:** Cadastro de Cálculos vinculados a um Processo (e consequentemente ao Cliente do processo).
- **RF08:** Atributos do cálculo:
  - Tipo de Cálculo (cadastrável pelo Administrador).
  - Calculista responsável (usuário com perfil Calculista).
  - Revisor responsável (usuário com perfil Revisor ou Coordenador).
  - Prioridade (Baixa, Normal, Alta, Urgente).
  - Data de recebimento.
  - Prazo fatal (obrigatório).
  - Prazo interno (opcional, pode ser anterior ao prazo fatal).
  - Descrição / Instruções do cálculo e observações.
- **RF09:** Validação de prazos: o prazo interno não pode ser posterior ao prazo fatal.
- **RF10:** Gerenciamento dos Tipos de Cálculo (ex: Provisão, Sentença, Atualização, Embargos, Agravo de Petição, Esclarecimentos Periciais, Adequação) exclusivo para Administradores.

### 1.4 Agenda e Prazos
- **RF11:** Visualização da agenda em três modos de calendário: Diário, Semanal e Mensal.
- **RF12:** Visualização em modo Lista com ordenação por urgência de prazo.
- **RF13:** Filtros na agenda por:
  - Cliente
  - Calculista
  - Status do cálculo
  - Tipo de cálculo
  - Categoria de prazo (Vencido, Vence hoje, Vence amanhã, Até 3 dias, Futuro)
- **RF14:** Alertas de prazo categorizados sem sobreposição para prazo interno e fatal:
  - *Vencido:* data < hoje
  - *Vence hoje:* data == hoje
  - *Vence amanhã:* data == hoje + 1 dia
  - *Vence em até 3 dias:* hoje + 2 dias <= data <= hoje + 3 dias
  - *Futuro:* data > hoje + 3 dias
  - Cálculos já concluídos ou entregues não exibem alertas de vencimento pendente.

### 1.5 Ciclo de Vida e Mudanças de Status
- **RF15:** Suporte aos status: `Não iniciado`, `Em andamento`, `Em revisão`, `Correção`, `Concluído`, `Entregue`.
- **RF16:** Validação estrita de transições de status no backend:
  - Só permite iniciar cálculo se houver calculista atribuído.
  - Só permite enviar para revisão se houver revisor atribuído.
  - Calculista pode mover: `Não iniciado → Em andamento`, `Em andamento → Em revisão`, `Correção → Em revisão`.
  - Revisor pode mover: `Em revisão → Correção`, `Em revisão → Concluído`, `Correção → Concluído`.
  - Coordenador/Admin pode executar todas as transições válidas, incluindo `Concluído → Entregue` e reaberturas.
- **RF17:** Registro auditável em banco (`calculation_history`) a cada mudança de status, alteração de prazos ou reatribuição de calculista/revisor.

### 1.6 Regra de Produção Operacional
- **RF18:** Contabilização automática e idempotente da produção do calculista no momento em que o cálculo atinge `Concluído` pela primeira vez.
- **RF19:** Se o cálculo for devolvido para revisão ou correção e retornar a `Concluído`, **não deve ser contabilizado novamente** (1 cálculo = exatamente 1 produção).
- **RF20:** Bloqueio de duplicidade em concorrência via transação de banco com trava pessimista e restrição única de banco (`UNIQUE calculation_id`).

### 1.7 Dashboard Operacional
- **RF21:** Indicadores em tempo real:
  - Quantidade de cálculos vencidos.
  - Quantidade de cálculos vencendo hoje.
  - Quantidade de cálculos vencendo amanhã.
  - Total de cálculos em andamento e em revisão.
  - Total de cálculos concluídos no mês corrente.
  - Produção acumulada no mês vs. Meta mensal configurada.
  - Tabela resumo de distribuição e produção por calculista.

### 1.8 Relatórios e Exportação Excel
- **RF22:** Relatório 1 — **Produção por calculista no mês**: cálculos concluídos por profissional, meta individual e percentual atingido.
- **RF23:** Relatório 2 — **Casos (processos) por cliente**: contagem de processos distintos de cada cliente, sem multiplicar pela quantidade de cálculos.
- **RF24:** Relatório 3 — **Cálculos por cliente no mês**: quantidade de cálculos concluídos no período para cada cliente contratante.
- **RF25:** Exportação dos três relatórios para formato Excel (`.xlsx`) formatado com cabeçalho de filtros e data de emissão.

---

## 2. Requisitos Não-Funcionais (RNF)

- **RNF01 (Stack Backend):** Python 3.12, FastAPI, SQLAlchemy 2.x, Alembic, Pydantic v2.
- **RNF02 (Banco de Dados):** PostgreSQL 16 com persistência em volume Docker nomeado (`pgdata`).
- **RNF03 (Containerização):** Execução integral via Docker e Docker Compose (`docker compose up --build`).
- **RNF04 (Frontend & Design):** Interface server-side com Jinja2, HTMX, Bootstrap 5 customizado (moderno, profissional, sóbrio), componentes FullCalendar 6 e TomSelect, totalmente responsiva (desktop e tablet).
- **RNF05 (Segurança):** Senhas com hash Argon2, sessões com cookies seguros HttpOnly/SameSite, proteção CSRF, sanitização de entrada, segredos isolados em `.env`.
- **RNF06 (Permissões RBAC):** Controle de acesso baseado em papéis aplicado no backend.
- **RNF07 (Testabilidade):** Cobertura de testes unitários e de integração com pytest em banco de dados isolado.
- **RNF08 (Tempo e Fusos):** Consistência temporal baseada no timezone `America/Sao_Paulo` com classe `Clock` injetável.
