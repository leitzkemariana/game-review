# GameReview

Sistema full-stack de **review de jogos** com interface limpa inspirada no padrão visual do Google, desenvolvido com **Next.js (React + TypeScript + Tailwind CSS)** no frontend e **Python (Flask + SQLAlchemy 2.x + PostgreSQL)** no backend.

## Documentação do projeto

- [Minimundo e Regras de Negócio](./miniworld.md)
- [Arquitetura do Sistema](./architecture.md)
- [Entidades e Modelo de Dados](./entities.md)
- [Documentação técnica da API](./api/README.md)

## Perfis de usuário e permissões

O sistema possui controle de acesso baseado em papéis (**RBAC**) com três tipos de conta:

| Perfil                                | Descrição e permissões                                                                                                                                                    |
| ------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Administrador (`admin`)**           | Cadastra, edita e exclui jogos no catálogo oficial; acompanha notas médias e pode moderar/excluir reviews. Não publica reviews.                                           |
| **Crítica Especializada (`critica`)** | Visualiza todos os jogos publicados e suas médias; publica 1 review por jogo com selo **Crítica Especializada**, compondo a **Nota da Crítica** e a **Nota Média Geral**. |
| **Usuário normal (`usuario`)**        | Visualiza todos os jogos publicados e suas médias; publica 1 review por jogo, compondo a **Nota dos Usuários** e a **Nota Média Geral**.                                  |

## Stack tecnológica

- **Frontend (`front/`)**: Next.js 16, React 19, TypeScript, Tailwind CSS 4.
- **Backend (`api/`)**: Python 3.11+, Flask 3.1, flask-cors, SQLAlchemy 2.x, psycopg v3 (`psycopg[binary]`), Werkzeug, itsdangerous, gerenciado com `uv`.
- **Banco de Dados**: PostgreSQL 15+ (local ou gerenciado na nuvem via Vercel Storage / Neon).
- **Testes**: `pytest` (backend), `ESLint` e `tsc` (frontend).

## Como executar localmente

### Pré-requisitos

- [PostgreSQL](https://www.postgresql.org/) em execução localmente (ou banco na nuvem, como Neon via Vercel Storage)
- [uv](https://docs.astral.sh/uv/) instalado
- [Node.js](https://nodejs.org/) 20+ e `npm`

### 1. Criar o banco de dados no PostgreSQL

```sql
CREATE DATABASE game_review;
```

### 2. Configurar e iniciar o Backend (`api/`)

Copie o arquivo de exemplo e configure a URL do PostgreSQL:

```bash
cd api
cp .env.example .env
```

Exemplo de `api/.env`:

```env
DATABASE_URL="postgresql://usuario:senha@localhost:5432/game_review"
SECRET_KEY="sua-chave-secreta"
```

Instale as dependências e inicie o servidor Flask:

```bash
uv sync
uv run flask --app index run --debug
```

A API ficará disponível em `http://127.0.0.1:5000` (as tabelas `usuarios`, `jogos` e `reviews` são criadas automaticamente na primeira requisição ou via `POST /criar-tabelas`).

### 3. Iniciar o Frontend (`front/`)

Em outro terminal:

```bash
cd front
npm install
npm run dev
```

Acesse `http://localhost:3000` no navegador.

> **Dica:** Para testar todo o fluxo, crie primeiro uma conta **Admin** em `/registro` para cadastrar jogos, depois saia da conta e crie perfis de **Crítica** e **Usuário** para publicar reviews e ver as médias sendo calculadas em tempo real.

## Testes e verificação

```bash
# Testes automatizados do backend
cd api
uv run pytest -v

# Lint e checagem de tipos do frontend
cd ../front
npm run lint
npx tsc --noEmit
```

## Principais endpoints da API

| Método   | Rota             | Permissão           | Descrição                                          |
| -------- | ---------------- | ------------------- | -------------------------------------------------- |
| `GET`    | `/`              | Pública             | Status da API                                      |
| `POST`   | `/criar-tabelas` | Pública             | Cria/sincroniza tabelas no PostgreSQL              |
| `POST`   | `/auth/registro` | Pública             | Cadastra usuário (`usuario`, `critica` ou `admin`) |
| `POST`   | `/auth/login`    | Pública             | Login por e-mail ou `@username`                    |
| `GET`    | `/auth/me`       | Autenticado         | Perfil do usuário logado                           |
| `GET`    | `/dashboard`     | Autenticado         | Catálogo, métricas consolidadas e reviews          |
| `GET`    | `/jogos`         | Autenticado         | Lista jogos publicados com notas médias            |
| `GET`    | `/jogos/<id>`    | Autenticado         | Detalhes de um jogo e todas as suas reviews        |
| `POST`   | `/jogos`         | Somente `admin`     | Cadastra novo jogo                                 |
| `PUT`    | `/jogos/<id>`    | Somente `admin`     | Edita dados de um jogo                             |
| `DELETE` | `/jogos/<id>`    | Somente `admin`     | Remove um jogo e suas reviews                      |
| `GET`    | `/reviews`       | Autenticado         | Lista reviews com filtros                          |
| `POST`   | `/reviews`       | `critica`/`usuario` | Publica review de um jogo (1 por usuário por jogo) |
| `DELETE` | `/reviews/<id>`  | Autor ou `admin`    | Exclui uma review                                  |

## Telas do sistema

### Cadastro com seleção de perfil e validações de senha

![Criação de conta Admin](./images/criar-conta-admin.png)

### Painel do Administrador e cadastro de jogos

![Dashboard Admin](./images/dashboard-admin.png)
![Modal de cadastro de jogo](./images/cadastrar-jogo-admin.png)
![Jogo cadastrado no catálogo](./images/jogo-cadastrado-admin.png)

### Visão da Crítica Especializada e publicação de review

![Dashboard Crítica Especializada](./images/dashboard-critica-especializada.png)
![Publicação de avaliação da Crítica](./images/avaliacao-critica-especializada.png)

### Detalhes do jogo e consolidação de médias

![Avaliações e médias do jogo](./images/avaliacoes-jogo.png)
