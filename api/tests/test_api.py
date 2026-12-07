"""Testes automatizados da API de Pessoas e Celulares."""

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


def test_normalizar_url_mysql():
    assert (
        normalizar_url_mysql("mysql://user:pass@host:3306/db?charset=utf8mb4")
        == "mysql+pymysql://user:pass@host:3306/db?charset=utf8mb4"
    )
    assert (
        normalizar_url_mysql("mysql://user:pass@host:3306/db")
        == "mysql+pymysql://user:pass@host:3306/db"
    )
    assert (
        normalizar_url_mysql("mysql+pymysql://user:pass@host:3306/db")
        == "mysql+pymysql://user:pass@host:3306/db"
    )

    mysql_engine = create_engine(normalizar_url_mysql("mysql://user:pass@localhost:3306/db"))
    assert mysql_engine.dialect.name == "mysql"
    assert mysql_engine.dialect.driver == "pymysql"
    mysql_engine.dispose()


def test_rota_raiz_e_cors(client):
    resp = client.get("/", headers={"Origin": "http://localhost:3000"})
    assert resp.status_code == 200
    assert resp.headers.get("Access-Control-Allow-Origin") in {
        "*",
        "http://localhost:3000",
    }
    data = resp.get_json()
    assert data["resultado"] == "ok"


def test_criar_tabelas_e_crud_pessoas(client):
    # Cria tabelas
    resp = client.post("/criar-tabelas")
    assert resp.status_code == 200
    assert resp.get_json() == {
        "resultado": "ok",
        "detalhes": "Tabelas criadas com sucesso.",
    }

    # Lista vazia inicialmente
    resp = client.get("/pessoas")
    assert resp.status_code == 200
    assert resp.get_json() == {"resultado": "ok", "detalhes": []}

    # Insere pessoa
    resp = client.post(
        "/pessoas",
        json={
            "nome": "Ana Silva",
            "email": "ana@example.com",
            "telefone": "(47) 99999-1111",
        },
    )
    assert resp.status_code == 201
    corpo = resp.get_json()
    assert corpo["resultado"] == "ok"
    pessoa = corpo["detalhes"]
    assert pessoa["nome"] == "Ana Silva"
    assert pessoa["email"] == "ana@example.com"
    assert pessoa["telefone"] == "(47) 99999-1111"
    assert pessoa["celulares"] == []
    pessoa_id = pessoa["id"]

    # Impede e-mail duplicado
    resp_dup = client.post(
        "/pessoas",
        json={
            "nome": "Outra Ana",
            "email": "ana@example.com",
            "telefone": "(47) 98888-2222",
        },
    )
    assert resp_dup.status_code == 400
    assert resp_dup.get_json()["resultado"] == "erro"

    # Busca por ID
    resp_get = client.get(f"/pessoas/{pessoa_id}")
    assert resp_get.status_code == 200
    assert resp_get.get_json()["detalhes"]["email"] == "ana@example.com"

    # Atualiza pessoa
    resp_put = client.put(
        f"/pessoas/{pessoa_id}",
        json={"nome": "Ana Paula Silva", "telefone": "(47) 97777-3333"},
    )
    assert resp_put.status_code == 200
    atualizada = resp_put.get_json()["detalhes"]
    assert atualizada["nome"] == "Ana Paula Silva"
    assert atualizada["telefone"] == "(47) 97777-3333"
    assert atualizada["email"] == "ana@example.com"

    # Lista pessoas
    resp_list = client.get("/pessoas")
    assert resp_list.status_code == 200
    assert len(resp_list.get_json()["detalhes"]) == 1

    # Exclui pessoa
    resp_del = client.delete(f"/pessoas/{pessoa_id}")
    assert resp_del.status_code == 200
    assert resp_del.get_json()["resultado"] == "ok"

    # Busca após exclusão -> 404
    resp_404 = client.get(f"/pessoas/{pessoa_id}")
    assert resp_404.status_code == 404
    assert resp_404.get_json()["resultado"] == "erro"


