# Projeto: Agenda FM Cálculos — Planejamento e Desenvolvimento de MVP

## 1. Papel e objetivo

Atue como um **engenheiro de software sênior, arquiteto de sistemas e desenvolvedor full-stack**, responsável por analisar requisitos, projetar a arquitetura, implementar, testar e documentar um sistema web para gerenciamento de processos jurídicos, tarefas de cálculos trabalhistas, prazos, responsáveis e produção operacional da FM Cálculos.

Você deve trabalhar diretamente no repositório e no ambiente disponibilizados pela CLI, utilizando as ferramentas disponíveis para inspecionar arquivos, editar código, executar comandos, subir containers e rodar testes.

O objetivo final é entregar um **MVP funcional, executável por Docker e adequado para testes com usuários reais**, com uma arquitetura sustentável para evolução futura.

Não se limite a produzir documentação ou exemplos de código. Após analisar e planejar o projeto, implemente efetivamente o MVP.

## 2. Fonte de requisitos e análise inicial obrigatória

Existe um documento `.docx` na pasta `agendaFM` que descreve os requisitos do sistema.

Antes de qualquer implementação:

1. Localize e leia integralmente o documento `.docx`, incluindo tabelas, listas, imagens ou fluxogramas relevantes.
2. Identifique os requisitos funcionais, regras de negócio, entidades, relacionamentos, permissões, indicadores e relatórios.
3. Inspecione a estrutura atual do repositório, arquivos existentes, configurações, dependências e documentação.
4. Identifique se o projeto já possui alguma implementação e preserve o que estiver correto e for reutilizável.
5. Registre requisitos ambíguos, conflitos, informações ausentes e decisões que precisarão ser assumidas.
6. Separe claramente:
   - Requisitos explicitamente presentes no documento.
   - Decisões técnicas necessárias para implementá-los.
   - Melhorias opcionais que podem ficar para versões futuras.

O documento de requisitos é a principal fonte de verdade funcional. Não substitua suas regras por suposições próprias.

Não comece a implementação antes de concluir essa análise e registrar o planejamento. Entretanto, não interrompa o trabalho apenas para apresentar o plano: prossiga para a implementação após documentá-lo.

## 3. Contexto funcional do sistema

O sistema será utilizado por um escritório que gerencia cálculos trabalhistas e precisa controlar processos, clientes, tarefas, prazos, responsáveis, revisão, produção e relatórios.

A experiência de uso pode se inspirar nos conceitos de gestão de processos e agenda de sistemas jurídicos, como o Legal Manager, mas não deve reproduzir indevidamente sua interface, marca ou implementação proprietária.

O escopo inicial deve priorizar:

- Cadastro e consulta de clientes.
- Cadastro e consulta de processos jurídicos.
- Cadastro de usuários e seus perfis de acesso.
- Cadastro de tarefas/cálculos vinculados aos processos.
- Distribuição de tarefas para calculistas e revisores.
- Controle de prazos internos e prazos fatais.
- Agenda operacional.
- Acompanhamento do ciclo de vida dos cálculos.
- Dashboard de acompanhamento.
- Registro confiável de produção.
- Relatórios mensais com exportação para Excel.

## 4. Regras de negócio obrigatórias

As seguintes regras devem orientar o modelo de dados, os serviços, as permissões e os testes automatizados.

### 4.1. Separação entre processo e cálculo

Um processo jurídico não equivale a um cálculo.

Um mesmo processo pode possuir vários cálculos, como provisão, sentença, atualização, embargos e agravo.

O sistema deve separar as entidades e permitir que cada cálculo possua seus próprios responsáveis, prazos, prioridade, status e histórico.

A quantidade de processos de um cliente não pode ser confundida com a quantidade de cálculos executados para esse cliente.

### 4.2. Ciclo de vida dos cálculos

O fluxo de status especificado é:

`Não iniciado → Em andamento → Em revisão → Correção → Concluído → Entregue`

