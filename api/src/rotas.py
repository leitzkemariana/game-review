"""Rotas Flask da API GameReview (8 entidades), utilizando exclusivamente a camada de serviços."""

from __future__ import annotations

from typing import Any

from src.configuracoes import app, jsonify, request
from src.modelos import Usuario
from src.servicos import (
    ErroAutenticacao,
    ErroServico,
    alternar_voto_review,
    atualizar_jogo,
    autenticar_usuario,
    buscar_jogo,
    criar_comentario_review,
    criar_desenvolvedora,
    criar_genero,
    criar_jogo,
    criar_plataforma,
    criar_review,
    criar_tabelas,
    excluir_comentario_review,
    excluir_jogo,
    excluir_review,
    listar_desenvolvedoras,
    listar_generos,
    listar_jogos,
    listar_plataformas,
    listar_reviews,
    obter_dashboard,
    registrar_usuario,
    validar_token_usuario,
)

_tabelas_inicializadas = False


def _garantir_tabelas_em_producao() -> None:
    """Garante a criação/sincronização automática das tabelas fora dos testes."""
    global _tabelas_inicializadas
    if _tabelas_inicializadas or app.config.get("TESTING"):
        return
    criar_tabelas()
    _tabelas_inicializadas = True


def _resposta_ok(detalhes: Any, status_code: int = 200):
    return jsonify({"resultado": "ok", "detalhes": detalhes}), status_code


def _resposta_erro(
    mensagem: str,
    status_code: int = 500,
    erros: dict[str, str] | None = None,
):
    corpo: dict[str, Any] = {"resultado": "erro", "detalhes": mensagem}
    if erros:
        corpo["erros"] = erros
    return jsonify(corpo), status_code


def _obter_json_requisicao() -> dict[str, Any] | None:
    dados = request.get_json(silent=True)
    if not isinstance(dados, dict):
        return None
    return dados


def _obter_usuario_autenticado() -> Usuario:
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        raise ErroAutenticacao("Autenticação obrigatória. Faça login para continuar.")
    token = auth_header[len("Bearer ") :].strip()
    return validar_token_usuario(token)


# ---------------------------------------------------------------------------
# Saúde da API e criação de tabelas
# ---------------------------------------------------------------------------


@app.route("/", methods=["GET"])
def rota_inicio():
    return _resposta_ok("API GameReview em execução.")


@app.route("/criar-tabelas", methods=["POST"])
def rota_criar_tabelas():
    try:
        mensagem = criar_tabelas()
        return _resposta_ok(mensagem, 200)
    except ErroServico as erro:
        return _resposta_erro(str(erro), erro.status_code, erro.erros)
    except Exception as erro:
        return _resposta_erro(f"Erro interno do servidor: {erro}", 500)


# ---------------------------------------------------------------------------
# 1. Autenticação (/auth)
# ---------------------------------------------------------------------------


@app.route("/auth/registro", methods=["POST"])
def rota_registro():
    dados = _obter_json_requisicao()
    if dados is None:
        return _resposta_erro("O corpo da requisição deve ser um JSON válido.", 400)

    try:
        _garantir_tabelas_em_producao()
        resultado = registrar_usuario(dados)
        return _resposta_ok(resultado, 201)
    except ErroServico as erro:
        return _resposta_erro(str(erro), erro.status_code, erro.erros)
    except Exception as erro:
        return _resposta_erro(f"Erro interno do servidor: {erro}", 500)


@app.route("/auth/login", methods=["POST"])
def rota_login():
    dados = _obter_json_requisicao()
    if dados is None:
        return _resposta_erro("O corpo da requisição deve ser um JSON válido.", 400)

    try:
        _garantir_tabelas_em_producao()
        resultado = autenticar_usuario(dados)
        return _resposta_ok(resultado, 200)
    except ErroServico as erro:
        return _resposta_erro(str(erro), erro.status_code, erro.erros)
    except Exception as erro:
        return _resposta_erro(f"Erro interno do servidor: {erro}", 500)


