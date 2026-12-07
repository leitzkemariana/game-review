# Arquitetura do sistema — GameReview

Documento de especificação da arquitetura do sistema **GameReview**, descrevendo as diretrizes de desenvolvimento, a organização em camadas do backend, a estrutura do frontend, a persistência em PostgreSQL e o fluxo de autenticação e autorização por papéis.

## Visão geral da arquitetura

```mermaid
flowchart LR
    U["Navegador (Usuário / Crítica / Admin)"] --> F["Frontend (Next.js 16 + React 19 + Tailwind CSS)"]
    F -->|"HTTP / JSON + Bearer Token"| R["Backend: Rotas (api/src/rotas.py)"]
    R --> S["Backend: Serviços e RBAC (api/src/servicos.py)"]
    S --> M["Backend: Modelos ORM (api/src/modelos.py)"]
    M -->|"SQLAlchemy 2.x + psycopg"| DB[("Banco de Dados PostgreSQL")]
```

## Fluxo de autenticação e autorização

```mermaid
sequenceDiagram
    participant C as Cliente (Next.js)
    participant R as Rotas Flask (/auth, /jogos, /reviews)
    participant S as Serviços (auth + RBAC)
    participant DB as PostgreSQL

    C->>R: POST /auth/registro ou /auth/login
    R->>S: Valida campos e credenciais
    S->>DB: Consulta/persiste Usuario (senha_hash via Werkzeug)
    DB-->>S: Dados do Usuario (id, email, tipo)
    S-->>R: Token Bearer assinado (itsdangerous) + perfil
    R-->>C: 200/201 JSON { resultado: "ok", detalhes: { token, usuario } }

    C->>R: Requisição protegida (Authorization: Bearer <token>)
    R->>S: Valida assinatura, expiração e papel (admin / critica / usuario)
    S->>DB: Executa operação permitida
    DB-->>S: Resultado
    S-->>R: Dados serializados (sem senha_hash)
    R-->>C: Resposta JSON padronizada
```

## Diretrizes de código

1. **Legibilidade e clareza**
   - O código deve ser simples, legível e bem tipado (type hints em Python e TypeScript estrito no frontend), facilitando manutenção e compreensão.
   - Separação clara de responsabilidades por camadas e componentes reutilizáveis.
2. **Tecnologias consolidadas de mercado**
   - Uso de stacks amplamente adotadas na indústria: **React + Next.js + Tailwind CSS** no frontend e **Python + Flask + SQLAlchemy 2.x + PostgreSQL** no backend.
3. **Validação em dupla camada**
   - Regras de validação são aplicadas no frontend (feedback imediato na interface) e reforçadas no backend como fonte única de verdade antes da persistência no banco de dados.
4. **Segurança por padrão**
   - Senhas armazenadas exclusivamente como hash criptográfico (`werkzeug.security`), nunca retornadas pela API.
   - Controle de acesso baseado em papéis (**RBAC**: `admin`, `critica`, `usuario`) validado em todas as rotas protegidas no servidor.

## Frontend

- **Tecnologia**: **React 19** com **Next.js 16** (App Router), **TypeScript** e **Tailwind CSS 4**
  - Roteamento baseado em arquivos (`app/login`, `app/registro`, `app/dashboard`).
  - Hidratação rápida e navegação fluida no cliente entre telas e modais sem recarregamento completo de página.
  - Interface limpa e responsiva inspirada no padrão visual do Google (cards brancos com bordas sutis, barra de busca em pílula, tipografia geométrica `Inter` / `Plus Jakarta Sans` e paleta de alto contraste).
- **Organização interna (`front/`)**:
  - `app/`: páginas da aplicação (`/`, `/login`, `/registro`, `/dashboard`), layout raiz e estilos globais.
  - `components/`: componentes modulares reutilizáveis (`BrandLogo`, `FormField`, `JogoCard`, `JogoModal`, `JogoDetalhesModal`, `ReviewCard`, `NovaReviewModal`).
  - `lib/api.ts`: cliente HTTP centralizado com tipagem forte, gestão de sessão (`localStorage` / `sessionStorage`) e tratamento padronizado de erros por campo (`ApiError`).
  - `lib/validacoes.ts`: regras de validação de cadastro, login, força de senha, jogos e reviews espelhadas com o backend.

## Backend

