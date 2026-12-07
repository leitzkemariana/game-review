"""Camada de serviços (autenticação, papéis, catálogo de jogos, dashboard e reviews)."""

from __future__ import annotations

import re
from typing import Any

from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from werkzeug.security import check_password_hash, generate_password_hash

from src.configuracoes import (
    Base,
    IntegrityError,
    SECRET_KEY,
    SQLAlchemyError,
    TOKEN_EXPIRACAO_SEGUNDOS,
    db_session,
    engine,
    inspect,
    joinedload,
    select,
    selectinload,
    text,
)
from src.modelos import TIPOS_USUARIO, Jogo, Review, Usuario

_NOME_REGEX = re.compile(r"^[A-Za-zÀ-ÖØ-öø-ÿ][A-Za-zÀ-ÖØ-öø-ÿ'\- ]*[A-Za-zÀ-ÖØ-öø-ÿ]$")
_USERNAME_REGEX = re.compile(r"^[a-z0-9](?:[a-z0-9._]{1,28}[a-z0-9])$")
_EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
_URL_REGEX = re.compile(r"^https?://[^\s]+$", re.IGNORECASE)
_TEM_MAIUSCULA = re.compile(r"[A-Z]")
_TEM_MINUSCULA = re.compile(r"[a-z]")
_TEM_NUMERO = re.compile(r"[0-9]")
_TEM_ESPECIAL = re.compile(r"[^A-Za-z0-9\s]")

PLATAFORMAS_VALIDAS = (
    "PC",
    "PS5",
    "PS4",
    "Xbox Series",
    "Nintendo Switch",
    "Mobile",
    "Multiplataforma",
    "Outro",
)

GENEROS_VALIDOS = (
    "RPG",
    "Ação",
    "Aventura",
    "FPS",
    "Indie",
    "Estratégia",
    "Esportes",
    "Terror",
    "Simulação",
    "Corrida",
    "Outro",
)

STATUS_VALIDOS = (
    "Finalizado",
    "Jogando",
    "Quero jogar",
    "Pausado",
)

_TOKEN_SALT = "gamereview-auth-token-v1"


class ErroServico(Exception):
    """Exceção base da camada de serviços."""

    status_code: int = 500

    def __init__(self, mensagem: str, erros: dict[str, str] | None = None) -> None:
        super().__init__(mensagem)
        self.erros = erros or {}


class ErroValidacao(ErroServico):
    """Erro de validação de dados (HTTP 400)."""

    status_code: int = 400


class ErroAutenticacao(ErroServico):
    """Credenciais inválidas ou sessão expirada (HTTP 401)."""

    status_code: int = 401


class ErroPermissao(ErroServico):
    """Usuário sem permissão para executar a ação (HTTP 403)."""

    status_code: int = 403


class RecursoNaoEncontrado(ErroServico):
    """Recurso solicitado não encontrado (HTTP 404)."""

    status_code: int = 404


class ErroConflito(ErroServico):
    """Conflito de unicidade (HTTP 409)."""

    status_code: int = 409


def _obter_serializer() -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(SECRET_KEY, salt=_TOKEN_SALT)


def gerar_token_acesso(usuario: Usuario) -> str:
    """Gera um token assinado com expiração para o usuário."""
    return _obter_serializer().dumps(
        {"sub": usuario.id, "email": usuario.email, "tipo": usuario.tipo}
    )


def validar_token_usuario(token: str) -> Usuario:
    """Valida o token Bearer e retorna o usuário autenticado."""
    if not token or not token.strip():
        raise ErroAutenticacao("Token de autenticação não informado.")

    try:
        payload = _obter_serializer().loads(
            token.strip(),
            max_age=TOKEN_EXPIRACAO_SEGUNDOS,
        )
    except SignatureExpired as erro:
        raise ErroAutenticacao("Sua sessão expirou. Faça login novamente.") from erro
    except BadSignature as erro:
        raise ErroAutenticacao("Token de autenticação inválido.") from erro

    usuario_id = payload.get("sub") if isinstance(payload, dict) else None
    if not isinstance(usuario_id, int):
        raise ErroAutenticacao("Token de autenticação inválido.")

    usuario = db_session.scalar(select(Usuario).where(Usuario.id == usuario_id))
    if usuario is None:
        raise ErroAutenticacao("Usuário não encontrado ou sessão inválida.")
    return usuario


