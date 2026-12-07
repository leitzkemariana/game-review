# API de Pessoas e Celulares (Flask + SQLAlchemy 2.x + MySQL)

Backend REST em Python construído com **Flask**, **flask-cors**, **SQLAlchemy 2.x** (sintaxe moderna com `DeclarativeBase`, `Mapped`, `mapped_column` e `select()`) e driver **PyMySQL** para MySQL, gerenciado com **uv** e pronto para deploy serverless na **Vercel**.

## Estrutura do Repositório

O projeto está organizado em duas pastas principais, sem arquivos soltos na raiz:

```text
.
├── api/                        # Backend Flask (esta pasta)
│   ├── src/
│   │   ├── __init__.py
│   │   ├── configuracoes.py    # App Flask, CORS, engine, sessão, Base e configurações
│   │   ├── modelos.py          # Modelos persistentes: Pessoa e Celular
│   │   ├── servicos.py         # Lógica de negócio (usa apenas os modelos)
│   │   └── rotas.py            # Rotas Flask (usa apenas os serviços)
│   ├── tests/
│   │   └── test_api.py         # Testes automatizados da API
│   ├── .env.example            # Exemplo de configuração das variáveis de ambiente
│   ├── .gitignore
│   ├── index.py                # Ponto de entrada serverless da Vercel (expõe `app`)
│   ├── pyproject.toml          # Dependências e configuração do uv
│   ├── uv.lock                 # Lockfile gerado pelo uv
│   ├── vercel.json             # Roteamento serverless da Vercel
│   └── README.md
└── front/                      # Frontend Next.js
```

## Pré-requisitos

- [uv](https://docs.astral.sh/uv/) instalado
- Python 3.11+ (gerenciado automaticamente pelo `uv` se necessário)
- Banco de dados **MySQL** acessível (local ou na nuvem, como PlanetScale / Railway / Aiven / TiDB Cloud)

## Como executar localmente

Entre na pasta `api`:

```bash
cd api
```

### 1. Instalar as dependências com `uv`

```bash
uv sync
```

### 2. Configurar a variável de ambiente no arquivo `.env`

Copie o arquivo `.env.example` para `.env` dentro de `api/`:

```bash
# Linux / macOS
cp .env.example .env

# Windows (PowerShell)
Copy-Item .env.example .env
```

Edite `api/.env` e informe a URL do seu banco MySQL na variável `DATABASE_URL`:

```env
DATABASE_URL="mysql://usuario:senha@localhost:3306/nome_do_banco"
```

> **Observação:** Caso a URL comece com `mysql://`, ela será convertida automaticamente para `mysql+pymysql://` em `src/configuracoes.py`. A variável `MYSQL_URL` também é aceita como alternativa.

### 3. Iniciar o servidor local

Dentro da pasta `api/`:

```bash
uv run flask --app index run --debug
```

Ou executando diretamente o módulo de rotas:

```bash
uv run python -m src.rotas
```

A API ficará disponível em `http://127.0.0.1:5000`.

### 4. Criar as tabelas no banco

Com o servidor rodando, execute uma requisição `POST` para `/criar-tabelas`:

```bash
curl -X POST http://127.0.0.1:5000/criar-tabelas
```

## Endpoints da API

Todas as respostas seguem o formato JSON padronizado:

```json
{
  "resultado": "ok",
  "detalhes": {}
}
```

Em caso de erro:

```json
{
  "resultado": "erro",
  "detalhes": "Mensagem descritiva do erro."
}
```

### Banco de dados

| Método | Rota             | Descrição                               |
| ------ | ---------------- | --------------------------------------- |
| `GET`  | `/`              | Verifica se a API está em execução      |
| `POST` | `/criar-tabelas` | Cria as tabelas `pessoas` e `celulares` |

### Pessoas

| Método   | Rota             | Descrição                                             |
| -------- | ---------------- | ----------------------------------------------------- |
| `GET`    | `/pessoas`       | Lista todas as pessoas (com seus celulares)           |
| `GET`    | `/pessoas/<id>`  | Busca uma pessoa pelo ID                              |
| `POST`   | `/pessoas`       | Cadastra uma nova pessoa (`nome`, `email`, `telefone`) |
| `PUT`    | `/pessoas/<id>`  | Atualiza dados de uma pessoa existente                |
| `DELETE` | `/pessoas/<id>`  | Exclui uma pessoa e todos os seus celulares (cascade) |

Exemplo de criação (`POST /pessoas`):

```json
{
  "nome": "Ana Silva",
  "email": "ana@example.com",
  "telefone": "(47) 99999-1111"
}
```

### Celulares

| Método   | Rota               | Descrição                                                          |
| -------- | ------------------ | ------------------------------------------------------------------ |
| `GET`    | `/celulares`       | Lista todos os celulares (aceita filtro opcional `?pessoa_id=<id>`) |
| `GET`    | `/celulares/<id>`  | Busca um celular pelo ID                                           |
| `POST`   | `/celulares`       | Cadastra um celular (`numero`, `modelo`, `marca`, `pessoa_id`)     |
| `PUT`    | `/celulares/<id>`  | Atualiza dados de um celular existente                             |
| `DELETE` | `/celulares/<id>`  | Exclui um celular pelo ID                                          |

Exemplo de criação (`POST /celulares`):

```json
{
  "numero": "47988887777",
  "modelo": "Galaxy S24",
  "marca": "Samsung",
  "pessoa_id": 1
}
```

## Executando os testes

Dentro da pasta `api/`:

```bash
uv run pytest -v
```

## Deploy na Vercel

Como o repositório possui `api/` e `front/`, faça o deploy de cada pasta como um projeto na Vercel definindo o **Root Directory**:

1. Faça push do repositório para o GitHub, GitLab ou Bitbucket.
2. No painel da Vercel, importe o repositório e defina **Root Directory** como `api`.
3. Configure a variável de ambiente `DATABASE_URL` em **Settings → Environment Variables**.
4. A Vercel detectará automaticamente `pyproject.toml`, `uv.lock`, `index.py` (com `app`) e `vercel.json`.
5. Após o deploy, chame `POST https://<sua-api>.vercel.app/criar-tabelas` para criar as tabelas no banco de produção.