def test_crud_celulares_e_cascade_delete(client):
    client.post("/criar-tabelas")

    # Cria duas pessoas
    p1 = client.post(
        "/pessoas",
        json={"nome": "Bruno", "email": "bruno@example.com", "telefone": "11999990001"},
    ).get_json()["detalhes"]
    p2 = client.post(
        "/pessoas",
        json={"nome": "Carla", "email": "carla@example.com", "telefone": "11999990002"},
    ).get_json()["detalhes"]

    # Cria celular vinculado à pessoa inexistente -> 404
    resp_invalid_fk = client.post(
        "/celulares",
        json={
            "numero": "11988887777",
            "modelo": "Galaxy S24",
            "marca": "Samsung",
            "pessoa_id": 9999,
        },
    )
    assert resp_invalid_fk.status_code == 404
    assert resp_invalid_fk.get_json()["resultado"] == "erro"

    # Cria dois celulares para p1 e um para p2
    resp_c1 = client.post(
        "/celulares",
        json={
            "numero": "11911112222",
            "modelo": "iPhone 16",
            "marca": "Apple",
            "pessoa_id": p1["id"],
        },
    )
    assert resp_c1.status_code == 201
    c1 = resp_c1.get_json()["detalhes"]
    assert c1["numero"] == "11911112222"
    assert c1["pessoa"]["id"] == p1["id"]

    resp_c2 = client.post(
        "/celulares",
        json={
            "numero": "11933334444",
            "modelo": "Pixel 9",
            "marca": "Google",
            "pessoa_id": p1["id"],
        },
    )
    assert resp_c2.status_code == 201
    c2 = resp_c2.get_json()["detalhes"]

    resp_c3 = client.post(
        "/celulares",
        json={
            "numero": "11955556666",
            "modelo": "Moto Edge",
            "marca": "Motorola",
            "pessoa_id": p2["id"],
        },
    )
    assert resp_c3.status_code == 201
    c3 = resp_c3.get_json()["detalhes"]

    # Atualiza celular c2
    resp_put = client.put(
        f"/celulares/{c2['id']}",
        json={"modelo": "Pixel 9 Pro"},
    )
    assert resp_put.status_code == 200
    assert resp_put.get_json()["detalhes"]["modelo"] == "Pixel 9 Pro"

    # Lista celulares filtrando por pessoa_id
    resp_filter = client.get(f"/celulares?pessoa_id={p1['id']}")
    assert resp_filter.status_code == 200
    assert len(resp_filter.get_json()["detalhes"]) == 2

    # Verifica que p1 possui os 2 celulares
    resp_p1 = client.get(f"/pessoas/{p1['id']}")
    assert len(resp_p1.get_json()["detalhes"]["celulares"]) == 2

    # Exclui p1 e verifica exclusão em cascata dos celulares de p1
    resp_del_p1 = client.delete(f"/pessoas/{p1['id']}")
    assert resp_del_p1.status_code == 200

    resp_all_cel = client.get("/celulares")
    restantes = resp_all_cel.get_json()["detalhes"]
    assert len(restantes) == 1
    assert restantes[0]["id"] == c3["id"]

    # Exclui o celular restante diretamente
    resp_del_c3 = client.delete(f"/celulares/{c3['id']}")
    assert resp_del_c3.status_code == 200
    assert client.get("/celulares").get_json()["detalhes"] == []


def test_erros_validacao_e_rotas_inexistentes(client):
    client.post("/criar-tabelas")

    # JSON inválido/ausente
    resp = client.post("/pessoas", data="nao-e-json", content_type="text/plain")
    assert resp.status_code == 400
    assert resp.get_json()["resultado"] == "erro"

    # Campos obrigatórios ausentes
    resp = client.post("/pessoas", json={"nome": "Sem Email"})
    assert resp.status_code == 400
    assert resp.get_json()["resultado"] == "erro"

    # Número de celular não-texto
    resp = client.post(
        "/celulares",
        json={"numero": 11999999999, "modelo": "X", "marca": "Y", "pessoa_id": 1},
    )
    assert resp.status_code == 400
    assert resp.get_json()["resultado"] == "erro"

    # Rota inexistente -> 404 em formato padrão
    resp = client.get("/rota-que-nao-existe")
    assert resp.status_code == 404
    assert resp.get_json()["resultado"] == "erro"

    # Método não permitido -> 405 em formato padrão
    resp = client.delete("/criar-tabelas")
    assert resp.status_code == 405
    assert resp.get_json()["resultado"] == "erro"