# ---------------------------------------------------------------------------
# Banco de dados e sincronização segura de esquema
# ---------------------------------------------------------------------------


def _sincronizar_esquema_legado() -> None:
    """Atualiza tabelas legadas caso já existam antes da inclusão de papéis e catálogo de jogos."""
    insp = inspect(engine)
    tabelas = set(insp.get_table_names())

    with engine.begin() as conn:
        if "usuarios" in tabelas:
            colunas_usuarios = {c["name"] for c in insp.get_columns("usuarios")}
            if "tipo" not in colunas_usuarios:
                conn.execute(
                    text("ALTER TABLE usuarios ADD COLUMN tipo VARCHAR(20) NOT NULL DEFAULT 'usuario'")
                )

        if "reviews" in tabelas:
            colunas_reviews = {c["name"] for c in insp.get_columns("reviews")}
            if "jogo_id" not in colunas_reviews:
                conn.execute(text("DROP TABLE reviews"))


def criar_tabelas() -> str:
    """Cria (e sincroniza se necessário) as tabelas definidas nos modelos."""
    try:
        _sincronizar_esquema_legado()
        Base.metadata.create_all(bind=engine)
        return "Tabelas criadas com sucesso."
    except SQLAlchemyError as erro:
        raise ErroServico(f"Erro ao criar tabelas no banco de dados: {erro}") from erro


# ---------------------------------------------------------------------------
# Validações auxiliares
# ---------------------------------------------------------------------------


def _validar_nome(valor: Any) -> tuple[str | None, str | None]:
    if not isinstance(valor, str) or not valor.strip():
        return None, "Informe seu nome completo."
    nome = " ".join(valor.strip().split())
    if len(nome) < 2:
        return None, "O nome deve ter pelo menos 2 caracteres."
    if len(nome) > 120:
        return None, "O nome deve ter no máximo 120 caracteres."
    if not _NOME_REGEX.match(nome):
        return None, "Use apenas letras, espaços, hífen ou apóstrofo no nome."
    return nome, None


def _validar_username(valor: Any) -> tuple[str | None, str | None]:
    if not isinstance(valor, str) or not valor.strip():
        return None, "Escolha um nome de usuário."
    username = valor.strip().lower()
    if username.startswith("@"):
        username = username[1:]
    if len(username) < 3 or len(username) > 30:
        return None, "O nome de usuário deve ter entre 3 e 30 caracteres."
    if ".." in username or not _USERNAME_REGEX.match(username):
        return (
            None,
            "Use apenas letras minúsculas, números, ponto ou underline (sem espaços ou pontos seguidos).",
        )
    return username, None


def _validar_email(valor: Any) -> tuple[str | None, str | None]:
    if not isinstance(valor, str) or not valor.strip():
        return None, "Informe seu endereço de e-mail."
    email = valor.strip().lower()
    if len(email) > 255 or not _EMAIL_REGEX.match(email):
        return None, "Informe um endereço de e-mail válido."
    return email, None


def _validar_tipo_usuario(valor: Any) -> tuple[str | None, str | None]:
    if valor is None or valor == "":
        return "usuario", None
    if not isinstance(valor, str):
        return None, "Tipo de usuário inválido."
    tipo = valor.strip().lower()
    if tipo not in TIPOS_USUARIO:
        return (
            None,
            f"Tipo de usuário inválido. Escolha entre: {', '.join(TIPOS_USUARIO)}.",
        )
    return tipo, None


def _validar_senha_cadastro(valor: Any) -> tuple[str | None, str | None]:
    if not isinstance(valor, str) or not valor:
        return None, "Crie uma senha."
    if valor != valor.strip():
        return None, "A senha não pode começar nem terminar com espaços."
    if len(valor) < 8:
        return None, "A senha deve ter no mínimo 8 caracteres."
    if len(valor) > 128:
        return None, "A senha deve ter no máximo 128 caracteres."
    if not _TEM_MAIUSCULA.search(valor):
        return None, "A senha deve conter pelo menos uma letra maiúscula."
    if not _TEM_MINUSCULA.search(valor):
        return None, "A senha deve conter pelo menos uma letra minúscula."
    if not _TEM_NUMERO.search(valor):
        return None, "A senha deve conter pelo menos um número."
    if not _TEM_ESPECIAL.search(valor):
        return None, "A senha deve conter pelo menos um caractere especial (ex: !@#$%)."
    return valor, None