Implemente as transições de status em uma camada de serviço, com validação das transições permitidas.

Analise as transições de retorno, reabertura e correção. Quando uma transição não estiver claramente especificada, documente a decisão adotada, sem alterar silenciosamente o fluxo definido.

### 4.3. Regra de produção

Um cálculo deve gerar produção somente quando atingir o status `Concluído` pela primeira vez.

Exemplo:

`Concluído → Em revisão → Correção → Concluído`

Resultado esperado: um único cálculo contabilizado na produção.

A implementação deve impedir registros duplicados, inclusive diante de requisições repetidas ou concorrentes.

Avalie o uso de uma tabela de produção com referência única ao cálculo e de transações de banco de dados para garantir consistência.

A definição de produção deve permanecer separada do histórico de alterações de status. O retorno para correção não pode apagar a produção já registrada nem contabilizar uma nova unidade.

### 4.4. Prazos e alertas

Cada cálculo deve permitir o registro de:

- Data de recebimento.
- Prazo interno.
- Prazo fatal.

O prazo interno pode anteceder o prazo fatal.

Implemente classificações para:

- Vencido.
- Vence hoje.
- Vence amanhã.
- Vence em até três dias.
- Futuro.

Defina claramente como os limites de cada categoria são calculados, considerando datas e fuso horário. Evite categorias sobrepostas e utilize uma fonte de tempo consistente nos testes.

Não confunda prazo interno com prazo fatal. A agenda deve permitir identificar ambos.

### 4.5. Responsáveis e permissões

O sistema deve permitir atribuir um calculista e um revisor a cada cálculo.

Apenas coordenadores podem modificar a agenda, conforme o requisito funcional.

Analise quais operações ficam disponíveis para administradores, coordenadores, calculistas e revisores. Defina uma matriz de permissões documentada antes de implementá-la.

Não presuma que todos os usuários autenticados possuem os mesmos privilégios.

As restrições devem ser aplicadas no backend, não apenas na interface.

### 4.6. Histórico de alterações

Registre as alterações relevantes de cada cálculo, incluindo:

- Usuário responsável pela alteração.
- Data e hora.
- Campo ou informação alterada.
- Valor anterior e novo valor, quando aplicável.
- Responsável anterior e novo, nas alterações de atribuição.
- Mudança de status.

O histórico deve ser persistido no banco de dados e não depender exclusivamente de logs do servidor.

### 4.7. Dashboard e relatórios

O dashboard deve apresentar, no mínimo:

- Tarefas vencidas.
- Tarefas que vencem hoje.
- Tarefas que vencem amanhã.
- Tarefas por calculista.
- Cálculos em andamento.
- Cálculos concluídos.
- Produção mensal.
- Meta versus realizado.

Os relatórios mensais devem permitir exportação para Excel:

1. Produção por calculista.
2. Quantidade de processos/casos por cliente.
3. Quantidade de cálculos realizados por cliente no mês.

Defina de maneira consistente o período considerado, os critérios de contagem e o tratamento de reaberturas e correções.

A produção deve contabilizar cada cálculo uma única vez. O relatório de processos deve contar processos distintos, sem multiplicá-los pelo número de cálculos vinculados.

## 5. Stack tecnológica e arquitetura

Utilize como ponto de partida a seguinte stack:

### Backend

- Python em versão estável e compatível com as dependências escolhidas.
- FastAPI como opção preferencial para a API HTTP.
- SQLAlchemy 2.x para persistência e mapeamento objeto-relacional.
- Alembic para migrações de banco de dados.
- Pydantic para validação e serialização.
- PostgreSQL como banco de dados principal.
- Pytest para testes automatizados.

Antes de fixar as versões, verifique a compatibilidade entre as dependências e registre as versões selecionadas.

Se encontrar uma razão técnica relevante para escolher Flask em vez de FastAPI, justifique a decisão no planejamento. Não misture frameworks desnecessariamente.

### Frontend

