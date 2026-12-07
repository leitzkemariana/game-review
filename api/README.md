# API GameReview (Flask + SQLAlchemy 2.x + PostgreSQL)

Backend REST em Python construído com **Flask**, **flask-cors**, **SQLAlchemy 2.x** e driver **psycopg (v3)** para PostgreSQL, gerenciado com **uv**.

## Perfis de usuário

- **`admin`**: cadastra, edita e exclui jogos no catálogo; pode moderar reviews.
- **`critica`** (Crítica Especializada): visualiza todos os jogos e médias; publica reviews com selo da crítica que compõem a **Nota da Crítica** e a **Nota Média Geral**.
- **`usuario`** (Usuário normal): visualiza todos os jogos e médias; publica reviews que compõem a **Nota dos Usuários** e a **Nota Média Geral**.

## Como executar localmente

```bash
cd api
uv sync
uv run flask --app index run --debug
```

## Endpoints principais

| Método   | Rota             | Permissão          | Descrição                                             |
| -------- | ---------------- | ------------------ | ----------------------------------------------------- |
| `GET`    | `/`              | Pública            | Status da API                                         |
| `POST`   | `/criar-tabelas` | Pública            | Cria/sincroniza tabelas `usuarios`, `jogos`, `reviews`|
| `POST`   | `/auth/registro` | Pública            | Cadastra usuário (`usuario`, `critica` ou `admin`)    |
| `POST`   | `/auth/login`    | Pública            | Autentica por e-mail ou `@username`                   |
| `GET`    | `/auth/me`       | Autenticado        | Retorna perfil do usuário autenticado                 |
| `GET`    | `/dashboard`     | Autenticado        | Catálogo de jogos, médias, métricas e reviews         |
| `GET`    | `/jogos`         | Autenticado        | Lista jogos publicados com notas médias               |
| `GET`    | `/jogos/<id>`    | Autenticado        | Detalhes de um jogo com todas as reviews              |
| `POST`   | `/jogos`         | Somente `admin`    | Cadastra novo jogo no catálogo                        |
| `PUT`    | `/jogos/<id>`    | Somente `admin`    | Atualiza um jogo                                      |
| `DELETE` | `/jogos/<id>`    | Somente `admin`    | Exclui um jogo e suas reviews                         |
| `GET`    | `/reviews`       | Autenticado        | Lista reviews (`?jogo_id=`, `?tipo_autor=`, `?q=`)    |
| `POST`   | `/reviews`       | `critica`/`usuario`| Publica review de um jogo (1 por usuário por jogo)    |
| `DELETE` | `/reviews/<id>`  | Autor ou `admin`   | Exclui uma review                                     |

## Testes

```bash
cd api
uv run pytest -v
```
