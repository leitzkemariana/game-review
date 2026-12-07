"""Camada de serviços (8 entidades: Usuario, Desenvolvedora, Genero, Plataforma, Jogo, Review, ComentarioReview, VotoReview)."""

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
from src.modelos import (
    TIPOS_USUARIO,
    ComentarioReview,
    Desenvolvedora,
    Genero,
    Jogo,
    Plataforma,
    Review,
    Usuario,
    VotoReview,
)

_NOME_REGEX = re.compile(r"^[A-Za-zÀ-ÖØ-öø-ÿ][A-Za-zÀ-ÖØ-öø-ÿ'\- ]*[A-Za-zÀ-ÖØ-öø-ÿ]$")
_USERNAME_REGEX = re.compile(r"^[a-z0-9](?:[a-z0-9._]{1,28}[a-z0-9])$")
_EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
_URL_REGEX = re.compile(r"^https?://[^\s]+$", re.IGNORECASE)
_TEM_MAIUSCULA = re.compile(r"[A-Z]")
_TEM_MINUSCULA = re.compile(r"[a-z]")
_TEM_NUMERO = re.compile(r"[0-9]")
_TEM_ESPECIAL = re.compile(r"[^A-Za-z0-9\s]")

GENEROS_PADRAO: tuple[tuple[str, str], ...] = (
    ("RPG", "Jogos de interpretação de papéis com progressão e narrativa."),
    ("Ação", "Combate dinâmico, reflexos rápidos e ritmo intenso."),
    ("Aventura", "Exploração, narrativa e resolução de desafios."),
    ("FPS", "Jogos de tiro em primeira pessoa."),
    ("Indie", "Produções independentes com foco autoral."),
    ("Estratégia", "Planejamento tático e gestão de recursos."),
    ("Esportes", "Simulação e competição esportiva."),
    ("Terror", "Atmosfera tensa, suspense e sobrevivência."),
    ("Simulação", "Experiências inspiradas em sistemas do mundo real."),
    ("Corrida", "Competições de velocidade e pilotagem."),
    ("Outro", "Outros gêneros e categorias híbridas."),
)