@app.route("/auth/me", methods=["GET"])
def rota_me():
    try:
        _garantir_tabelas_em_producao()
        usuario = _obter_usuario_autenticado()
        return _resposta_ok(usuario.to_dict(), 200)
    except ErroServico as erro:
        return _resposta_erro(str(erro), erro.status_code, erro.erros)
    except Exception as erro:
        return _resposta_erro(f"Erro interno do servidor: {erro}", 500)


# ---------------------------------------------------------------------------
# 2. Desenvolvedoras, 3. Gêneros e 4. Plataformas
# ---------------------------------------------------------------------------


@app.route("/desenvolvedoras", methods=["GET"])
def rota_listar_desenvolvedoras():
    try:
        _garantir_tabelas_em_producao()
        _obter_usuario_autenticado()
        return _resposta_ok(listar_desenvolvedoras(), 200)
    except ErroServico as erro:
        return _resposta_erro(str(erro), erro.status_code, erro.erros)
    except Exception as erro:
        return _resposta_erro(f"Erro interno do servidor: {erro}", 500)


@app.route("/desenvolvedoras", methods=["POST"])
def rota_criar_desenvolvedora():
    dados = _obter_json_requisicao()
    if dados is None:
        return _resposta_erro("O corpo da requisição deve ser um JSON válido.", 400)

    try:
        _garantir_tabelas_em_producao()
        usuario = _obter_usuario_autenticado()
        return _resposta_ok(criar_desenvolvedora(usuario, dados), 201)
    except ErroServico as erro:
        return _resposta_erro(str(erro), erro.status_code, erro.erros)
    except Exception as erro:
        return _resposta_erro(f"Erro interno do servidor: {erro}", 500)


@app.route("/generos", methods=["GET"])
def rota_listar_generos():
    try:
        _garantir_tabelas_em_producao()
        _obter_usuario_autenticado()
        return _resposta_ok(listar_generos(), 200)
    except ErroServico as erro:
        return _resposta_erro(str(erro), erro.status_code, erro.erros)
    except Exception as erro:
        return _resposta_erro(f"Erro interno do servidor: {erro}", 500)


@app.route("/generos", methods=["POST"])
def rota_criar_genero():
    dados = _obter_json_requisicao()
    if dados is None:
        return _resposta_erro("O corpo da requisição deve ser um JSON válido.", 400)

    try:
        _garantir_tabelas_em_producao()
        usuario = _obter_usuario_autenticado()
        return _resposta_ok(criar_genero(usuario, dados), 201)
    except ErroServico as erro:
        return _resposta_erro(str(erro), erro.status_code, erro.erros)
    except Exception as erro:
        return _resposta_erro(f"Erro interno do servidor: {erro}", 500)


@app.route("/plataformas", methods=["GET"])
def rota_listar_plataformas():
    try:
        _garantir_tabelas_em_producao()
        _obter_usuario_autenticado()
        return _resposta_ok(listar_plataformas(), 200)
    except ErroServico as erro:
        return _resposta_erro(str(erro), erro.status_code, erro.erros)
    except Exception as erro:
        return _resposta_erro(f"Erro interno do servidor: {erro}", 500)


@app.route("/plataformas", methods=["POST"])
def rota_criar_plataforma():
    dados = _obter_json_requisicao()
    if dados is None:
        return _resposta_erro("O corpo da requisição deve ser um JSON válido.", 400)

    try:
        _garantir_tabelas_em_producao()
        usuario = _obter_usuario_autenticado()
        return _resposta_ok(criar_plataforma(usuario, dados), 201)
    except ErroServico as erro:
        return _resposta_erro(str(erro), erro.status_code, erro.erros)
    except Exception as erro:
        return _resposta_erro(f"Erro interno do servidor: {erro}", 500)


# ---------------------------------------------------------------------------
# 5. Catálogo de Jogos (/jogos)
# ---------------------------------------------------------------------------


