"""Testes automatizados da API GameReview (8 entidades, RBAC e relacionamentos N:N)."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

# Configura banco temporário antes de importar os módulos da aplicação
_TMP_DIR = tempfile.TemporaryDirectory()
_TEST_DB_PATH = Path(_TMP_DIR.name) / "test.db"
os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DB_PATH.as_posix()}"

import atexit  # noqa: E402
import pytest  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402

from index import app as vercel_app  # noqa: E402
from src.configuracoes import (  # noqa: E402
    Base,
    db_session,
    engine,
    normalizar_url_postgres,
    obter_url_banco,
)


@atexit.register
def _limpar_banco_teste() -> None:
    db_session.remove()
    engine.dispose()
    _TMP_DIR.cleanup()


@pytest.fixture()
def client():
    Base.metadata.drop_all(bind=engine)
    vercel_app.config["TESTING"] = True
    with vercel_app.test_client() as test_client:
        yield test_client
    db_session.remove()
    Base.metadata.drop_all(bind=engine)


def _registrar(client, nome: str, username: str, email: str, tipo: str = "usuario") -> str:
    resp = client.post(
        "/auth/registro",
        json={
            "nome": nome,
            "username": username,
            "email": email,
            "tipo": tipo,
            "senha": "Gamer@2026",
            "confirmar_senha": "Gamer@2026",
        },
    )
    assert resp.status_code == 201, resp.get_json()
    return resp.get_json()["detalhes"]["token"]


def test_normalizar_url_postgres():
    assert (
        normalizar_url_postgres("postgres://user:pass@host:5432/db?sslmode=require")
        == "postgresql+psycopg://user:pass@host:5432/db?sslmode=require"
    )
    assert (
        normalizar_url_postgres("postgresql://user:pass@host:5432/db?sslmode=require")
        == "postgresql+psycopg://user:pass@host:5432/db?sslmode=require"
    )
    pg_engine = create_engine(
        normalizar_url_postgres("postgresql://user:pass@localhost:5432/db"),
        connect_args={"prepare_threshold": None},
    )
    assert pg_engine.dialect.name == "postgresql"
    assert pg_engine.dialect.driver == "psycopg"
    pg_engine.dispose()


def test_obter_url_banco_com_prefixo_storage_neon(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("POSTGRES_URL", raising=False)
    monkeypatch.setenv(
        "STORAGE_DATABASE_URL",
        "postgresql://neondb_owner:secret@ep-demo-pooler.sa-east-1.aws.neon.tech/neondb?sslmode=require",
    )
    assert obter_url_banco() == (
        "postgresql+psycopg://neondb_owner:secret@ep-demo-pooler.sa-east-1.aws.neon.tech/neondb?sslmode=require"
    )


def test_oito_entidades_e_permissoes_completas(client):
    resp_tables = client.post("/criar-tabelas")
    assert resp_tables.status_code == 200

    # 1. Usuario (admin, critica, usuario)
    token_admin = _registrar(client, "Helena Admin", "helena.adm", "helena@example.com", "admin")
    token_crit = _registrar(client, "Carlos Critico", "carlos.crit", "carlos@example.com", "critica")
    token_user = _registrar(client, "Ana Jogadora", "ana.play", "ana@example.com", "usuario")

    h_admin = {"Authorization": f"Bearer {token_admin}"}
    h_crit = {"Authorization": f"Bearer {token_crit}"}
    h_user = {"Authorization": f"Bearer {token_user}"}

    # 2. Desenvolvedora (somente admin cria)
    assert (
        client.post("/desenvolvedoras", headers=h_user, json={"nome": "FromSoftware"}).status_code
        == 403
    )
    resp_dev = client.post(
        "/desenvolvedoras",
        headers=h_admin,
        json={"nome": "FromSoftware", "pais": "Japão", "site_url": "https://fromsoftware.jp"},
    )
    assert resp_dev.status_code == 201
    dev_id = resp_dev.get_json()["detalhes"]["id"]

    # 3. Genero e 4. Plataforma (seed automático + criação pelo admin)
    generos = client.get("/generos", headers=h_user).get_json()["detalhes"]
    plataformas = client.get("/plataformas", headers=h_user).get_json()["detalhes"]
    assert len(generos) >= 5
    assert len(plataformas) >= 5

    resp_novo_gen = client.post(
        "/generos",
        headers=h_admin,
        json={"nome": "Soulslike", "descricao": "Combate tático e exploração desafiadora."},
    )
    assert resp_novo_gen.status_code == 201
    soulslike_id = resp_novo_gen.get_json()["detalhes"]["id"]
    rpg_id = next(g["id"] for g in generos if g["nome"] == "RPG")
    pc_id = next(p["id"] for p in plataformas if p["nome"] == "PC")
    ps5_id = next(p["id"] for p in plataformas if p["nome"] == "PS5")

    resp_nova_plat = client.post(
        "/plataformas",
        headers=h_admin,
        json={"nome": "Steam Deck", "fabricante": "Valve"},
    )
    assert resp_nova_plat.status_code == 201
    assert client.post("/plataformas", headers=h_crit, json={"nome": "OutroX"}).status_code == 403

    # 5. Jogo com Desenvolvedora + múltiplos Gêneros (N:N) + múltiplas Plataformas (N:N)
    payload_jogo = {
        "titulo": "Elden Ring",
        "desenvolvedora_id": dev_id,
        "ano_lancamento": 2022,
        "genero_ids": [rpg_id, soulslike_id],
        "plataforma_ids": [pc_id, ps5_id],
        "sinopse": "RPG de ação em mundo aberto nas Terras Intermédias com exploração livre.",
    }
    assert client.post("/jogos", headers=h_user, json=payload_jogo).status_code == 403
    assert client.post("/jogos", headers=h_crit, json=payload_jogo).status_code == 403

    resp_jogo = client.post("/jogos", headers=h_admin, json=payload_jogo)
    assert resp_jogo.status_code == 201
    jogo = resp_jogo.get_json()["detalhes"]
    jogo_id = jogo["id"]
    assert jogo["desenvolvedora"]["nome"] == "FromSoftware"
    assert {g["nome"] for g in jogo["generos"]} == {"RPG", "Soulslike"}
    assert {p["nome"] for p in jogo["plataformas"]} == {"PC", "PS5"}

    # 6. Review (critica e usuario podem; admin não pode)
    assert (
        client.post(
            "/reviews",
            headers=h_admin,
            json={
                "jogo_id": jogo_id,
                "nota": 10,
                "status": "Finalizado",
                "resumo": "Excelente jogo.",
                "comentario": "Admin não deve conseguir publicar review.",
            },
        ).status_code
        == 403
    )

    resp_crit_rev = client.post(
        "/reviews",
        headers=h_crit,
        json={
            "jogo_id": jogo_id,
            "nota": 9.5,
            "status": "Finalizado",
            "resumo": "Direção de arte e combate em nível excepcional.",
            "comentario": "O design de mundo recompensa a curiosidade do jogador sem guiar demais.",
        },
    )
    assert resp_crit_rev.status_code == 201
    crit_review_id = resp_crit_rev.get_json()["detalhes"]["id"]

    resp_user_rev = client.post(
        "/reviews",
        headers=h_user,
        json={
            "jogo_id": jogo_id,
            "nota": 8.5,
            "status": "Jogando",
            "resumo": "Desafiador e viciante desde o começo.",
            "comentario": "Chefes memoráveis e muita liberdade de build para explorar.",
        },
    )
    assert resp_user_rev.status_code == 201

    # Duplicidade de review no mesmo jogo -> 409
    assert (
        client.post(
            "/reviews",
            headers=h_user,
            json={
                "jogo_id": jogo_id,
                "nota": 9.0,
                "status": "Finalizado",
                "resumo": "Tentativa duplicada.",
                "comentario": "Não deve permitir duas reviews do mesmo usuário no mesmo jogo.",
            },
        ).status_code
        == 409
    )

    # 7. ComentarioReview (qualquer autenticado comenta; autor ou admin exclui)
    resp_com = client.post(
        f"/reviews/{crit_review_id}/comentarios",
        headers=h_user,
        json={"conteudo": "Concordo totalmente com a análise sobre a exploração!"},
    )
    assert resp_com.status_code == 201
    comentario_id = resp_com.get_json()["detalhes"]["id"]
    assert resp_com.get_json()["detalhes"]["autor"]["username"] == "ana.play"

    # Crítica não pode excluir comentário da usuária -> 403
    assert client.delete(f"/comentarios/{comentario_id}", headers=h_crit).status_code == 403

    # 8. VotoReview (alternar voto "Útil")
    resp_voto_on = client.post(f"/reviews/{crit_review_id}/voto", headers=h_user)
    assert resp_voto_on.status_code == 200
    assert resp_voto_on.get_json()["detalhes"]["votos_uteis"] == 1
    assert resp_voto_on.get_json()["detalhes"]["usuario_votou_util"] is True

    # Detalhe do jogo traz médias, votos úteis e comentários
    detalhe = client.get(f"/jogos/{jogo_id}", headers=h_user).get_json()["detalhes"]
    assert detalhe["nota_media"] == 9.0
    assert detalhe["nota_media_critica"] == 9.5
    assert detalhe["nota_media_usuarios"] == 8.5
    rev_crit_detalhe = next(r for r in detalhe["reviews"] if r["id"] == crit_review_id)
    assert rev_crit_detalhe["votos_uteis"] == 1
    assert rev_crit_detalhe["usuario_votou_util"] is True
    assert rev_crit_detalhe["total_comentarios"] == 1

    # Desmarca voto útil
    resp_voto_off = client.post(f"/reviews/{crit_review_id}/voto", headers=h_user)
    assert resp_voto_off.get_json()["detalhes"]["votos_uteis"] == 0
    assert resp_voto_off.get_json()["detalhes"]["usuario_votou_util"] is False

    # Dashboard retorna listas das entidades auxiliares
    dash = client.get("/dashboard", headers=h_user).get_json()["detalhes"]
    assert len(dash["desenvolvedoras"]) >= 1
    assert len(dash["generos"]) >= 5
    assert len(dash["plataformas"]) >= 5

    # Admin exclui comentário e depois jogo (cascade)
    assert client.delete(f"/comentarios/{comentario_id}", headers=h_admin).status_code == 200
    assert client.delete(f"/jogos/{jogo_id}", headers=h_admin).status_code == 200
    assert client.get("/jogos", headers=h_user).get_json()["detalhes"] == []


def test_rotas_com_prefixo_api_para_vercel_services(client):
    assert client.get("/api").status_code == 200
    assert client.get("/api/").status_code == 200
    assert client.post("/api/criar-tabelas").status_code == 200

    resp_reg = client.post(
        "/api/auth/registro",
        json={
            "nome": "Lucas Vercel",
            "username": "lucas.vercel",
            "email": "lucas@example.com",
            "tipo": "usuario",
            "senha": "Gamer@2026",
            "confirmar_senha": "Gamer@2026",
        },
    )
    assert resp_reg.status_code == 201
    token = resp_reg.get_json()["detalhes"]["token"]

    resp_me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert resp_me.status_code == 200
    assert resp_me.get_json()["detalhes"]["username"] == "lucas.vercel"
