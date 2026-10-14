# Regras de Negócio — Agenda FM Cálculos

## 1. Separação Processo vs. Cálculo
- Um **Processo Judicial** representa a ação no tribunal (número único, reclamante, reclamada, cliente contratante).
- Um processo pode ter múltiplos **Cálculos** ao longo de seu ciclo (ex: Provisão inicial, Sentença, Atualização para acordo, Embargos à Execução, Agravo de Petição).
- Cada cálculo possui vida própria: seus próprios prazos (interno e fatal), seu calculista atribuído, seu revisor atribuído e seu histórico independente de status.
- **Relatórios de processos contam processos distintos** (`COUNT(DISTINCT processes.id)`), jamais a soma dos cálculos vinculados.

---

## 2. Ciclo de Vida do Cálculo e Transições de Status

```mermaid
stateDiagram-v2
    [*] --> NAO_INICIADO
    NAO_INICIADO --> EM_ANDAMENTO : Calculista atribuído / Coord
    EM_ANDAMENTO --> EM_REVISAO : Calculista atribuído / Coord
    EM_ANDAMENTO --> NAO_INICIADO : Somente Coordenador / Admin
    EM_REVISAO --> CORRECAO : Revisor atribuído / Coord
    EM_REVISAO --> CONCLUIDO : Revisor atribuído / Coord (Gera Produção 1x)
    CORRECAO --> EM_REVISAO : Calculista atribuído / Coord
    CORRECAO --> CONCLUIDO : Revisor atribuído / Coord (Gera Produção 1x se inédito)
    CONCLUIDO --> ENTREGUE : Somente Coordenador / Admin
    CONCLUIDO --> EM_REVISAO : Reabertura (Somente Coord/Admin - Não duplica prod)
    CONCLUIDO --> CORRECAO : Reabertura (Somente Coord/Admin - Não duplica prod)
    ENTREGUE --> CORRECAO : Reabertura (Somente Coord/Admin - Não duplica prod)
```

### 2.1 Pré-condições de Transição
1. Para transitar de `NAO_INICIADO` para `EM_ANDAMENTO`, é **obrigatório que haja um Calculista atribuído**.
2. Para transitar para `EM_REVISAO`, é **obrigatório que haja um Revisor atribuído**.
3. Apenas **Coordenadores** e **Administradores** podem criar ou alterar prazos, prioridades, calculista e revisor.
4. Calculistas e revisores só podem alterar o status de cálculos que lhes forem designados e nas transições de seu papel.

---

## 3. Regra de Produção (Idempotente e Anti-duplicidade)

- **Fato Gerador:** A produção de um cálculo é computada para o Calculista no exato momento em que o cálculo atinge o status `CONCLUIDO` pela primeira vez.
- **Exemplo de Ciclo com Retorno:**
  `CONCLUIDO (computa produção 1) → EM_REVISAO → CORRECAO → CONCLUIDO (não computa novamente)`
- **Mecanismo de Proteção:**
  1. No banco de dados, `production_records` possui restrição `UNIQUE (calculation_id)`.
  2. A camada de serviço executa `SELECT ... FOR UPDATE` no registro do cálculo, garantindo serialização transacional contra requisições concorrentes.
  3. O campo `calculations.first_completed_at` é registrado na primeira conclusão e nunca mais apagado ou regravado.
  4. Retorno para correção ou reabertura **não apaga o registro de produção existente**.
  5. A produção é creditada ao calculista que estava atribuído no momento da primeira conclusão.

---

## 4. Classificação e Alertas de Prazos

Todas as datas são avaliadas com base no fuso horário oficial `America/Sao_Paulo`.
Seja $D$ a data do prazo avaliado e $H$ a data civil corrente (`hoje`):

| Categoria | Condição Matemática | Descrição | Cor / Destaque |
|---|---|---|---|
| **Vencido** | $D < H$ | Prazo expirado | Vermelho (Danger) |
| **Vence hoje** | $D == H$ | Expira na data corrente | Laranja (Warning) |
| **Vence amanhã** | $D == H + 1$ | Expira no dia seguinte | Âmbar / Amarelo |
| **Vence em até 3 dias** | $H + 2 \le D \le H + 3$ | Expira em 2 ou 3 dias | Azul (Info) |
| **Futuro** | $D > H + 3$ | Prazo confortável | Cinza (Secondary) |

- **Prazo Interno vs. Prazo Fatal:** A agenda e o detalhe do cálculo exibem ambos os prazos de forma distinguível.
- **Cálculos Finalizados:** Cálculos com status `CONCLUIDO` ou `ENTREGUE` são considerados finalizados e não geram alertas de pendência de prazo.

---

## 5. Matriz de Permissões (RBAC)

| Ação do Sistema | Administrador | Coordenador | Calculista | Revisor |
|---|:-:|:-:|:-:|:-:|
| Gerenciar Usuários e Papéis | ✅ | ❌ | ❌ | ❌ |
| Gerenciar Tipos de Cálculo | ✅ | ❌ | ❌ | ❌ |
| Definir Metas Mensais | ✅ | ✅ | ❌ | ❌ |
| Cadastrar / Editar Clientes e Processos | ✅ | ✅ | ❌ | ❌ |
| Consultar Clientes e Processos | ✅ (Todos) | ✅ (Todos) | 👁️ (Dos seus cálculos) | 👁️ (Dos seus cálculos) |
| Criar / Editar / Excluir Cálculos na Agenda | ✅ | ✅ | ❌ | ❌ |
| Visualizar Agenda | ✅ (Geral) | ✅ (Geral) | 👁️ (Próprios) | 👁️ (Próprios) |
| Iniciar Execução (`NAO_INICIADO -> EM_ANDAMENTO`) | ✅ | ✅ | ✅ (Se atribuído) | ❌ |
| Enviar para Revisão (`EM_ANDAMENTO / CORRECAO -> EM_REVISAO`) | ✅ | ✅ | ✅ (Se atribuído) | ❌ |
| Solicitar Correção (`EM_REVISAO -> CORRECAO`) | ✅ | ✅ | ❌ | ✅ (Se atribuído) |
| Concluir Cálculo (`EM_REVISAO / CORRECAO -> CONCLUIDO`) | ✅ | ✅ | ❌ | ✅ (Se atribuído) |
| Entregar ao Cliente (`CONCLUIDO -> ENTREGUE`) | ✅ | ✅ | ❌ | ❌ |
| Reabrir Cálculo Concluído/Entregue | ✅ | ✅ | ❌ | ❌ |
| Visualizar Histórico de Auditoria | ✅ (Todos) | ✅ (Todos) | 👁️ (Dos seus cálculos) | 👁️ (Dos seus cálculos) |
| Visualizar Relatórios Mensais e Exportar Excel | ✅ | ✅ | ❌ | ❌ |