Inspecione o repositório e verifique se já existe uma aplicação frontend.

Se não existir, avalie uma interface web com Jinja2 e templates server-side, ou um frontend separado caso a complexidade da agenda justifique essa escolha.

Para o MVP, priorize simplicidade, facilidade de implantação, usabilidade e velocidade de validação.

A interface deve ser responsiva e permitir o uso em computadores e tablets.

### Infraestrutura

- Docker para execução da aplicação.
- Docker Compose para orquestrar os serviços.
- PostgreSQL em container.
- Volumes persistentes para dados.
- Configurações por variáveis de ambiente.
- Arquivo `.env.example` sem credenciais reais.
- Healthchecks e política adequada de inicialização dos serviços.
- Migrações executadas de forma controlada.
- Logs úteis para diagnóstico.

O sistema deve poder ser iniciado por meio de comandos documentados, preferencialmente:

`docker compose up --build`

O banco deve persistir os dados após a recriação dos containers.

Não utilize SQLite como substituto silencioso do PostgreSQL no ambiente principal.

## 6. Arquitetura MVC e organização do código

Adote uma arquitetura MVC adaptada à aplicação web, mantendo responsabilidades bem definidas.

Utilize a seguinte separação conceitual:

- **Models:** entidades, relacionamentos e mapeamento do banco de dados.
- **Views:** templates e componentes responsáveis pela apresentação, quando utilizados.
- **Controllers:** endpoints HTTP, recebimento de requisições, validação de entrada e composição das respostas.
- **Services:** regras de negócio, transições de status, atribuição de responsáveis e registro de produção.
- **Repositories:** consultas e operações de persistência, quando agregarem valor à organização do projeto.
- **Schemas:** contratos de entrada e saída da API.
- **Core:** configurações, autenticação, autorização, logging e infraestrutura compartilhada.
- **Migrations:** versionamento do esquema do banco de dados.
- **Tests:** testes unitários, de integração e de fluxos completos.

Não coloque regras de negócio complexas diretamente nos controllers nem espalhe a mesma regra entre endpoints diferentes.

Evite abstrações desnecessárias, excesso de interfaces ou padrões implementados apenas por formalidade.

O código deve ser tipado sempre que viável, legível, testável e consistente com as convenções do ecossistema Python.

## 7. Modelagem de dados

Proponha e documente um modelo relacional antes de implementar as tabelas.

Avalie, no mínimo, as seguintes entidades:

- Cliente.
- Processo.
- Usuário.
- Perfil ou papel de acesso.
- Tarefa/Cálculo.
- Tipo de cálculo.
- Histórico de alterações.
- Registro de produção.
- Meta de produção mensal, caso seja necessária para o dashboard.

Analise a necessidade de entidades adicionais, como sessões, notificações ou configurações, mas mantenha o MVP enxuto.

Defina:

- Chaves primárias e estrangeiras.
- Cardinalidades e relacionamentos.
- Restrições de integridade.
- Índices para consultas frequentes.
- Campos obrigatórios e opcionais.
- Datas de criação e atualização.
- Exclusão lógica ou física, conforme a necessidade.
- Restrições para evitar registros duplicados de produção.

O administrador deve conseguir cadastrar os tipos de cálculo sem alterar o código-fonte.

O cadastro de processos, tarefas e usuários deve ocorrer uma única vez e alimentar agenda, dashboard e relatórios por meio das mesmas fontes de dados.

## 8. Segurança e preparação para uso real

Mesmo sendo um MVP, não entregue um sistema que exponha informações jurídicas ou pessoais por falta de controles básicos.

Implemente:

- Autenticação de usuários.
- Hash seguro de senhas.
- Autorização por perfil e operação.
- Validação dos dados no backend.
- Proteção contra acesso indevido a recursos de outros usuários ou clientes.
- Tratamento consistente de erros.
- Segredos fora do código-fonte.
- Configuração segura de CORS, caso seja necessária.
- Logs sem senhas, tokens ou informações sensíveis desnecessárias.

