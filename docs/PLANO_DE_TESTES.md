# Plano de Testes — Agenda FM Cálculos

Estratégia de garantia de qualidade e especificação dos 14 cenários mínimos obrigatórios descritos na Seção 11 do `CONTEXT.md`.

---

## 1. Estratégia de Testes

Os testes são divididos em:
1. **Testes Unitários:** Validação isolada de lógicas de negócio puras (máquina de estados, classificação temporal de prazos, cálculo de metas). Executados rapidamente com injeção de relógio falso (`FixedClock`).
2. **Testes de Integração:** Validação da persistência de banco de dados no PostgreSQL (relacionamentos, triggers/constraints, transações `SELECT ... FOR UPDATE` concorrentes, relatórios agregados e leitura de planilhas Excel exportadas).
3. **Testes de Ponta a Ponta (E2E / API):** Requisições simuladas via `TestClient` (HTTPX) validando o fluxo completo de autenticação, RBAC, formulários e respostas HTTP.

---

## 2. Matriz dos 14 Cenários Obrigatórios

| # | Cenário | Tipo de Teste | Critério de Aceitação |
|---|---|---|---|
| **C01** | Um cliente pode possuir vários processos | Integração | Criar 1 cliente e associar múltiplos processos distintos. Validação de cascata e contagem. |
| **C02** | Um processo pode possuir vários cálculos | Integração | Criar 1 processo e cadastrar múltiplos cálculos com tipos diferentes (ex: Sentença e Agravo). |
| **C03** | Cada cálculo mantém seus próprios prazos e responsáveis | Integração | Alterar prazos e calculista de um cálculo sem impactar cálculos irmãos no mesmo processo. |
| **C04** | Prazo interno pode ser anterior ao prazo fatal | Unitário / Model | Validação da constraint: aceita `interno < fatal` e `interno == fatal`; rejeita `interno > fatal`. |
| **C05** | Categorias de prazo respeitam limites definidos | Unitário | Testar limites exatos usando `FixedClock`: `hoje - 1` (Vencido), `hoje` (Hoje), `hoje + 1` (Amanhã), `hoje + 2 e + 3` (Até 3 dias), `hoje + 4` (Futuro). |
| **C06** | Apenas usuários autorizados modificam a agenda | Integração / RBAC | Calculista tentando editar prazo/responsável recebe HTTP 403. Coordenador/Admin obtém sucesso. |
| **C07** | Transições de status respeitam as regras implementadas | Unitário / Serviço | Testar todas as transições válidas e rejeitar transições ilegais (ex: `Não iniciado -> Concluído` direto). |
| **C08** | Primeira conclusão gera exatamente 1 registro de produção | Integração | Ao transitar para `CONCLUIDO`, exatamente 1 registro é criado em `production_records` e `first_completed_at` é preenchido. |
| **C09** | Reabertura, revisão e correção não duplicam produção | Integração | Ciclo `Concluído -> Revisão -> Correção -> Concluído` resulta em exatamente 1 registro de produção. |
| **C10** | Requisições concorrentes não criam produção duplicada | Integração (Threads) | Execução concorrente de transição para conclusão em threads simultâneas: 1 tem sucesso e nenhuma duplicação ocorre. |
| **C11** | Relatórios distinguem processos de cálculos | Integração | Em um cliente com 2 processos e 10 cálculos, o relatório de casos reporta 2 processos e o de cálculos reporta 10. |
| **C12** | Exportações Excel contêm os dados e filtros esperados | Integração | Baixar o `.xlsx` gerado, ler com `openpyxl` e verificar cabeçalhos, totais e dados das células. |
| **C13** | Migrações Alembic aplicam com sucesso em banco vazio | Infraestrutura | Executar `alembic upgrade head`, `downgrade base` e `upgrade head` novamente sem falhas. |
| **C14** | Ambiente Docker inicia e executa operações essenciais | Infraestrutura / E2E | Subida dos containers com `docker compose`, verificação do endpoint `/health` e persistência de dados após restart. |

---

## 3. Execução dos Testes Automatizados

Para executar toda a suíte de testes no ambiente PostgreSQL isolado:
```bash
docker compose --profile test run --rm tests
```
