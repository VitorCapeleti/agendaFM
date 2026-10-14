# Roteiro de Testes com Usuários — Agenda FM Cálculos

Este guia orienta a validação manual do sistema pelos coordenadores, administradores e calculistas da FM Cálculos.

---

## 1. Preparação do Ambiente

1. Certifique-se de que a aplicação está em execução:
   ```bash
   docker compose up -d
   ```
2. Caso ainda não tenha criado o usuário administrador:
   ```bash
   docker compose exec app python -m app.cli create-admin
   ```
3. Acesse o sistema pelo navegador: [http://localhost:8000](http://localhost:8000)

---

## 2. Cenários de Teste Manual

### Cenário 1: Cadastro Inicial e Configurações (Admin)
- Faça login com o usuário Administrador.
- Acesse o menu **Configurações > Tipos de Cálculo**. Verifique os tipos pré-cadastrados (ex: Sentença, Agravo, Atualização) e cadastre um novo tipo (ex: *Recálculo com Juros Selic*).
- Acesse o menu **Configurações > Usuários**. Cadastre um novo usuário com papel **Calculista** e outro com papel **Revisor**.

### Cenário 2: Cadastro de Cliente e Processo (Coordenador / Admin)
- Acesse o menu **Clientes**. Clique em **Novo Cliente** e cadastre o escritório contratante (ex: *Almeida & Associados Advogados*).
- Acesse o menu **Processos**. Clique em **Novo Processo**.
  - Selecione o cliente contratante cadastrado.
  - Informe o número CNJ (ex: `1000416-41.2025.5.02.0018`).
  - Preencha o Reclamante (ex: `Ana Paula Silva Mariano`) e a Reclamada (ex: `Centro de Serviços Ltda`).
  - Informe a data de entrada e a fase processual. Salve.
- Na listagem de processos, verifique o contador de dias desde a entrada e o status Ativo.

### Cenário 3: Distribuição de Cálculo e Prazos (Coordenador)
- Abra o detalhe do processo criado e clique em **Novo Cálculo**.
- Selecione o tipo de cálculo, prioridade Alta, atribua o Calculista e o Revisor criados.
- Defina o **Prazo Fatal** para daqui a 3 dias e o **Prazo Interno** para amanhã.
- Tente salvar com Prazo Interno posterior ao Prazo Fatal: o sistema deve acusar erro de validação. Corrija e salve.

### Cenário 4: Agenda e Alertas Operacionais
- Acesse o menu **Agenda**.
- Alterne entre as visões **Mês**, **Semana** e **Dia**. Observe os eventos exibidos com cores distinguíveis para Prazo Interno e Prazo Fatal.
- Acesse a aba **Lista de Prazos**. Filtre pelo calculista e verifique a classificação dos badges (*Vence amanhã*, *Vence em até 3 dias*).

### Cenário 5: Execução do Cálculo e Produção Única
- Faça logout e login com o usuário **Calculista**.
- Abra o cálculo atribuído a você na agenda ou na lista.
- Clique em **Iniciar Execução** (status muda para `Em andamento`).
- Após terminar, clique em **Enviar para Revisão** (status muda para `Em revisão`).
- Faça login com o usuário **Revisor**.
- Abra o cálculo e clique em **Solicitar Correção** (status muda para `Correção`).
- Como calculista, retorne para revisão; como revisor, clique em **Concluir Cálculo**.
- Verifique se o cálculo foi para `Concluído`.
- Acesse a aba **Histórico** e veja a trilha completa com cada usuário, data e status anterior/novo.

### Cenário 6: Dashboard e Produção Idempotente
- Faça login como **Coordenador/Admin**.
- Acesse o **Dashboard**.
- Verifique que o cálculo concluído contabilizou **1 produção** para o calculista.
- Acesse o cálculo e simule uma reabertura para revisão e nova conclusão: confira no Dashboard que a produção permanece contabilizada **exatamente 1 vez**.

### Cenário 7: Relatórios e Exportação Excel
- Acesse o menu **Relatórios**.
- Visualize os três relatórios:
  1. *Produção por Calculista*
  2. *Processos por Cliente*
  3. *Cálculos por Cliente no Mês*
- Clique no botão **Exportar Excel** em cada um dos relatórios e abra os arquivos `.xlsx` baixados para checar as colunas e formatações.