def _exigir_admin(usuario: Usuario) -> None:
    if usuario.tipo != "admin":
        raise ErroPermissao("Apenas administradores podem gerenciar o catálogo de jogos.")


def _exigir_avaliador(usuario: Usuario) -> None:
    if usuario.tipo not in ("usuario", "critica"):
        raise ErroPermissao(
            "Apenas usuários comuns e crítica especializada podem publicar reviews."
        )


# ---------------------------------------------------------------------------
# Autenticação (Registro e Login)
# ---------------------------------------------------------------------------


def registrar_usuario(dados: dict[str, Any]) -> dict[str, Any]:
    """Valida e registra um novo usuário (usuario, critica ou admin)."""
    if not isinstance(dados, dict):
        raise ErroValidacao("Os dados de cadastro devem ser um objeto JSON.")

    erros: dict[str, str] = {}

    nome, erro_nome = _validar_nome(dados.get("nome"))
    if erro_nome:
        erros["nome"] = erro_nome

    username, erro_username = _validar_username(dados.get("username"))
    if erro_username:
        erros["username"] = erro_username

    email, erro_email = _validar_email(dados.get("email"))
    if erro_email:
        erros["email"] = erro_email

    tipo, erro_tipo = _validar_tipo_usuario(dados.get("tipo"))
    if erro_tipo:
        erros["tipo"] = erro_tipo

    senha, erro_senha = _validar_senha_cadastro(dados.get("senha"))
    if erro_senha:
        erros["senha"] = erro_senha

    if "confirmar_senha" in dados:
        confirmar = dados.get("confirmar_senha")
        if not isinstance(confirmar, str) or confirmar != dados.get("senha"):
            erros["confirmar_senha"] = "As senhas não coincidem."

    if erros:
        primeira_msg = next(iter(erros.values()))
        raise ErroValidacao(primeira_msg, erros=erros)

    assert (
        nome is not None
        and username is not None
        and email is not None
        and tipo is not None
        and senha is not None
    )

    conflitos: dict[str, str] = {}
    if db_session.scalar(select(Usuario).where(Usuario.email == email)) is not None:
        conflitos["email"] = "Este e-mail já está em uso."
    if db_session.scalar(select(Usuario).where(Usuario.username == username)) is not None:
        conflitos["username"] = "Este nome de usuário já está em uso."

    if conflitos:
        primeira_msg = next(iter(conflitos.values()))
        raise ErroConflito(primeira_msg, erros=conflitos)

    usuario = Usuario(
        nome=nome,
        username=username,
        email=email,
        tipo=tipo,
        senha_hash=generate_password_hash(senha),
    )

    try:
        db_session.add(usuario)
        db_session.commit()
    except IntegrityError as erro:
        db_session.rollback()
        raise ErroConflito(
            "E-mail ou nome de usuário já cadastrado.",
            erros={"email": "Verifique se o e-mail ou usuário já está em uso."},
        ) from erro
    except SQLAlchemyError as erro:
        db_session.rollback()
        raise ErroServico(f"Erro ao cadastrar usuário: {erro}") from erro

    token = gerar_token_acesso(usuario)
    return {
        "token": token,
        "usuario": usuario.to_dict(),
    }


def autenticar_usuario(dados: dict[str, Any]) -> dict[str, Any]:
    """Autentica um usuário via e-mail ou nome de usuário e senha."""
    if not isinstance(dados, dict):
        raise ErroValidacao("Os dados de login devem ser um objeto JSON.")

    erros: dict[str, str] = {}
    identificador_bruto = dados.get("identificador")
    if identificador_bruto is None:
        identificador_bruto = dados.get("email")

    if not isinstance(identificador_bruto, str) or not identificador_bruto.strip():
        erros["identificador"] = "Informe seu e-mail ou nome de usuário."

    senha = dados.get("senha")
    if not isinstance(senha, str) or not senha:
        erros["senha"] = "Informe sua senha."

    if erros:
        primeira_msg = next(iter(erros.values()))
        raise ErroValidacao(primeira_msg, erros=erros)

    assert isinstance(identificador_bruto, str) and isinstance(senha, str)
    identificador = identificador_bruto.strip().lower()

    if "@" in identificador and not identificador.startswith("@"):
        stmt = select(Usuario).where(Usuario.email == identificador)
    else:
        username_limpo = identificador[1:] if identificador.startswith("@") else identificador
        stmt = select(Usuario).where(Usuario.username == username_limpo)

    usuario = db_session.scalar(stmt)
    if usuario is None or not check_password_hash(usuario.senha_hash, senha):
        raise ErroAutenticacao("E-mail/usuário ou senha incorretos.")

    token = gerar_token_acesso(usuario)
    return {
        "token": token,
        "usuario": usuario.to_dict(),
    }


