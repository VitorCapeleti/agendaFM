# Decisões Técnicas — Agenda FM Cálculos

Registro das decisões arquiteturais e técnicas adotadas para a construção do MVP da Agenda FM Cálculos.

---

## 1. Stack Tecnológica

### Backend: FastAPI + SQLAlchemy 2.x
- **Decisão:** FastAPI escolhido no lugar de Flask.
- **Justificativa:** Validação automática e tipagem estrita com Pydantic v2, injeção de dependências nativa (ideal para autenticação e RBAC), geração automática de documentação OpenAPI para endpoints JSON e facilidade de integração com templates Jinja2.
- **ORM:** SQLAlchemy 2.x com driver `psycopg` (v3). Utilizado no modo síncrono para simplicidade de transações ACID e suporte robusto a `SELECT ... FOR UPDATE`.

### Frontend: Server-Side Rendering (Jinja2 + HTMX + FullCalendar + Bootstrap 5)
- **Decisão:** Arquitetura SSR com reatividade HTMX, sem framework SPA separado (React/Angular/Vue).
- **Justificativa:** Atende aos requisitos com um único container de aplicação, reduz drasticamente a complexidade de deploy, elimina pipelines de build JS pesados em produção e acelera a validação com usuários reais. Os componentes FullCalendar 6 e TomSelect foram baixados e vendorizados em `app/static/vendor/` para independência total de CDNs externas.

### Banco de Dados: PostgreSQL 16
- **Decisão:** PostgreSQL oficial como único banco em todos os ambientes (desenvolvimento, testes e produção).
- **Justificativa:** Garantia estrita de consistência transacional, suporte a `UNIQUE NULLS NOT DISTINCT` (para metas de escritório), restrições de integridade e consultas analíticas para relatórios. SQLite foi expressamente descartado por incompatibilidades com concorrência e tipos de data/hora.

---

## 2. Decisões Específicas do Domínio Jurídico

### 2.1 Distinção entre Cliente e Partes do Processo
- Conforme identificado na análise dos prints da reunião do Legal Manager, o **Cliente** é o contratante da FM Cálculos (geralmente um escritório de advocacia parceiro ou empresa cliente).
- As **Partes** (Reclamante e Reclamada) são os polos da ação trabalhista no tribunal. O sistema armazena ambos separadamente para viabilizar relatórios corretos de "Cálculos por Cliente" e "Casos por Cliente".

### 2.2 Granularidade dos Prazos
- O sistema armazena prazos como `DATE` (sem horário) para simplificar a operação de cálculo judicial, onde prazos processuais fatais vencem ao fim do expediente do dia. Horários opcionais foram postergados para versões futuras.

### 2.3 Idempotência da Produção
- Para garantir que cálculos com histórico de retrabalho (`Concluído → Revisão → Correção → Concluído`) computem estritamente 1 unidade de produção, a tabela `production_records` impõe `UNIQUE (calculation_id)`. O código utiliza inserção condicional e persistência do timestamp `first_completed_at`.

---

## 3. Matriz de Perfis e Permissões de Acesso

- **Administrador:** Acesso irrestrito a todos os módulos, configurações de tipos de cálculo, usuários e edição de agenda.
- **Coordenador:** Distribui tarefas, define prazos, altera calculistas e revisores, cadastra processos e clientes, acessa relatórios e agenda global.
- **Calculista e Revisor:** Visibilidade restrita aos processos e cálculos em que estão atribuídos (princípio do menor privilégio e LGPD). Podem alterar apenas os status atribuídos à sua alçada.
