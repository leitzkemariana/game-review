"""Configurações centrais da aplicação Flask e do SQLAlchemy 2.x."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from flask import Flask, jsonify, request
from flask_cors import CORS
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Table,
    Text,
    UniqueConstraint,
    create_engine,
    func,
    inspect,
    select,
    text,
)
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    joinedload,
    mapped_column,
    relationship,
    scoped_session,
    selectinload,
    sessionmaker,
)
from sqlalchemy.pool import NullPool

# Carrega variáveis de ambiente do arquivo .env localizado na raiz da pasta api/
_ENV_PATH = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(dotenv_path=_ENV_PATH)
load_dotenv()


def normalizar_url_postgres(url: str) -> str:
    """Converte prefixos postgres:// e postgresql:// para o driver psycopg v3 (postgresql+psycopg://)."""
    url_limpa = url.strip()
    if url_limpa.startswith("postgres://"):
        return "postgresql+psycopg://" + url_limpa[len("postgres://") :]
    if url_limpa.startswith("postgresql://"):
        return "postgresql+psycopg://" + url_limpa[len("postgresql://") :]
    if url_limpa.startswith("postgresql+psycopg2://"):
        return "postgresql+psycopg://" + url_limpa[len("postgresql+psycopg2://") :]
    return url_limpa


def obter_url_banco() -> str:
    """Obtém e normaliza a URL de conexão PostgreSQL a partir das variáveis de ambiente."""
    url_bruta = (
        os.getenv("DATABASE_URL")
        or os.getenv("POSTGRES_URL")
        or os.getenv("STORAGE_DATABASE_URL")
        or os.getenv("STORAGE_POSTGRES_URL")
    )
    if not url_bruta or not url_bruta.strip():
        raise RuntimeError(
            "Nenhuma URL de banco PostgreSQL foi encontrada "
            "(DATABASE_URL, POSTGRES_URL, STORAGE_DATABASE_URL ou STORAGE_POSTGRES_URL). "
            "Configure-a no arquivo .env ou conecte o banco Neon na aba Storage da Vercel."
        )
    return normalizar_url_postgres(url_bruta)


DATABASE_URL = obter_url_banco()
SECRET_KEY = os.getenv("SECRET_KEY", "gamereview-dev-secret-key-altere-em-producao")
TOKEN_EXPIRACAO_SEGUNDOS = int(os.getenv("TOKEN_EXPIRACAO_SEGUNDOS", str(7 * 24 * 3600)))

# Em ambiente serverless (Vercel), NullPool evita conexões ociosas abertas e
# prepare_threshold=None garante compatibilidade total com poolers (Neon/PgBouncer);
# em execução contínua com PostgreSQL, pool_pre_ping e pool_recycle evitam conexões expiradas.
_engine_kwargs: dict[str, Any] = {"pool_pre_ping": True}
if DATABASE_URL.startswith("postgresql+psycopg://"):
    if os.getenv("VERCEL"):
        _engine_kwargs = {
            "poolclass": NullPool,
            "connect_args": {"prepare_threshold": None},
        }
    else:
        _engine_kwargs["pool_recycle"] = 280

engine = create_engine(DATABASE_URL, **_engine_kwargs)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    expire_on_commit=False,
)
db_session = scoped_session(SessionLocal)


class Base(DeclarativeBase):
    """Classe base declarativa do SQLAlchemy 2.x."""


class _PrefixoApiMiddleware:
    """Permite que a API responda tanto em `/<rota>` quanto montada sob `/api/<rota>`."""

    def __init__(self, wsgi_app: Any, prefixo: str = "/api") -> None:
        self.wsgi_app = wsgi_app
        self.prefixo = prefixo.rstrip("/")

    def __call__(self, environ: dict[str, Any], start_response: Any) -> Any:
        caminho = environ.get("PATH_INFO", "")
        if caminho == self.prefixo or caminho.startswith(f"{self.prefixo}/"):
            novo_caminho = caminho[len(self.prefixo) :] or "/"
            environ = dict(environ)
            environ["SCRIPT_NAME"] = environ.get("SCRIPT_NAME", "") + self.prefixo
            environ["PATH_INFO"] = novo_caminho
        return self.wsgi_app(environ, start_response)


app = Flask(__name__)
app.config["SECRET_KEY"] = SECRET_KEY
app.json.ensure_ascii = False
app.wsgi_app = _PrefixoApiMiddleware(app.wsgi_app)  # type: ignore[method-assign]
CORS(
    app,
    resources={r"/*": {"origins": "*"}},
    allow_headers=["Content-Type", "Authorization"],
    methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
)


@app.teardown_appcontext
def encerrar_sessao(exception: BaseException | None = None) -> None:
    """Remove a sessão com escopo ao final de cada requisição."""
    db_session.remove()


__all__ = [
    "Base",
    "Boolean",
    "CORS",
    "Column",
    "DATABASE_URL",
    "DateTime",
    "DeclarativeBase",
    "Flask",
    "Float",
    "ForeignKey",
    "Integer",
    "IntegrityError",
    "Mapped",
    "SECRET_KEY",
    "SQLAlchemyError",
    "SessionLocal",
    "String",
    "TOKEN_EXPIRACAO_SEGUNDOS",
    "Table",
    "Text",
    "UniqueConstraint",
    "app",
    "db_session",
    "engine",
    "func",
    "inspect",
    "joinedload",
    "jsonify",
    "mapped_column",
    "normalizar_url_postgres",
    "obter_url_banco",
    "relationship",
    "request",
    "select",
    "selectinload",
    "text",
]