# ---------------------------------------------------------------------------
# Catálogo de Jogos (somente Admin cria/edita/exclui; todos consultam)
# ---------------------------------------------------------------------------


def _validar_dados_jogo(dados: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(dados, dict):
        raise ErroValidacao("Os dados do jogo devem ser um objeto JSON.")

    erros: dict[str, str] = {}

    titulo = dados.get("titulo")
    if not isinstance(titulo, str) or len(titulo.strip()) < 2 or len(titulo.strip()) > 160:
        erros["titulo"] = "Informe o título do jogo (entre 2 e 160 caracteres)."

    desenvolvedora = dados.get("desenvolvedora")
    if (
        not isinstance(desenvolvedora, str)
        or len(desenvolvedora.strip()) < 2
        or len(desenvolvedora.strip()) > 120
    ):
        erros["desenvolvedora"] = "Informe a desenvolvedora (entre 2 e 120 caracteres)."

    ano_bruto = dados.get("ano_lancamento")
    ano: int | None = None
    if isinstance(ano_bruto, bool) or ano_bruto is None or ano_bruto == "":
        erros["ano_lancamento"] = "Informe o ano de lançamento."
    else:
        try:
            ano = int(ano_bruto)
            if ano < 1970 or ano > 2035:
                erros["ano_lancamento"] = "Informe um ano válido entre 1970 e 2035."
        except (TypeError, ValueError):
            erros["ano_lancamento"] = "O ano de lançamento deve ser um número inteiro."

    plataforma = dados.get("plataforma")
    if not isinstance(plataforma, str) or plataforma.strip() not in PLATAFORMAS_VALIDAS:
        erros["plataforma"] = f"Selecione uma plataforma válida: {', '.join(PLATAFORMAS_VALIDAS)}."

    genero = dados.get("genero")
    if not isinstance(genero, str) or genero.strip() not in GENEROS_VALIDOS:
        erros["genero"] = f"Selecione um gênero válido: {', '.join(GENEROS_VALIDOS)}."

    sinopse = dados.get("sinopse")
    if not isinstance(sinopse, str) or len(sinopse.strip()) < 10 or len(sinopse.strip()) > 2000:
        erros["sinopse"] = "Escreva uma sinopse entre 10 e 2000 caracteres."

    capa_bruta = dados.get("capa_url")
    capa_url: str | None = None
    if capa_bruta is not None and str(capa_bruta).strip():
        capa_str = str(capa_bruta).strip()
        if len(capa_str) > 500 or not _URL_REGEX.match(capa_str):
            erros["capa_url"] = "Informe uma URL válida começando com http:// ou https://."
        else:
            capa_url = capa_str

    if erros:
        raise ErroValidacao(next(iter(erros.values())), erros=erros)

    assert (
        isinstance(titulo, str)
        and isinstance(desenvolvedora, str)
        and ano is not None
        and isinstance(plataforma, str)
        and isinstance(genero, str)
        and isinstance(sinopse, str)
    )

    return {
        "titulo": titulo.strip(),
        "desenvolvedora": desenvolvedora.strip(),
        "ano_lancamento": ano,
        "plataforma": plataforma.strip(),
        "genero": genero.strip(),
        "sinopse": sinopse.strip(),
        "capa_url": capa_url,
    }


def _consulta_jogos_com_reviews():
    return (
        select(Jogo)
        .options(selectinload(Jogo.reviews).joinedload(Review.usuario))
        .order_by(Jogo.criado_em.desc(), Jogo.id.desc())
    )


def listar_jogos(
    usuario_atual: Usuario | None = None,
    busca: str | None = None,
    genero: str | None = None,
    plataforma: str | None = None,
) -> list[dict[str, Any]]:
    """Retorna todos os jogos publicados com suas notas médias."""
    jogos = list(db_session.scalars(_consulta_jogos_com_reviews()).all())

    if genero and genero.strip() and genero.strip().lower() != "todos":
        g_norm = genero.strip().lower()
        jogos = [j for j in jogos if j.genero.lower() == g_norm]

    if plataforma and plataforma.strip() and plataforma.strip().lower() != "todas":
        p_norm = plataforma.strip().lower()
        jogos = [j for j in jogos if j.plataforma.lower() == p_norm]

    if busca and busca.strip():
        termo = busca.strip().lower()
        jogos = [
            j
            for j in jogos
            if termo in j.titulo.lower()
            or termo in j.desenvolvedora.lower()
            or termo in j.genero.lower()
            or termo in j.plataforma.lower()
            or termo in j.sinopse.lower()
        ]

    usuario_id = usuario_atual.id if usuario_atual else None
    return [j.to_dict(incluir_reviews=False, usuario_atual_id=usuario_id) for j in jogos]


def buscar_jogo(jogo_id: int, usuario_atual: Usuario | None = None) -> dict[str, Any]:
    """Busca detalhes de um jogo publicado incluindo todas as suas reviews."""
    stmt = (
        select(Jogo)
        .options(selectinload(Jogo.reviews).joinedload(Review.usuario))
        .where(Jogo.id == jogo_id)
    )
    jogo = db_session.scalar(stmt)
    if jogo is None:
        raise RecursoNaoEncontrado(f"Jogo com id {jogo_id} não encontrado.")

    usuario_id = usuario_atual.id if usuario_atual else None
    return jogo.to_dict(incluir_reviews=True, usuario_atual_id=usuario_id)


def criar_jogo(admin: Usuario, dados: dict[str, Any]) -> dict[str, Any]:
    """Cadastra um novo jogo no catálogo (restrito ao admin)."""
    _exigir_admin(admin)
    validos = _validar_dados_jogo(dados)

    existente = db_session.scalar(
        select(Jogo).where(Jogo.titulo.ilike(validos["titulo"]))
    )
    if existente is not None:
        raise ErroConflito(
            "Já existe um jogo cadastrado com este título.",
            erros={"titulo": "Já existe um jogo cadastrado com este título."},
        )

    jogo = Jogo(**validos, admin_id=admin.id)
    try:
        db_session.add(jogo)
        db_session.commit()
    except IntegrityError as erro:
        db_session.rollback()
        raise ErroConflito(
            "Já existe um jogo cadastrado com este título.",
            erros={"titulo": "Já existe um jogo cadastrado com este título."},
        ) from erro
    except SQLAlchemyError as erro:
        db_session.rollback()
        raise ErroServico(f"Erro ao cadastrar jogo: {erro}") from erro

    return buscar_jogo(jogo.id, usuario_atual=admin)


def atualizar_jogo(admin: Usuario, jogo_id: int, dados: dict[str, Any]) -> dict[str, Any]:
    """Atualiza os dados de um jogo existente (restrito ao admin)."""
    _exigir_admin(admin)

    jogo = db_session.scalar(select(Jogo).where(Jogo.id == jogo_id))
    if jogo is None:
        raise RecursoNaoEncontrado(f"Jogo com id {jogo_id} não encontrado.")

    validos = _validar_dados_jogo(dados)

    existente = db_session.scalar(
        select(Jogo).where(Jogo.titulo.ilike(validos["titulo"]), Jogo.id != jogo_id)
    )
    if existente is not None:
        raise ErroConflito(
            "Já existe outro jogo cadastrado com este título.",
            erros={"titulo": "Já existe outro jogo cadastrado com este título."},
        )

    for campo, valor in validos.items():
        setattr(jogo, campo, valor)

    try:
        db_session.commit()
    except SQLAlchemyError as erro:
        db_session.rollback()
        raise ErroServico(f"Erro ao atualizar jogo: {erro}") from erro

    return buscar_jogo(jogo.id, usuario_atual=admin)


def excluir_jogo(admin: Usuario, jogo_id: int) -> str:
    """Exclui um jogo e todas as suas reviews (restrito ao admin)."""
    _exigir_admin(admin)

    jogo = db_session.scalar(select(Jogo).where(Jogo.id == jogo_id))
    if jogo is None:
        raise RecursoNaoEncontrado(f"Jogo com id {jogo_id} não encontrado.")

    titulo = jogo.titulo
    try:
        db_session.delete(jogo)
        db_session.commit()
    except SQLAlchemyError as erro:
        db_session.rollback()
        raise ErroServico(f"Erro ao excluir jogo: {erro}") from erro

    return f"Jogo '{titulo}' excluído com sucesso."


# ---------------------------------------------------------------------------
# Reviews e Dashboard
# ---------------------------------------------------------------------------


def obter_dashboard(usuario: Usuario) -> dict[str, Any]:
    """Retorna catálogo de jogos, métricas consolidadas e reviews para o dashboard."""
    jogos = list(db_session.scalars(_consulta_jogos_com_reviews()).all())

    stmt_reviews = (
        select(Review)
        .options(joinedload(Review.usuario), joinedload(Review.jogo))
        .order_by(Review.criado_em.desc(), Review.id.desc())
    )
    todas_reviews = list(db_session.scalars(stmt_reviews).all())

    minhas_reviews = [r for r in todas_reviews if r.usuario_id == usuario.id]
    reviews_critica = [
        r for r in todas_reviews if r.usuario is not None and r.usuario.tipo == "critica"
    ]
    reviews_usuarios = [
        r for r in todas_reviews if r.usuario is not None and r.usuario.tipo == "usuario"
    ]

    total_minhas = len(minhas_reviews)
    minha_media = (
        round(sum(r.nota for r in minhas_reviews) / total_minhas, 1)
        if total_minhas > 0
        else 0.0
    )
    media_geral = (
        round(sum(r.nota for r in todas_reviews) / len(todas_reviews), 1)
        if todas_reviews
        else 0.0
    )

    return {
        "usuario": usuario.to_dict(),
        "estatisticas": {
            "total_jogos": len(jogos),
            "total_reviews_geral": len(todas_reviews),
            "media_geral_jogos": media_geral,
            "minhas_reviews_total": total_minhas,
            "minha_media_notas": minha_media,
            "total_reviews_critica": len(reviews_critica),
            "total_reviews_usuarios": len(reviews_usuarios),
        },
        "jogos": [
            j.to_dict(incluir_reviews=False, usuario_atual_id=usuario.id)
            for j in jogos
        ],
        "minhas_reviews": [r.to_dict() for r in minhas_reviews],
        "reviews_recentes": [r.to_dict() for r in todas_reviews[:30]],
    }


def listar_reviews(
    jogo_id: int | None = None,
    usuario_id: int | None = None,
    tipo_autor: str | None = None,
    busca: str | None = None,
) -> list[dict[str, Any]]:
    """Lista reviews com filtros opcionais por jogo, autor, tipo de autor e busca."""
    stmt = (
        select(Review)
        .options(joinedload(Review.usuario), joinedload(Review.jogo))
        .order_by(Review.criado_em.desc(), Review.id.desc())
    )
    if jogo_id is not None:
        stmt = stmt.where(Review.jogo_id == jogo_id)
    if usuario_id is not None:
        stmt = stmt.where(Review.usuario_id == usuario_id)

    reviews = list(db_session.scalars(stmt).all())

    if tipo_autor and tipo_autor.strip().lower() in ("critica", "usuario"):
        alvo = tipo_autor.strip().lower()
        reviews = [r for r in reviews if r.usuario and r.usuario.tipo == alvo]

    if busca and busca.strip():
        termo = busca.strip().lower()
        reviews = [
            r
            for r in reviews
            if (r.jogo and termo in r.jogo.titulo.lower())
            or termo in r.resumo.lower()
            or termo in r.comentario.lower()
        ]

    return [r.to_dict() for r in reviews]


def criar_review(usuario: Usuario, dados: dict[str, Any]) -> dict[str, Any]:
    """Cria uma nova review vinculada a um jogo publicado (somente usuario e critica)."""
    _exigir_avaliador(usuario)

    if not isinstance(dados, dict):
        raise ErroValidacao("Os dados da review devem ser um objeto JSON.")

    erros: dict[str, str] = {}

    jogo_id_bruto = dados.get("jogo_id")
    jogo_id: int | None = None
    if isinstance(jogo_id_bruto, bool) or jogo_id_bruto is None or jogo_id_bruto == "":
        erros["jogo_id"] = "Selecione um jogo publicado para avaliar."
    else:
        try:
            jogo_id = int(jogo_id_bruto)
            if jogo_id <= 0:
                erros["jogo_id"] = "Selecione um jogo válido."
        except (TypeError, ValueError):
            erros["jogo_id"] = "Identificador do jogo inválido."

    status = dados.get("status", "Finalizado")
    if not isinstance(status, str) or status.strip() not in STATUS_VALIDOS:
        erros["status"] = f"Selecione um status válido: {', '.join(STATUS_VALIDOS)}."

    nota_bruta = dados.get("nota")
    nota: float | None = None
    if isinstance(nota_bruta, bool) or nota_bruta is None or nota_bruta == "":
        erros["nota"] = "Informe uma nota entre 0 e 10."
    else:
        try:
            nota = float(nota_bruta)
            if nota < 0 or nota > 10:
                erros["nota"] = "A nota deve estar entre 0 e 10."
        except (TypeError, ValueError):
            erros["nota"] = "A nota deve ser um número válido entre 0 e 10."

    resumo = dados.get("resumo")
    if not isinstance(resumo, str) or len(resumo.strip()) < 5 or len(resumo.strip()) > 240:
        erros["resumo"] = "Escreva um resumo entre 5 e 240 caracteres."

    comentario = dados.get("comentario")
    if not isinstance(comentario, str) or len(comentario.strip()) < 10 or len(comentario.strip()) > 3000:
        erros["comentario"] = "Escreva sua análise com pelo menos 10 caracteres."

    if erros:
        raise ErroValidacao(next(iter(erros.values())), erros=erros)

    assert (
        jogo_id is not None
        and isinstance(status, str)
        and nota is not None
        and isinstance(resumo, str)
        and isinstance(comentario, str)
    )

    jogo = db_session.scalar(select(Jogo).where(Jogo.id == jogo_id))
    if jogo is None:
        raise RecursoNaoEncontrado("Jogo não encontrado no catálogo.")

    ja_avaliou = db_session.scalar(
        select(Review).where(Review.jogo_id == jogo_id, Review.usuario_id == usuario.id)
    )
    if ja_avaliou is not None:
        raise ErroConflito(
            "Você já publicou uma review para este jogo.",
            erros={"jogo_id": "Você já publicou uma review para este jogo."},
        )

    review = Review(
        jogo_id=jogo.id,
        usuario_id=usuario.id,
        nota=round(nota, 1),
        status=status.strip(),
        resumo=resumo.strip(),
        comentario=comentario.strip(),
    )

    try:
        db_session.add(review)
        db_session.commit()
    except IntegrityError as erro:
        db_session.rollback()
        raise ErroConflito(
            "Você já publicou uma review para este jogo.",
            erros={"jogo_id": "Você já publicou uma review para este jogo."},
        ) from erro
    except SQLAlchemyError as erro:
        db_session.rollback()
        raise ErroServico(f"Erro ao salvar review: {erro}") from erro

    criada = db_session.scalar(
        select(Review)
        .options(joinedload(Review.usuario), joinedload(Review.jogo))
        .where(Review.id == review.id)
    )
    assert criada is not None
    return criada.to_dict()


def excluir_review(usuario: Usuario, review_id: int) -> str:
    """Exclui uma review (permitido ao autor ou a um administrador)."""
    review = db_session.scalar(
        select(Review).options(joinedload(Review.jogo)).where(Review.id == review_id)
    )
    if review is None:
        raise RecursoNaoEncontrado(f"Review com id {review_id} não encontrada.")
    if review.usuario_id != usuario.id and usuario.tipo != "admin":
        raise ErroPermissao("Você só pode excluir suas próprias reviews.")

    titulo_jogo = review.jogo.titulo if review.jogo else "o jogo"
    try:
        db_session.delete(review)
        db_session.commit()
    except SQLAlchemyError as erro:
        db_session.rollback()
        raise ErroServico(f"Erro ao excluir review: {erro}") from erro

    return f"Review de '{titulo_jogo}' excluída com sucesso."
