# Agenda FM Cálculos

Sistema web para gestão de processos jurídicos, cálculos trabalhistas, prazos internos/fatais, distribuição operacional para calculistas e revisores, registro confiável de produção e relatórios gerenciais com exportação para Excel.

---

## 🚀 Como Iniciar o Projeto

### Pré-requisitos
- **Docker** (versão 24+)
- **Docker Compose** (versão v2.20+)

### 1. Configurar variáveis de ambiente
Copie o arquivo de exemplo e configure sua chave secreta e senha de banco de dados:
```bash
cp .env.example .env
```
Edite o arquivo `.env` gerando uma chave segura:
```bash
python3 -c "import secrets; print(secrets.token_urlsafe(48))"
```

### 2. Construir e iniciar os containers
```bash
docker compose up --build -d
```
O container da aplicação aplicará automaticamente as migrações do banco de dados na inicialização (`alembic upgrade head`) e iniciará o servidor FastAPI.

Verifique os logs com:
```bash
docker compose logs -f app
```

O sistema estará disponível em: [http://localhost:8000](http://localhost:8000)

### 3. Criar o primeiro usuário Administrador
Execute o comando interativo dentro do container da aplicação:
```bash
docker compose exec app python -m app.cli create-admin
```
Siga as instruções no terminal para informar nome, e-mail e senha.

### 4. Popular dados de demonstração (Opcional - Desenvolvimento)
Para testar a agenda com dados fictícios de processos, cálculos e prazos:
```bash
docker compose exec app python -m app.cli seed-demo
```
*(Bloqueado em ambientes com `APP_ENV=production`)*

### 5. Rodar a bateria de testes automatizados
O projeto conta com um ambiente de testes isolado com PostgreSQL efêmero via Docker Compose:
```bash
docker compose --profile test run --rm tests
```

---

## 🏛️ Arquitetura e Tecnologias

- **Backend:** Python 3.12, FastAPI, SQLAlchemy 2.x, Alembic, Pydantic v2.
- **Banco de Dados:** PostgreSQL 16.
- **Frontend:** Server-side rendering com Jinja2, HTMX para reatividade, Bootstrap 5 customizado (sóbrio, profissional e responsivo), FullCalendar v6 (visões diária, semanal e mensal) e TomSelect.
- **Relatórios:** OpenPyXL para geração de planilhas `.xlsx` em conformidade com as regras de negócio.
- **Testes:** Pytest, HTTPX, cobertura com banco de dados real.

---

## 📚 Documentação Técnica

Consulte a pasta `docs/` para a especificação completa do sistema:
- [docs/REQUISITOS.md](docs/REQUISITOS.md): Requisitos funcionais e não-funcionais extraídos do documento oficial e alinhamentos.
- [docs/ARQUITETURA.md](docs/ARQUITETURA.md): Diagrama de componentes, estrutura de camadas e segurança.
- [docs/MODELO_DE_DADOS.md](docs/MODELO_DE_DADOS.md): Diagrama ER, tabelas, chaves e regras de integridade.
- [docs/REGRAS_DE_NEGOCIO.md](docs/REGRAS_DE_NEGOCIO.md): Ciclo de vida dos cálculos, regra de produção idempotente e categorias de prazo.
- [docs/DECISOES_TECNICAS.md](docs/DECISOES_TECNICAS.md): Registro das decisões técnicas e alinhamentos aprovados.
- [docs/PLANO_DE_TESTES.md](docs/PLANO_DE_TESTES.md): Estratégia de testes e cobertura dos 14 cenários obrigatórios.
- [docs/ROADMAP_MVP.md](docs/ROADMAP_MVP.md): Progresso das fases de entrega do MVP.
- [docs/ROTEIRO_TESTE_USUARIOS.md](docs/ROTEIRO_TESTE_USUARIOS.md): Guia passo a passo para validação manual pelos usuários da FM Cálculos.