@app.route("/jogos", methods=["GET"])
def rota_listar_jogos():
    try:
        _garantir_tabelas_em_producao()
        usuario = _obter_usuario_autenticado()
        jogos = listar_jogos(
            usuario_atual=usuario,
            busca=request.args.get("q"),
            genero=request.args.get("genero"),
            plataforma=request.args.get("plataforma"),
        )
        return _resposta_ok(jogos, 200)
    except ErroServico as erro:
        return _resposta_erro(str(erro), erro.status_code, erro.erros)
    except Exception as erro:
        return _resposta_erro(f"Erro interno do servidor: {erro}", 500)


@app.route("/jogos/<int:jogo_id>", methods=["GET"])
def rota_buscar_jogo(jogo_id: int):
    try:
        _garantir_tabelas_em_producao()
        usuario = _obter_usuario_autenticado()
        jogo = buscar_jogo(jogo_id, usuario_atual=usuario)
        return _resposta_ok(jogo, 200)
    except ErroServico as erro:
        return _resposta_erro(str(erro), erro.status_code, erro.erros)
    except Exception as erro:
        return _resposta_erro(f"Erro interno do servidor: {erro}", 500)


@app.route("/jogos", methods=["POST"])
def rota_criar_jogo():
    dados = _obter_json_requisicao()
    if dados is None:
        return _resposta_erro("O corpo da requisição deve ser um JSON válido.", 400)

    try:
        _garantir_tabelas_em_producao()
        usuario = _obter_usuario_autenticado()
        jogo = criar_jogo(usuario, dados)
        return _resposta_ok(jogo, 201)
    except ErroServico as erro:
        return _resposta_erro(str(erro), erro.status_code, erro.erros)
    except Exception as erro:
        return _resposta_erro(f"Erro interno do servidor: {erro}", 500)


@app.route("/jogos/<int:jogo_id>", methods=["PUT"])
def rota_atualizar_jogo(jogo_id: int):
    dados = _obter_json_requisicao()
    if dados is None:
        return _resposta_erro("O corpo da requisição deve ser um JSON válido.", 400)

    try:
        _garantir_tabelas_em_producao()
        usuario = _obter_usuario_autenticado()
        jogo = atualizar_jogo(usuario, jogo_id, dados)
        return _resposta_ok(jogo, 200)
    except ErroServico as erro:
        return _resposta_erro(str(erro), erro.status_code, erro.erros)
    except Exception as erro:
        return _resposta_erro(f"Erro interno do servidor: {erro}", 500)


@app.route("/jogos/<int:jogo_id>", methods=["DELETE"])
def rota_excluir_jogo(jogo_id: int):
    try:
        _garantir_tabelas_em_producao()
        usuario = _obter_usuario_autenticado()
        mensagem = excluir_jogo(usuario, jogo_id)
        return _resposta_ok(mensagem, 200)
    except ErroServico as erro:
        return _resposta_erro(str(erro), erro.status_code, erro.erros)
    except Exception as erro:
        return _resposta_erro(f"Erro interno do servidor: {erro}", 500)


# ---------------------------------------------------------------------------
# 6. Dashboard e Reviews
# ---------------------------------------------------------------------------


@app.route("/dashboard", methods=["GET"])
def rota_dashboard():
    try:
        _garantir_tabelas_em_producao()
        usuario = _obter_usuario_autenticado()
        dados = obter_dashboard(usuario)
        return _resposta_ok(dados, 200)
    except ErroServico as erro:
        return _resposta_erro(str(erro), erro.status_code, erro.erros)
    except Exception as erro:
        return _resposta_erro(f"Erro interno do servidor: {erro}", 500)