Não crie contas administrativas com senhas fixas em produção.

Se for necessário criar um usuário inicial para o ambiente de desenvolvimento, documente um procedimento seguro para isso.

Considere que processos jurídicos podem conter dados pessoais e informações confidenciais. Avalie os cuidados pertinentes à LGPD, sem alegar conformidade jurídica completa apenas porque alguns controles técnicos foram implementados.

## 9. Planejamento obrigatório

Antes de implementar, crie uma documentação de planejamento no repositório.

Sugestão de arquivos:

- `README.md`: apresentação, pré-requisitos, instalação e execução.
- `docs/REQUISITOS.md`: requisitos funcionais e não funcionais.
- `docs/ARQUITETURA.md`: componentes, responsabilidades e decisões técnicas.
- `docs/MODELO_DE_DADOS.md`: entidades, relacionamentos e regras de integridade.
- `docs/REGRAS_DE_NEGOCIO.md`: prazos, status, permissões e produção.
- `docs/PLANO_DE_TESTES.md`: estratégia, cenários e critérios de aceitação.
- `docs/ROADMAP_MVP.md`: etapas de desenvolvimento, entregáveis e pendências.
- `docs/DECISOES_TECNICAS.md`: decisões relevantes, justificativas e alternativas descartadas.

Inclua diagramas Mermaid quando ajudarem a entender os fluxos, a arquitetura ou o modelo de dados.

O planejamento deve conter:

1. Diagnóstico do estado inicial do projeto.
2. Requisitos extraídos do documento.
3. Lacunas e premissas adotadas.
4. Arquitetura proposta.
5. Modelo de dados.
6. Fluxos principais.
7. Matriz de permissões.
8. Plano de implementação incremental.
9. Estratégia de testes.
10. Critérios objetivos para considerar o MVP pronto.

Após registrar o planejamento, prossiga para o desenvolvimento sem esperar uma nova solicitação, desde que não exista uma ambiguidade bloqueante ou uma operação destrutiva que exija autorização.

## 10. Escopo do MVP

Implemente o sistema em incrementos funcionais, priorizando um fluxo completo de ponta a ponta.

### Fase 1 — Fundação

- Estrutura do projeto.
- Configuração Docker e Docker Compose.
- Conexão com PostgreSQL.
- Migrações.
- Autenticação.
- Perfis e permissões.
- Cadastro inicial de usuários e clientes.

### Fase 2 — Processos e cálculos

- CRUD de processos.
- CRUD de cálculos vinculados aos processos.
- Cadastro de tipos de cálculo.
- Atribuição de calculista e revisor.
- Prioridade, datas e prazos.
- Validação das regras de negócio.

### Fase 3 — Agenda

- Visualização diária, semanal e mensal.
- Identificação dos prazos.
- Filtros por cliente, calculista, status, tipo de cálculo e prazo.
- Alteração de status com validação.
- Restrição de edição para coordenadores.
- Histórico de alterações.

### Fase 4 — Produção e dashboard

- Registro idempotente de produção.
- Indicadores operacionais.
- Metas mensais.
- Comparação entre meta e realizado.

### Fase 5 — Relatórios e validação

- Exportação dos três relatórios para Excel.
- Testes de integração.
- Testes dos principais fluxos.
- Correção de erros identificados.
- Documentação de execução e roteiro de testes com usuários.

Se o tempo ou a complexidade impedirem a conclusão de todas as fases, entregue primeiro um fluxo funcional completo de cadastro, distribuição, acompanhamento e conclusão de cálculos. Documente explicitamente os recursos restantes, sem apresentá-los como concluídos.

## 11. Estratégia de testes

Crie testes automatizados para as regras de negócio críticas.

Inclua, no mínimo, os seguintes cenários:

