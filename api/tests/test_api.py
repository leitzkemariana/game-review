"""Testes automatizados da API GameReview (papéis, catálogo de jogos e reviews)."""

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
from src.configuracoes import Base, db_session, engine, normalizar_url_mysql  # noqa: E402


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


def test_normalizar_url_mysql():
    assert (
        normalizar_url_mysql("mysql://user:pass@host:3306/db?charset=utf8mb4")
        == "mysql+pymysql://user:pass@host:3306/db?charset=utf8mb4"
    )
    assert (
        normalizar_url_mysql("mysql+pymysql://user:pass@host:3306/db")
        == "mysql+pymysql://user:pass@host:3306/db"
    )

    mysql_engine = create_engine(normalizar_url_mysql("mysql://user:pass@localhost:3306/db"))
    assert mysql_engine.dialect.name == "mysql"
    assert mysql_engine.dialect.driver == "pymysql"
    mysql_engine.dispose()


def test_validacoes_registro_e_tipos_usuario(client):
    client.post("/criar-tabelas")

    resp = client.post(
        "/auth/registro",
        json={
            "nome": "1",
            "username": "ab..cd",
            "email": "invalido",
            "tipo": "superadmin",
            "senha": "fraca",
            "confirmar_senha": "outra",
        },
    )
    assert resp.status_code == 400
    body = resp.get_json()
    assert set(body["erros"].keys()) == {
        "nome",
        "username",
        "email",
        "tipo",
        "senha",
        "confirmar_senha",
    }

    # Cadastro dos três tipos válidos
    token_user = _registrar(client, "Ana Silva", "ana.silva", "ana@example.com", "usuario")
    token_crit = _registrar(client, "Carlos Critico", "carlos.crit", "carlos@example.com", "critica")
    token_admin = _registrar(client, "Helena Admin", "helena.adm", "helena@example.com", "admin")

    assert client.get("/auth/me", headers={"Authorization": f"Bearer {token_user}"}).get_json()["detalhes"]["tipo"] == "usuario"
    assert client.get("/auth/me", headers={"Authorization": f"Bearer {token_crit}"}).get_json()["detalhes"]["tipo"] == "critica"
    assert client.get("/auth/me", headers={"Authorization": f"Bearer {token_admin}"}).get_json()["detalhes"]["tipo"] == "admin"


def test_permissoes_catalogo_jogos_e_reviews(client):
    client.post("/criar-tabelas")

    token_admin = _registrar(client, "Helena Admin", "helena.adm", "helena@example.com", "admin")
    token_crit = _registrar(client, "Carlos Critico", "carlos.crit", "carlos@example.com", "critica")
    token_user = _registrar(client, "Ana Jogadora", "ana.play", "ana@example.com", "usuario")

    h_admin = {"Authorization": f"Bearer {token_admin}"}
    h_crit = {"Authorization": f"Bearer {token_crit}"}
    h_user = {"Authorization": f"Bearer {token_user}"}

    payload_jogo = {
        "titulo": "Elden Ring",
        "desenvolvedora": "FromSoftware",
        "ano_lancamento": 2022,
        "plataforma": "Multiplataforma",
        "genero": "RPG",
        "sinopse": "RPG de ação em mundo aberto nas Terras Intermédias com exploração livre.",
    }

    # Usuário normal e crítica não podem cadastrar jogos -> 403
    assert client.post("/jogos", headers=h_user, json=payload_jogo).status_code == 403
    assert client.post("/jogos", headers=h_crit, json=payload_jogo).status_code == 403

    # Admin cadastra jogo -> 201
    resp_jogo = client.post("/jogos", headers=h_admin, json=payload_jogo)
    assert resp_jogo.status_code == 201
    jogo_id = resp_jogo.get_json()["detalhes"]["id"]

    # Admin não pode publicar review -> 403
    resp_adm_rev = client.post(
        "/reviews",
        headers=h_admin,
        json={
            "jogo_id": jogo_id,
            "nota": 10,
            "status": "Finalizado",
            "resumo": "Obra-prima absoluta.",
            "comentario": "Tentativa de review por administrador deve ser bloqueada.",
        },
    )
    assert resp_adm_rev.status_code == 403

    # Crítica especializada publica review (nota 9.5)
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
    assert resp_crit_rev.get_json()["detalhes"]["autor"]["tipo"] == "critica"

    # Usuário normal publica review (nota 8.5)
    resp_user_rev = client.post(
        "/reviews",
        headers=h_user,
        json={
            "jogo_id": jogo_id,
            "nota": 8.5,
            "status": "Jogando",
            "resumo": "Desafiador e viciante desde as primeiras horas.",
            "comentario": "Alguns chefes são bem difíceis, mas a sensação de vitória compensa muito.",
        },
    )
    assert resp_user_rev.status_code == 201

    # Mesmo usuário não pode avaliar o mesmo jogo duas vezes -> 409
    resp_dup_rev = client.post(
        "/reviews",
        headers=h_user,
        json={
            "jogo_id": jogo_id,
            "nota": 9.0,
            "status": "Finalizado",
            "resumo": "Segunda tentativa no mesmo jogo.",
            "comentario": "Não deve ser aceita uma segunda review do mesmo usuário.",
        },
    )
    assert resp_dup_rev.status_code == 409

    # Usuário e crítica veem jogo com médias corretas (geral 9.0, crítica 9.5, usuários 8.5)
    resp_detalhe = client.get(f"/jogos/{jogo_id}", headers=h_user)
    assert resp_detalhe.status_code == 200
    jogo = resp_detalhe.get_json()["detalhes"]
    assert jogo["nota_media"] == 9.0
    assert jogo["nota_media_critica"] == 9.5
    assert jogo["nota_media_usuarios"] == 8.5
    assert jogo["total_reviews"] == 2
    assert jogo["total_reviews_critica"] == 1
    assert jogo["total_reviews_usuarios"] == 1
    assert len(jogo["reviews"]) == 2
    assert jogo["minha_review_id"] is not None

    # Usuário normal não pode excluir review da crítica -> 403
    assert client.delete(f"/reviews/{crit_review_id}", headers=h_user).status_code == 403

    # Admin pode moderar/excluir review -> 200
    assert client.delete(f"/reviews/{crit_review_id}", headers=h_admin).status_code == 200

    # Admin pode editar e excluir o jogo
    resp_edit = client.put(
        f"/jogos/{jogo_id}",
        headers=h_admin,
        json={**payload_jogo, "ano_lancamento": 2022, "plataforma": "PC"},
    )
    assert resp_edit.status_code == 200
    assert resp_edit.get_json()["detalhes"]["plataforma"] == "PC"

    # Usuário não pode excluir jogo -> 403
    assert client.delete(f"/jogos/{jogo_id}", headers=h_user).status_code == 403

    # Admin exclui jogo -> 200
    assert client.delete(f"/jogos/{jogo_id}", headers=h_admin).status_code == 200
    assert client.get("/jogos", headers=h_user).get_json()["detalhes"] == []