- **Arquitetura em 3 camadas (`api/src/`)**:
  1. **Configurações (`configuracoes.py`)**: inicialização da aplicação Flask, CORS, leitura de variáveis de ambiente (`.env`), normalização da URL PostgreSQL (`postgres://` / `postgresql://` -> `postgresql+psycopg://`), configuração de pool (`pool_pre_ping`, `pool_recycle` em execução contínua e `NullPool` em ambiente serverless na Vercel) e ciclo de vida da sessão SQLAlchemy.
  2. **Modelos (`modelos.py`)**: **8 entidades persistentes** com **SQLAlchemy 2.x** (`DeclarativeBase`, `Mapped`, `mapped_column`, `relationship`) — `Usuario`, `Desenvolvedora`, `Genero`, `Plataforma`, `Jogo`, `Review`, `ComentarioReview` e `VotoReview` — mais 2 tabelas associativas `N:N` (`jogo_generos` e `jogo_plataformas`), totalizando 10 tabelas no PostgreSQL.
  3. **Serviços (`servicos.py`)**: regras de negócio, validações detalhadas com retorno estruturado por campo, geração/verificação de hash de senha (`werkzeug.security`), geração/validação de tokens assinados com expiração (`itsdangerous`), autorização por papel (`admin`, `critica`, `usuario`) e agregação de métricas do dashboard.
  4. **Rotas (`rotas.py`)**: endpoints REST em JSON padronizado (`{ "resultado": "ok" | "erro", "detalhes": ... }`), delegando toda lógica exclusivamente para a camada de serviços.
- **Tecnologias e ferramentas**:
  - **Python 3.11+** gerenciado com **uv** (`pyproject.toml` e `uv.lock`).
  - **Flask 3.1** + **flask-cors**.
  - **SQLAlchemy 2.x** + **psycopg v3** (`psycopg[binary]`).
  - **pytest** (`api/tests/test_api.py`) para testes automatizados de validações, permissões por papel, catálogo de jogos e reviews.
  - Ponto de entrada serverless em `api/index.py` e roteamento multi-service em `vercel.json` na raiz.

## Banco de dados

- **SGBD**: **PostgreSQL** (configurado via variável de ambiente `DATABASE_URL` ou `POSTGRES_URL`).
- **Integridade**:
  - Chaves únicas em `usuarios.email`, `usuarios.username`, `desenvolvedoras.nome`, `generos.nome`, `plataformas.nome` e `jogos.titulo`.
  - Chaves únicas compostas em `reviews(jogo_id, usuario_id)` (1 review por usuário por jogo) e `votos_review(review_id, usuario_id)` (1 voto útil por usuário por review).
  - Relacionamentos `N:N` via `jogo_generos` e `jogo_plataformas` com `ON DELETE CASCADE`.
  - `ON DELETE CASCADE` em `jogos` -> `reviews` -> `comentarios_review` / `votos_review`, `ON DELETE RESTRICT` em `desenvolvedoras` -> `jogos` e `ON DELETE SET NULL` em `usuarios` (`admin`) -> `jogos`.

## Estrutura do repositório

```text
game-review/
├── api/                     # Backend Flask + SQLAlchemy 2.x + MySQL
│   ├── src/
│   │   ├── configuracoes.py # App Flask, CORS, engine MySQL e sessão
│   │   ├── modelos.py       # ORM: Usuario, Jogo e Review
│   │   ├── servicos.py      # Regras de negócio, auth, RBAC e validações
│   │   └── rotas.py         # Endpoints REST
│   ├── tests/
│   │   └── test_api.py      # Testes automatizados (pytest)
│   ├── index.py             # Entrypoint serverless (Vercel)
│   └── pyproject.toml
├── front/                   # Frontend Next.js + React + Tailwind CSS
│   ├── app/                 # Rotas (/login, /registro, /dashboard)
│   ├── components/          # Cards, modais e formulários
│   └── lib/                 # Cliente da API e validadores
├── images/                  # Capturas de tela do sistema
├── architecture.md          # Este documento
├── entities.md              # Especificação das entidades
├── miniworld.md             # Minimundo e regras de negócio
└── README.md
```

## Observações e evoluções futuras

- Adotar migrações versionadas de banco de dados com **Alembic** para evolução controlada do esquema em produção.
- Adicionar autenticação social via **Login com Google (OAuth 2.0)** como complemento ao login por e-mail/usuário e senha.
- Permitir edição de reviews já publicadas pelo autor e exportação de relatórios/estatísticas do catálogo por período.
