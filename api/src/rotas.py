"""Rotas Flask da API, utilizando exclusivamente a camada de serviços."""

from __future__ import annotations

from typing import Any

from src.configuracoes import app, jsonify, request
from src.servicos import (
    ErroServico,
    atualizar_celular,
    atualizar_pessoa,
    buscar_celular,
    buscar_pessoa,
    criar_celular,
    criar_pessoa,
    criar_tabelas,
    excluir_celular,
    excluir_pessoa,
    listar_celulares,
    listar_pessoas,
)


def _resposta_ok(detalhes: Any, status_code: int = 200):
    return jsonify({"resultado": "ok", "detalhes": detalhes}), status_code


def _resposta_erro(mensagem: str, status_code: int = 500):
    return jsonify({"resultado": "erro", "detalhes": mensagem}), status_code


def _obter_json_requisicao() -> dict[str, Any] | None:
    dados = request.get_json(silent=True)
    if not isinstance(dados, dict):
        return None
    return dados


# ---------------------------------------------------------------------------
# Rota inicial e criação de tabelas
# ---------------------------------------------------------------------------


@app.route("/", methods=["GET"])
def rota_inicio():
    return _resposta_ok("API de Pessoas e Celulares em execução.")


@app.route("/criar-tabelas", methods=["POST"])
def rota_criar_tabelas():
    try:
        mensagem = criar_tabelas()
        return _resposta_ok(mensagem, 200)
    except ErroServico as erro:
        return _resposta_erro(str(erro), erro.status_code)
    except Exception as erro:
        return _resposta_erro(f"Erro interno do servidor: {erro}", 500)


# ---------------------------------------------------------------------------
# Rotas de Pessoa (/pessoas)
# ---------------------------------------------------------------------------


@app.route("/pessoas", methods=["GET"])
def rota_listar_pessoas():
    try:
        pessoas = listar_pessoas()
        return _resposta_ok(pessoas, 200)
    except ErroServico as erro:
        return _resposta_erro(str(erro), erro.status_code)
    except Exception as erro:
        return _resposta_erro(f"Erro interno do servidor: {erro}", 500)


@app.route("/pessoas/<int:pessoa_id>", methods=["GET"])
def rota_buscar_pessoa(pessoa_id: int):
    try:
        pessoa = buscar_pessoa(pessoa_id)
        return _resposta_ok(pessoa, 200)
    except ErroServico as erro:
        return _resposta_erro(str(erro), erro.status_code)
    except Exception as erro:
        return _resposta_erro(f"Erro interno do servidor: {erro}", 500)


@app.route("/pessoas", methods=["POST"])
def rota_criar_pessoa():
    dados = _obter_json_requisicao()
    if dados is None:
        return _resposta_erro("O corpo da requisição deve ser um JSON válido.", 400)

    try:
        pessoa = criar_pessoa(dados)
        return _resposta_ok(pessoa, 201)
    except ErroServico as erro:
        return _resposta_erro(str(erro), erro.status_code)
    except Exception as erro:
        return _resposta_erro(f"Erro interno do servidor: {erro}", 500)


@app.route("/pessoas/<int:pessoa_id>", methods=["PUT"])
def rota_atualizar_pessoa(pessoa_id: int):
    dados = _obter_json_requisicao()
    if dados is None:
        return _resposta_erro("O corpo da requisição deve ser um JSON válido.", 400)

    try:
        pessoa = atualizar_pessoa(pessoa_id, dados)
        return _resposta_ok(pessoa, 200)
    except ErroServico as erro:
        return _resposta_erro(str(erro), erro.status_code)
    except Exception as erro:
        return _resposta_erro(f"Erro interno do servidor: {erro}", 500)


@app.route("/pessoas/<int:pessoa_id>", methods=["DELETE"])
def rota_excluir_pessoa(pessoa_id: int):
    try:
        mensagem = excluir_pessoa(pessoa_id)
        return _resposta_ok(mensagem, 200)
    except ErroServico as erro:
        return _resposta_erro(str(erro), erro.status_code)
    except Exception as erro:
        return _resposta_erro(f"Erro interno do servidor: {erro}", 500)


# ---------------------------------------------------------------------------
# Rotas de Celular (/celulares)
# ---------------------------------------------------------------------------


@app.route("/celulares", methods=["GET"])
def rota_listar_celulares():
    pessoa_id_param = request.args.get("pessoa_id")
    pessoa_id: int | None = None
    if pessoa_id_param is not None:
        try:
            pessoa_id = int(pessoa_id_param)
        except ValueError:
            return _resposta_erro("O parâmetro 'pessoa_id' deve ser um número inteiro.", 400)

    try:
        celulares = listar_celulares(pessoa_id=pessoa_id)
        return _resposta_ok(celulares, 200)
    except ErroServico as erro:
        return _resposta_erro(str(erro), erro.status_code)
    except Exception as erro:
        return _resposta_erro(f"Erro interno do servidor: {erro}", 500)


@app.route("/celulares/<int:celular_id>", methods=["GET"])
def rota_buscar_celular(celular_id: int):
    try:
        celular = buscar_celular(celular_id)
        return _resposta_ok(celular, 200)
    except ErroServico as erro:
        return _resposta_erro(str(erro), erro.status_code)
    except Exception as erro:
        return _resposta_erro(f"Erro interno do servidor: {erro}", 500)


@app.route("/celulares", methods=["POST"])
def rota_criar_celular():
    dados = _obter_json_requisicao()
    if dados is None:
        return _resposta_erro("O corpo da requisição deve ser um JSON válido.", 400)

    try:
        celular = criar_celular(dados)
        return _resposta_ok(celular, 201)
    except ErroServico as erro:
        return _resposta_erro(str(erro), erro.status_code)
    except Exception as erro:
        return _resposta_erro(f"Erro interno do servidor: {erro}", 500)


@app.route("/celulares/<int:celular_id>", methods=["PUT"])
def rota_atualizar_celular(celular_id: int):
    dados = _obter_json_requisicao()
    if dados is None:
        return _resposta_erro("O corpo da requisição deve ser um JSON válido.", 400)

    try:
        celular = atualizar_celular(celular_id, dados)
        return _resposta_ok(celular, 200)
    except ErroServico as erro:
        return _resposta_erro(str(erro), erro.status_code)
    except Exception as erro:
        return _resposta_erro(f"Erro interno do servidor: {erro}", 500)


@app.route("/celulares/<int:celular_id>", methods=["DELETE"])
def rota_excluir_celular(celular_id: int):
    try:
        mensagem = excluir_celular(celular_id)
        return _resposta_ok(mensagem, 200)
    except ErroServico as erro:
        return _resposta_erro(str(erro), erro.status_code)
    except Exception as erro:
        return _resposta_erro(f"Erro interno do servidor: {erro}", 500)


# ---------------------------------------------------------------------------
# Tratadores de erro globais
# ---------------------------------------------------------------------------


@app.errorhandler(404)
def erro_404(_erro):
    return _resposta_erro("Rota não encontrada.", 404)


@app.errorhandler(405)
def erro_405(_erro):
    return _resposta_erro("Método HTTP não permitido para esta rota.", 405)


@app.errorhandler(500)
def erro_500(_erro):
    return _resposta_erro("Erro interno do servidor.", 500)


if __name__ == "__main__":
    app.run(debug=True)