PLATAFORMAS_PADRAO: tuple[tuple[str, str], ...] = (
    ("PC", "Computadores (Windows / Linux / macOS)"),
    ("PS5", "Sony Interactive Entertainment"),
    ("PS4", "Sony Interactive Entertainment"),
    ("Xbox Series", "Microsoft"),
    ("Nintendo Switch", "Nintendo"),
    ("Mobile", "Android / iOS"),
    ("Outro", "Outras plataformas"),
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
# Banco de dados, migração segura de esquema legado e seed inicial
# ---------------------------------------------------------------------------


def garantir_dados_iniciais() -> None:
    """Popula gêneros e plataformas padrão de forma idempotente."""
    generos_existentes = {
        g.nome.lower() for g in db_session.scalars(select(Genero)).all()
    }
    for nome, descricao in GENEROS_PADRAO:
        if nome.lower() not in generos_existentes:
            db_session.add(Genero(nome=nome, descricao=descricao))

    plataformas_existentes = {
        p.nome.lower() for p in db_session.scalars(select(Plataforma)).all()
    }
    for nome, fabricante in PLATAFORMAS_PADRAO:
        if nome.lower() not in plataformas_existentes:
            db_session.add(Plataforma(nome=nome, fabricante=fabricante))

    db_session.commit()


def _sincronizar_esquema_legado() -> None:
    """Migra tabelas legadas (se existirem) preservando dados já cadastrados."""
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

    # Garante tabelas auxiliares antes de migrar jogos legados
    Base.metadata.create_all(
        bind=engine,
        tables=[
            Desenvolvedora.__table__,
            Genero.__table__,
            Plataforma.__table__,
        ],
    )

    insp = inspect(engine)
    tabelas = set(insp.get_table_names())
    if "jogos" in tabelas:
        colunas_jogos = {c["name"] for c in insp.get_columns("jogos")}
        if "desenvolvedora_id" not in colunas_jogos:
            # Migra dados de jogos do esquema anterior (colunas texto -> FKs e N:N)
            garantir_dados_iniciais()
            with engine.begin() as conn:
                conn.execute(text("ALTER TABLE jogos ADD COLUMN desenvolvedora_id INT NULL"))
                rows = conn.execute(
                    text("SELECT id, desenvolvedora, plataforma, genero FROM jogos")
                ).mappings().all()

            Base.metadata.create_all(bind=engine)

            for row in rows:
                dev_nome = (row["desenvolvedora"] or "Estúdio Independente").strip()
                dev = db_session.scalar(
                    select(Desenvolvedora).where(Desenvolvedora.nome.ilike(dev_nome))
                )
                if dev is None:
                    dev = Desenvolvedora(nome=dev_nome)
                    db_session.add(dev)
                    db_session.flush()

                with engine.begin() as conn:
                    conn.execute(
                        text("UPDATE jogos SET desenvolvedora_id = :dev_id WHERE id = :jogo_id"),
                        {"dev_id": dev.id, "jogo_id": row["id"]},
                    )

                gen_nome = (row["genero"] or "Outro").strip()
                gen = db_session.scalar(select(Genero).where(Genero.nome.ilike(gen_nome)))
                if gen is None:
                    gen = Genero(nome=gen_nome)
                    db_session.add(gen)
                    db_session.flush()

                plat_nome = (row["plataforma"] or "PC").strip()
                if plat_nome.lower() == "multiplataforma":
                    plats = list(
                        db_session.scalars(
                            select(Plataforma).where(
                                Plataforma.nome.in_(["PC", "PS5", "Xbox Series"])
                            )
                        ).all()
                    )
                else:
                    plat = db_session.scalar(
                        select(Plataforma).where(Plataforma.nome.ilike(plat_nome))
                    )
                    if plat is None:
                        plat = Plataforma(nome=plat_nome)
                        db_session.add(plat)
                        db_session.flush()
                    plats = [plat]

                db_session.commit()

                with engine.begin() as conn:
                    if engine.dialect.name == "postgresql":
                        conn.execute(
                            text(
                                "INSERT INTO jogo_generos (jogo_id, genero_id) VALUES (:j, :g) "
                                "ON CONFLICT DO NOTHING"
                            ),
                            {"j": row["id"], "g": gen.id},
                        )
                        for p in plats:
                            conn.execute(
                                text(
                                    "INSERT INTO jogo_plataformas (jogo_id, plataforma_id) "
                                    "VALUES (:j, :p) ON CONFLICT DO NOTHING"
                                ),
                                {"j": row["id"], "p": p.id},
                            )
                    else:
                        conn.execute(
                            text(
                                "INSERT OR IGNORE INTO jogo_generos (jogo_id, genero_id) VALUES (:j, :g)"
                            ),
                            {"j": row["id"], "g": gen.id},
                        )
                        for p in plats:
                            conn.execute(
                                text(
                                    "INSERT OR IGNORE INTO jogo_plataformas (jogo_id, plataforma_id) VALUES (:j, :p)"
                                ),
                                {"j": row["id"], "p": p.id},
                            )

            with engine.begin() as conn:
                if engine.dialect.name == "postgresql":
                    conn.execute(
                        text("ALTER TABLE jogos ALTER COLUMN desenvolvedora_id SET NOT NULL")
                    )
                    conn.execute(
                        text(
                            "ALTER TABLE jogos ADD CONSTRAINT fk_jogos_desenvolvedora "
                            "FOREIGN KEY (desenvolvedora_id) REFERENCES desenvolvedoras(id)"
                        )
                    )
                    for col_antiga in ("desenvolvedora", "plataforma", "genero"):
                        if col_antiga in colunas_jogos:
                            conn.execute(text(f"ALTER TABLE jogos DROP COLUMN {col_antiga}"))


def criar_tabelas() -> str:
    """Cria (e sincroniza se necessário) todas as 8 entidades e tabelas N:N."""
    try:
        _sincronizar_esquema_legado()
        Base.metadata.create_all(bind=engine)
        garantir_dados_iniciais()
        return "Tabelas criadas com sucesso."
    except SQLAlchemyError as erro:
        db_session.rollback()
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
            "Use apenas letras minúsculas, números, ponto ou underline (sem pontos seguidos).",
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
        raise ErroPermissao("Apenas administradores podem gerenciar o catálogo.")


def _exigir_avaliador(usuario: Usuario) -> None:
    if usuario.tipo not in ("usuario", "critica"):
        raise ErroPermissao(
            "Apenas usuários comuns e crítica especializada podem publicar reviews."
        )


# ---------------------------------------------------------------------------
# 1. Autenticação (Usuario)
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
        raise ErroValidacao(next(iter(erros.values())), erros=erros)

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
        raise ErroConflito(next(iter(conflitos.values())), erros=conflitos)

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
    return {"token": token, "usuario": usuario.to_dict()}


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
        raise ErroValidacao(next(iter(erros.values())), erros=erros)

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
    return {"token": token, "usuario": usuario.to_dict()}


# ---------------------------------------------------------------------------
# 2. Desenvolvedora, 3. Genero e 4. Plataforma
# ---------------------------------------------------------------------------


def listar_desenvolvedoras() -> list[dict[str, Any]]:
    devs = db_session.scalars(select(Desenvolvedora).order_by(Desenvolvedora.nome)).all()
    return [d.to_dict() for d in devs]


def criar_desenvolvedora(admin: Usuario, dados: dict[str, Any]) -> dict[str, Any]:
    _exigir_admin(admin)
    if not isinstance(dados, dict):
        raise ErroValidacao("Os dados da desenvolvedora devem ser um objeto JSON.")

    erros: dict[str, str] = {}
    nome = dados.get("nome")
    if not isinstance(nome, str) or len(nome.strip()) < 2 or len(nome.strip()) > 120:
        erros["nome"] = "Informe o nome da desenvolvedora (2 a 120 caracteres)."

    pais = dados.get("pais")
    pais_limpo: str | None = None
    if pais is not None and str(pais).strip():
        pais_limpo = str(pais).strip()
        if len(pais_limpo) > 80:
            erros["pais"] = "O país deve ter no máximo 80 caracteres."

    site = dados.get("site_url")
    site_limpo: str | None = None
    if site is not None and str(site).strip():
        site_limpo = str(site).strip()
        if len(site_limpo) > 255 or not _URL_REGEX.match(site_limpo):
            erros["site_url"] = "Informe uma URL válida começando com http:// ou https://."

    if erros:
        raise ErroValidacao(next(iter(erros.values())), erros=erros)

    assert isinstance(nome, str)
    nome_limpo = nome.strip()
    if db_session.scalar(select(Desenvolvedora).where(Desenvolvedora.nome.ilike(nome_limpo))):
        raise ErroConflito(
            "Já existe uma desenvolvedora com este nome.",
            erros={"nome": "Já existe uma desenvolvedora com este nome."},
        )

    dev = Desenvolvedora(nome=nome_limpo, pais=pais_limpo, site_url=site_limpo)
    try:
        db_session.add(dev)
        db_session.commit()
    except SQLAlchemyError as erro:
        db_session.rollback()
        raise ErroServico(f"Erro ao cadastrar desenvolvedora: {erro}") from erro
    return dev.to_dict()


def listar_generos() -> list[dict[str, Any]]:
    garantir_dados_iniciais()
    generos = db_session.scalars(select(Genero).order_by(Genero.nome)).all()
    return [g.to_dict() for g in generos]


def criar_genero(admin: Usuario, dados: dict[str, Any]) -> dict[str, Any]:
    _exigir_admin(admin)
    if not isinstance(dados, dict):
        raise ErroValidacao("Os dados do gênero devem ser um objeto JSON.")

    nome = dados.get("nome")
    if not isinstance(nome, str) or len(nome.strip()) < 2 or len(nome.strip()) > 60:
        raise ErroValidacao(
            "Informe o nome do gênero (2 a 60 caracteres).",
            erros={"nome": "Informe o nome do gênero (2 a 60 caracteres)."},
        )

    nome_limpo = nome.strip()
    if db_session.scalar(select(Genero).where(Genero.nome.ilike(nome_limpo))):
        raise ErroConflito(
            "Já existe um gênero com este nome.",
            erros={"nome": "Já existe um gênero com este nome."},
        )

    descricao = dados.get("descricao")
    desc_limpa = str(descricao).strip()[:240] if descricao and str(descricao).strip() else None

    genero = Genero(nome=nome_limpo, descricao=desc_limpa)
    try:
        db_session.add(genero)
        db_session.commit()
    except SQLAlchemyError as erro:
        db_session.rollback()
        raise ErroServico(f"Erro ao cadastrar gênero: {erro}") from erro
    return genero.to_dict()


def listar_plataformas() -> list[dict[str, Any]]:
    garantir_dados_iniciais()
    plataformas = db_session.scalars(select(Plataforma).order_by(Plataforma.nome)).all()
    return [p.to_dict() for p in plataformas]


def criar_plataforma(admin: Usuario, dados: dict[str, Any]) -> dict[str, Any]:
    _exigir_admin(admin)
    if not isinstance(dados, dict):
        raise ErroValidacao("Os dados da plataforma devem ser um objeto JSON.")

    nome = dados.get("nome")
    if not isinstance(nome, str) or len(nome.strip()) < 2 or len(nome.strip()) > 60:
        raise ErroValidacao(
            "Informe o nome da plataforma (2 a 60 caracteres).",
            erros={"nome": "Informe o nome da plataforma (2 a 60 caracteres)."},
        )

    nome_limpo = nome.strip()
    if db_session.scalar(select(Plataforma).where(Plataforma.nome.ilike(nome_limpo))):
        raise ErroConflito(
            "Já existe uma plataforma com este nome.",
            erros={"nome": "Já existe uma plataforma com este nome."},
        )

    fabricante = dados.get("fabricante")
    fab_limpo = str(fabricante).strip()[:80] if fabricante and str(fabricante).strip() else None

    plataforma = Plataforma(nome=nome_limpo, fabricante=fab_limpo)
    try:
        db_session.add(plataforma)
        db_session.commit()
    except SQLAlchemyError as erro:
        db_session.rollback()
        raise ErroServico(f"Erro ao cadastrar plataforma: {erro}") from erro
    return plataforma.to_dict()


# ---------------------------------------------------------------------------
# 5. Jogo (somente Admin cria/edita/exclui; todos consultam)
# ---------------------------------------------------------------------------


def _resolver_desenvolvedora(dados: dict[str, Any], erros: dict[str, str]) -> Desenvolvedora | None:
    dev_id_bruto = dados.get("desenvolvedora_id")
    if dev_id_bruto is not None and dev_id_bruto != "":
        try:
            dev_id = int(dev_id_bruto)
        except (TypeError, ValueError):
            erros["desenvolvedora"] = "Desenvolvedora selecionada é inválida."
            return None
        dev = db_session.scalar(select(Desenvolvedora).where(Desenvolvedora.id == dev_id))
        if dev is None:
            erros["desenvolvedora"] = "Desenvolvedora não encontrada."
            return None
        return dev

    dev_nome = dados.get("desenvolvedora")
    if not isinstance(dev_nome, str) or len(dev_nome.strip()) < 2 or len(dev_nome.strip()) > 120:
        erros["desenvolvedora"] = "Informe a desenvolvedora (entre 2 e 120 caracteres)."
        return None

    nome_limpo = dev_nome.strip()
    existente = db_session.scalar(
        select(Desenvolvedora).where(Desenvolvedora.nome.ilike(nome_limpo))
    )
    if existente is not None:
        return existente

    pais = dados.get("desenvolvedora_pais")
    pais_limpo = str(pais).strip()[:80] if pais and str(pais).strip() else None
    nova = Desenvolvedora(nome=nome_limpo, pais=pais_limpo)
    db_session.add(nova)
    db_session.flush()
    return nova


def _resolver_generos(dados: dict[str, Any], erros: dict[str, str]) -> list[Genero]:
    garantir_dados_iniciais()
    ids_brutos = dados.get("genero_ids")
    if isinstance(ids_brutos, list) and ids_brutos:
        try:
            ids = [int(x) for x in ids_brutos]
        except (TypeError, ValueError):
            erros["generos"] = "Lista de gêneros inválida."
            return []
        encontrados = list(db_session.scalars(select(Genero).where(Genero.id.in_(ids))).all())
        if len(encontrados) != len(set(ids)):
            erros["generos"] = "Um ou mais gêneros selecionados não existem."
            return []
        return encontrados

    nomes = dados.get("generos")
    if isinstance(nomes, list) and nomes:
        resultado: list[Genero] = []
        for item in nomes:
            if not isinstance(item, str) or not item.strip():
                continue
            g = db_session.scalar(select(Genero).where(Genero.nome.ilike(item.strip())))
            if g is not None and g not in resultado:
                resultado.append(g)
        if not resultado:
            erros["generos"] = "Selecione pelo menos um gênero válido."
        return resultado

    unico = dados.get("genero")
    if isinstance(unico, str) and unico.strip():
        g = db_session.scalar(select(Genero).where(Genero.nome.ilike(unico.strip())))
        if g is not None:
            return [g]

    erros["generos"] = "Selecione pelo menos um gênero para o jogo."
    return []


def _resolver_plataformas(dados: dict[str, Any], erros: dict[str, str]) -> list[Plataforma]:
    garantir_dados_iniciais()
    ids_brutos = dados.get("plataforma_ids")
    if isinstance(ids_brutos, list) and ids_brutos:
        try:
            ids = [int(x) for x in ids_brutos]
        except (TypeError, ValueError):
            erros["plataformas"] = "Lista de plataformas inválida."
            return []
        encontradas = list(
            db_session.scalars(select(Plataforma).where(Plataforma.id.in_(ids))).all()
        )
        if len(encontradas) != len(set(ids)):
            erros["plataformas"] = "Uma ou mais plataformas selecionadas não existem."
            return []
        return encontradas

    nomes = dados.get("plataformas")
    if isinstance(nomes, list) and nomes:
        resultado: list[Plataforma] = []
        for item in nomes:
            if not isinstance(item, str) or not item.strip():
                continue
            p = db_session.scalar(select(Plataforma).where(Plataforma.nome.ilike(item.strip())))
            if p is not None and p not in resultado:
                resultado.append(p)
        if not resultado:
            erros["plataformas"] = "Selecione pelo menos uma plataforma válida."
        return resultado

    unica = dados.get("plataforma")
    if isinstance(unica, str) and unica.strip():
        p = db_session.scalar(select(Plataforma).where(Plataforma.nome.ilike(unica.strip())))
        if p is not None:
            return [p]

    erros["plataformas"] = "Selecione pelo menos uma plataforma para o jogo."
    return []


def _validar_dados_jogo(dados: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(dados, dict):
        raise ErroValidacao("Os dados do jogo devem ser um objeto JSON.")

    erros: dict[str, str] = {}

    titulo = dados.get("titulo")
    if not isinstance(titulo, str) or len(titulo.strip()) < 2 or len(titulo.strip()) > 160:
        erros["titulo"] = "Informe o título do jogo (entre 2 e 160 caracteres)."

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

    generos = _resolver_generos(dados, erros)
    plataformas = _resolver_plataformas(dados, erros)
    desenvolvedora = _resolver_desenvolvedora(dados, erros) if not erros else None
    if desenvolvedora is None and "desenvolvedora" not in erros:
        # Ainda valida o campo desenvolvedora para retornar todos os erros de uma vez
        dev_nome = dados.get("desenvolvedora")
        dev_id = dados.get("desenvolvedora_id")
        if not dev_id and (
            not isinstance(dev_nome, str) or len(dev_nome.strip()) < 2 or len(dev_nome.strip()) > 120
        ):
            erros["desenvolvedora"] = "Informe a desenvolvedora (entre 2 e 120 caracteres)."

    if erros:
        db_session.rollback()
        raise ErroValidacao(next(iter(erros.values())), erros=erros)

    assert (
        isinstance(titulo, str)
        and ano is not None
        and isinstance(sinopse, str)
        and desenvolvedora is not None
    )

    return {
        "titulo": titulo.strip(),
        "ano_lancamento": ano,
        "sinopse": sinopse.strip(),
        "capa_url": capa_url,
        "desenvolvedora": desenvolvedora,
        "generos": generos,
        "plataformas": plataformas,
    }


def _consulta_jogos_completa():
    return (
        select(Jogo)
        .options(
            joinedload(Jogo.desenvolvedora),
            selectinload(Jogo.generos),
            selectinload(Jogo.plataformas),
            selectinload(Jogo.reviews).joinedload(Review.usuario),
            selectinload(Jogo.reviews).selectinload(Review.votos),
            selectinload(Jogo.reviews)
            .selectinload(Review.comentarios)
            .joinedload(ComentarioReview.usuario),
        )
        .order_by(Jogo.criado_em.desc(), Jogo.id.desc())
    )


def listar_jogos(
    usuario_atual: Usuario | None = None,
    busca: str | None = None,
    genero: str | None = None,
    plataforma: str | None = None,
) -> list[dict[str, Any]]:
    """Retorna todos os jogos publicados com suas desenvolvedoras, gêneros, plataformas e médias."""
    jogos = list(db_session.scalars(_consulta_jogos_completa()).all())

    if genero and genero.strip() and genero.strip().lower() != "todos":
        g_norm = genero.strip().lower()
        jogos = [j for j in jogos if any(g.nome.lower() == g_norm for g in j.generos)]

    if plataforma and plataforma.strip() and plataforma.strip().lower() != "todas":
        p_norm = plataforma.strip().lower()
        jogos = [j for j in jogos if any(p.nome.lower() == p_norm for p in j.plataformas)]

    if busca and busca.strip():
        termo = busca.strip().lower()
        jogos = [
            j
            for j in jogos
            if termo in j.titulo.lower()
            or (j.desenvolvedora and termo in j.desenvolvedora.nome.lower())
            or any(termo in g.nome.lower() for g in j.generos)
            or any(termo in p.nome.lower() for p in j.plataformas)
            or termo in j.sinopse.lower()
        ]

    usuario_id = usuario_atual.id if usuario_atual else None
    return [j.to_dict(incluir_reviews=False, usuario_atual_id=usuario_id) for j in jogos]


def buscar_jogo(jogo_id: int, usuario_atual: Usuario | None = None) -> dict[str, Any]:
    """Busca detalhes de um jogo publicado incluindo reviews, comentários e votos úteis."""
    stmt = _consulta_jogos_completa().where(Jogo.id == jogo_id)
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
        db_session.rollback()
        raise ErroConflito(
            "Já existe um jogo cadastrado com este título.",
            erros={"titulo": "Já existe um jogo cadastrado com este título."},
        )

    jogo = Jogo(
        titulo=validos["titulo"],
        ano_lancamento=validos["ano_lancamento"],
        sinopse=validos["sinopse"],
        capa_url=validos["capa_url"],
        desenvolvedora=validos["desenvolvedora"],
        generos=validos["generos"],
        plataformas=validos["plataformas"],
        admin_id=admin.id,
    )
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
        db_session.rollback()
        raise ErroConflito(
            "Já existe outro jogo cadastrado com este título.",
            erros={"titulo": "Já existe outro jogo cadastrado com este título."},
        )

    jogo.titulo = validos["titulo"]
    jogo.ano_lancamento = validos["ano_lancamento"]
    jogo.sinopse = validos["sinopse"]
    jogo.capa_url = validos["capa_url"]
    jogo.desenvolvedora = validos["desenvolvedora"]
    jogo.generos = validos["generos"]
    jogo.plataformas = validos["plataformas"]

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
# 6. Review, 7. ComentarioReview, 8. VotoReview e Dashboard
# ---------------------------------------------------------------------------


def _consulta_reviews_completa():
    return (
        select(Review)
        .options(
            joinedload(Review.usuario),
            joinedload(Review.jogo).joinedload(Jogo.desenvolvedora),
            joinedload(Review.jogo).selectinload(Jogo.generos),
            joinedload(Review.jogo).selectinload(Jogo.plataformas),
            selectinload(Review.votos),
            selectinload(Review.comentarios).joinedload(ComentarioReview.usuario),
        )
        .order_by(Review.criado_em.desc(), Review.id.desc())
    )


def obter_dashboard(usuario: Usuario) -> dict[str, Any]:
    """Retorna catálogo de jogos, métricas, reviews e tabelas auxiliares para o dashboard."""
    garantir_dados_iniciais()
    jogos = list(db_session.scalars(_consulta_jogos_completa()).all())
    todas_reviews = list(db_session.scalars(_consulta_reviews_completa()).all())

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
        "minhas_reviews": [
            r.to_dict(usuario_atual_id=usuario.id) for r in minhas_reviews
        ],
        "reviews_recentes": [
            r.to_dict(usuario_atual_id=usuario.id) for r in todas_reviews[:30]
        ],
        "desenvolvedoras": listar_desenvolvedoras(),
        "generos": listar_generos(),
        "plataformas": listar_plataformas(),
    }


def listar_reviews(
    usuario_atual: Usuario | None = None,
    jogo_id: int | None = None,
    usuario_id: int | None = None,
    tipo_autor: str | None = None,
    busca: str | None = None,
) -> list[dict[str, Any]]:
    """Lista reviews com filtros opcionais."""
    stmt = _consulta_reviews_completa()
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

    atual_id = usuario_atual.id if usuario_atual else None
    return [r.to_dict(usuario_atual_id=atual_id) for r in reviews]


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

    criada = db_session.scalar(_consulta_reviews_completa().where(Review.id == review.id))
    assert criada is not None
    return criada.to_dict(usuario_atual_id=usuario.id)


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


# ---------------------------------------------------------------------------
# 7. ComentarioReview
# ---------------------------------------------------------------------------


def criar_comentario_review(
    usuario: Usuario,
    review_id: int,
    dados: dict[str, Any],
) -> dict[str, Any]:
    """Adiciona um comentário em uma review existente."""
    if not isinstance(dados, dict):
        raise ErroValidacao("Os dados do comentário devem ser um objeto JSON.")

    conteudo = dados.get("conteudo")
    if not isinstance(conteudo, str) or len(conteudo.strip()) < 2 or len(conteudo.strip()) > 1000:
        raise ErroValidacao(
            "Escreva um comentário entre 2 e 1000 caracteres.",
            erros={"conteudo": "Escreva um comentário entre 2 e 1000 caracteres."},
        )

    review = db_session.scalar(select(Review).where(Review.id == review_id))
    if review is None:
        raise RecursoNaoEncontrado(f"Review com id {review_id} não encontrada.")

    comentario = ComentarioReview(
        review_id=review.id,
        usuario_id=usuario.id,
        conteudo=conteudo.strip(),
    )
    try:
        db_session.add(comentario)
        db_session.commit()
    except SQLAlchemyError as erro:
        db_session.rollback()
        raise ErroServico(f"Erro ao publicar comentário: {erro}") from erro

    salvo = db_session.scalar(
        select(ComentarioReview)
        .options(joinedload(ComentarioReview.usuario))
        .where(ComentarioReview.id == comentario.id)
    )
    assert salvo is not None
    return salvo.to_dict()


def excluir_comentario_review(usuario: Usuario, comentario_id: int) -> str:
    """Exclui um comentário (autor ou administrador)."""
    comentario = db_session.scalar(
        select(ComentarioReview).where(ComentarioReview.id == comentario_id)
    )
    if comentario is None:
        raise RecursoNaoEncontrado(f"Comentário com id {comentario_id} não encontrado.")
    if comentario.usuario_id != usuario.id and usuario.tipo != "admin":
        raise ErroPermissao("Você só pode excluir seus próprios comentários.")

    try:
        db_session.delete(comentario)
        db_session.commit()
    except SQLAlchemyError as erro:
        db_session.rollback()
        raise ErroServico(f"Erro ao excluir comentário: {erro}") from erro

    return "Comentário excluído com sucesso."


# ---------------------------------------------------------------------------
# 8. VotoReview
# ---------------------------------------------------------------------------


def alternar_voto_review(usuario: Usuario, review_id: int) -> dict[str, Any]:
    """Marca ou desmarca uma review como útil para o usuário autenticado."""
    review = db_session.scalar(select(Review).where(Review.id == review_id))
    if review is None:
        raise RecursoNaoEncontrado(f"Review com id {review_id} não encontrada.")

    existente = db_session.scalar(
        select(VotoReview).where(
            VotoReview.review_id == review_id,
            VotoReview.usuario_id == usuario.id,
        )
    )

    try:
        if existente is not None:
            db_session.delete(existente)
            votou = False
        else:
            db_session.add(VotoReview(review_id=review_id, usuario_id=usuario.id, util=True))
            votou = True
        db_session.commit()
    except SQLAlchemyError as erro:
        db_session.rollback()
        raise ErroServico(f"Erro ao registrar voto: {erro}") from erro

    total_uteis = len(
        db_session.scalars(
            select(VotoReview).where(VotoReview.review_id == review_id, VotoReview.util.is_(True))
        ).all()
    )
    return {
        "review_id": review_id,
        "votos_uteis": total_uteis,
        "usuario_votou_util": votou,
    }