@app.route("/reviews", methods=["GET"])
def rota_listar_reviews():
    try:
        _garantir_tabelas_em_producao()
        usuario = _obter_usuario_autenticado()

        jogo_id: int | None = None
        if request.args.get("jogo_id") is not None:
            try:
                jogo_id = int(request.args["jogo_id"])
            except ValueError:
                return _resposta_erro("O parâmetro 'jogo_id' deve ser um número inteiro.", 400)

        usuario_id: int | None = None
        if request.args.get("usuario_id") is not None:
            try:
                usuario_id = int(request.args["usuario_id"])
            except ValueError:
                return _resposta_erro("O parâmetro 'usuario_id' deve ser um número inteiro.", 400)

        reviews = listar_reviews(
            usuario_atual=usuario,
            jogo_id=jogo_id,
            usuario_id=usuario_id,
            tipo_autor=request.args.get("tipo_autor"),
            busca=request.args.get("q"),
        )
        return _resposta_ok(reviews, 200)
    except ErroServico as erro:
        return _resposta_erro(str(erro), erro.status_code, erro.erros)
    except Exception as erro:
        return _resposta_erro(f"Erro interno do servidor: {erro}", 500)


@app.route("/reviews", methods=["POST"])
def rota_criar_review():
    dados = _obter_json_requisicao()
    if dados is None:
        return _resposta_erro("O corpo da requisição deve ser um JSON válido.", 400)

    try:
        _garantir_tabelas_em_producao()
        usuario = _obter_usuario_autenticado()
        review = criar_review(usuario, dados)
        return _resposta_ok(review, 201)
    except ErroServico as erro:
        return _resposta_erro(str(erro), erro.status_code, erro.erros)
    except Exception as erro:
        return _resposta_erro(f"Erro interno do servidor: {erro}", 500)


@app.route("/reviews/<int:review_id>", methods=["DELETE"])
def rota_excluir_review(review_id: int):
    try:
        _garantir_tabelas_em_producao()
        usuario = _obter_usuario_autenticado()
        mensagem = excluir_review(usuario, review_id)
        return _resposta_ok(mensagem, 200)
    except ErroServico as erro:
        return _resposta_erro(str(erro), erro.status_code, erro.erros)
    except Exception as erro:
        return _resposta_erro(f"Erro interno do servidor: {erro}", 500)


# ---------------------------------------------------------------------------
# 7. Comentários em Reviews e 8. Votos de Utilidade
# ---------------------------------------------------------------------------


@app.route("/reviews/<int:review_id>/comentarios", methods=["POST"])
def rota_criar_comentario(review_id: int):
    dados = _obter_json_requisicao()
    if dados is None:
        return _resposta_erro("O corpo da requisição deve ser um JSON válido.", 400)

    try:
        _garantir_tabelas_em_producao()
        usuario = _obter_usuario_autenticado()
        comentario = criar_comentario_review(usuario, review_id, dados)
        return _resposta_ok(comentario, 201)
    except ErroServico as erro:
        return _resposta_erro(str(erro), erro.status_code, erro.erros)
    except Exception as erro:
        return _resposta_erro(f"Erro interno do servidor: {erro}", 500)


@app.route("/comentarios/<int:comentario_id>", methods=["DELETE"])
def rota_excluir_comentario(comentario_id: int):
    try:
        _garantir_tabelas_em_producao()
        usuario = _obter_usuario_autenticado()
        mensagem = excluir_comentario_review(usuario, comentario_id)
        return _resposta_ok(mensagem, 200)
    except ErroServico as erro:
        return _resposta_erro(str(erro), erro.status_code, erro.erros)
    except Exception as erro:
        return _resposta_erro(f"Erro interno do servidor: {erro}", 500)


@app.route("/reviews/<int:review_id>/voto", methods=["POST"])
def rota_alternar_voto(review_id: int):
    try:
        _garantir_tabelas_em_producao()
        usuario = _obter_usuario_autenticado()
        resultado = alternar_voto_review(usuario, review_id)
        return _resposta_ok(resultado, 200)
    except ErroServico as erro:
        return _resposta_erro(str(erro), erro.status_code, erro.erros)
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