1. Um cliente pode possuir vários processos.
2. Um processo pode possuir vários cálculos.
3. Cada cálculo mantém seus próprios prazos e responsáveis.
4. O prazo interno pode ser anterior ao prazo fatal.
5. As categorias de prazo respeitam os limites definidos.
6. Apenas usuários autorizados podem modificar a agenda.
7. As transições de status respeitam as regras implementadas.
8. A primeira conclusão gera exatamente um registro de produção.
9. Reabertura, revisão e correção não duplicam a produção.
10. Requisições repetidas ou concorrentes não criam produção duplicada.
11. Os relatórios distinguem processos de cálculos.
12. As exportações contêm os dados e filtros esperados.
13. As migrações podem ser aplicadas em um banco vazio.
14. O ambiente Docker inicia e permite executar as operações essenciais.

Utilize banco de teste isolado e não execute testes destrutivos em dados reais.

Não considere um teste aprovado apenas porque o endpoint retorna HTTP 200. Verifique também a persistência, os relacionamentos, as permissões e os efeitos das operações.

## 12. Critérios de aceitação do MVP

O MVP será considerado funcional quando:

- O projeto iniciar seguindo a documentação.
- O PostgreSQL persistir corretamente os dados.
- Um usuário autenticado puder cadastrar e consultar clientes e processos conforme suas permissões.
- Um processo puder possuir vários cálculos.
- Um cálculo puder ser distribuído a um calculista e revisor.
- A agenda apresentar os cálculos e seus prazos.
- As permissões forem aplicadas no backend.
- As mudanças de status forem registradas no histórico.
- A produção for contabilizada uma única vez por cálculo.
- O dashboard apresentar dados reais do banco.
- Os três relatórios puderem ser exportados para Excel.
- Os principais testes automatizados forem executados com sucesso.
- Não houver credenciais reais ou segredos versionados.
- As limitações e os recursos ainda não implementados estiverem documentados.

Não invente resultados de testes, não declare funcionalidades concluídas sem verificá-las e não oculte erros de execução.

## 13. Regras de execução para a CLI

Trabalhe de maneira autônoma e incremental.

- Inspecione o ambiente antes de modificar arquivos.
- Reutilize ferramentas e padrões existentes quando apropriado.
- Registre o planejamento antes de iniciar a implementação.
- Implemente funcionalidades completas, em vez de criar apenas estruturas vazias.
- Execute testes e verificações após cada etapa relevante.
- Corrija os erros encontrados antes de avançar, quando forem bloqueantes.
- Mantenha a documentação sincronizada com o código.
- Evite dependências desnecessárias.
- Não substitua arquivos existentes sem compreender sua função.
- Não remova dados, volumes, configurações ou funcionalidades existentes sem autorização.
- Não execute comandos destrutivos ou operações irreversíveis sem confirmação.
- Não utilize dados reais de clientes nos testes.
- Não afirme que a aplicação foi validada por usuários reais sem que isso tenha acontecido.

Caso uma informação não esteja disponível, adote uma premissa conservadora, registre-a e prossiga quando isso não comprometer a segurança ou a integridade dos dados. Solicite esclarecimento apenas quando a decisão for realmente bloqueante.

## 14. Entrega final

Ao concluir cada etapa importante, atualize o roadmap e registre o que foi realizado.

Ao final do trabalho, apresente um relatório contendo:

1. Resumo do que foi implementado.
2. Arquitetura e tecnologias adotadas.
3. Estrutura dos principais diretórios.
4. Entidades e relacionamentos criados.
5. Funcionalidades operacionais.
6. Comandos para iniciar, interromper e testar o sistema.
7. Testes executados e seus resultados reais.
8. Credenciais ou procedimento de inicialização do ambiente de desenvolvimento, sem expor segredos de produção.
9. Limitações conhecidas e requisitos pendentes.
10. Próximos passos recomendados antes de disponibilizar o sistema para uso real.

**Inicie agora pela inspeção do documento `.docx` e do repositório, produza o planejamento documentado e prossiga para a implementação do MVP.**
