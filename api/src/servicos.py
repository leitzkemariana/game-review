"""Camada de serviços (lógica de negócio) utilizando apenas os modelos."""

from __future__ import annotations

from typing import Any

from src.configuracoes import (
    Base,
    IntegrityError,
    SQLAlchemyError,
    db_session,
    engine,
    joinedload,
    select,
    selectinload,
)
from src.modelos import Celular, Pessoa


class ErroServico(Exception):
    """Exceção base da camada de serviços."""

    status_code: int = 500


class ErroValidacao(ErroServico):
    """Erro de validação ou violação de regra de negócio (HTTP 400)."""

    status_code: int = 400


class RecursoNaoEncontrado(ErroServico):
    """Recurso solicitado não foi encontrado (HTTP 404)."""

    status_code: int = 404


def _validar_texto_obrigatorio(dados: dict[str, Any], campo: str) -> str:
    valor = dados.get(campo)
    if not isinstance(valor, str) or not valor.strip():
        raise ErroValidacao(f"O campo '{campo}' é obrigatório e deve ser um texto não vazio.")
    return valor.strip()


def _extrair_pessoa_id(dados: dict[str, Any]) -> int:
    """Aceita 'pessoa_id' ou 'pessoa' (como inteiro ou dicionário com 'id')."""
    if "pessoa_id" in dados:
        bruto = dados["pessoa_id"]
    elif "pessoa" in dados:
        bruto = dados["pessoa"]
        if isinstance(bruto, dict):
            bruto = bruto.get("id")
    else:
        raise ErroValidacao("O campo 'pessoa_id' é obrigatório.")

    if isinstance(bruto, bool) or not isinstance(bruto, int) or bruto <= 0:
        raise ErroValidacao("O campo 'pessoa_id' deve ser um número inteiro positivo.")
    return bruto


def _obter_pessoa_entidade(pessoa_id: int) -> Pessoa:
    stmt = (
        select(Pessoa)
        .options(selectinload(Pessoa.celulares))
        .where(Pessoa.id == pessoa_id)
    )
    pessoa = db_session.scalar(stmt)
    if pessoa is None:
        raise RecursoNaoEncontrado(f"Pessoa com id {pessoa_id} não encontrada.")
    return pessoa


def _obter_celular_entidade(celular_id: int) -> Celular:
    stmt = (
        select(Celular)
        .options(joinedload(Celular.pessoa))
        .where(Celular.id == celular_id)
    )
    celular = db_session.scalar(stmt)
    if celular is None:
        raise RecursoNaoEncontrado(f"Celular com id {celular_id} não encontrado.")
    return celular


# ---------------------------------------------------------------------------
# Banco de dados
# ---------------------------------------------------------------------------


def criar_tabelas() -> str:
    """Cria as tabelas definidas nos modelos no banco de dados."""
    try:
        Base.metadata.create_all(bind=engine)
        return "Tabelas criadas com sucesso."
    except SQLAlchemyError as erro:
        raise ErroServico(f"Erro ao criar tabelas no banco de dados: {erro}") from erro


# ---------------------------------------------------------------------------
# Serviços de Pessoa
# ---------------------------------------------------------------------------


def listar_pessoas() -> list[dict[str, Any]]:
    """Retorna todas as pessoas cadastradas com seus respectivos celulares."""
    stmt = (
        select(Pessoa)
        .options(selectinload(Pessoa.celulares))
        .order_by(Pessoa.id)
    )
    pessoas = db_session.scalars(stmt).all()
    return [pessoa.to_dict() for pessoa in pessoas]


def buscar_pessoa(pessoa_id: int) -> dict[str, Any]:
    """Busca uma pessoa pelo ID."""
    pessoa = _obter_pessoa_entidade(pessoa_id)
    return pessoa.to_dict()


def criar_pessoa(dados: dict[str, Any]) -> dict[str, Any]:
    """Insere uma nova pessoa após validar os campos obrigatórios."""
    if not isinstance(dados, dict):
        raise ErroValidacao("Os dados da pessoa devem ser um objeto JSON.")

    nome = _validar_texto_obrigatorio(dados, "nome")
    email = _validar_texto_obrigatorio(dados, "email")
    telefone = _validar_texto_obrigatorio(dados, "telefone")

    existente = db_session.scalar(select(Pessoa).where(Pessoa.email == email))
    if existente is not None:
        raise ErroValidacao("Já existe uma pessoa cadastrada com este e-mail.")

    pessoa = Pessoa(nome=nome, email=email, telefone=telefone)
    try:
        db_session.add(pessoa)
        db_session.commit()
    except IntegrityError as erro:
        db_session.rollback()
        raise ErroValidacao("Já existe uma pessoa cadastrada com este e-mail.") from erro
    except SQLAlchemyError as erro:
        db_session.rollback()
        raise ErroServico(f"Erro ao inserir pessoa: {erro}") from erro

    return _obter_pessoa_entidade(pessoa.id).to_dict()


def atualizar_pessoa(pessoa_id: int, dados: dict[str, Any]) -> dict[str, Any]:
    """Atualiza os dados de uma pessoa existente."""
    if not isinstance(dados, dict) or not dados:
        raise ErroValidacao("Informe ao menos um campo para atualizar a pessoa.")

    campos_permitidos = {"nome", "email", "telefone"}
    campos_enviados = campos_permitidos.intersection(dados.keys())
    if not campos_enviados:
        raise ErroValidacao(
            "Nenhum campo válido informado. Campos aceitos: nome, email, telefone."
        )

    pessoa = _obter_pessoa_entidade(pessoa_id)

    if "nome" in dados:
        pessoa.nome = _validar_texto_obrigatorio(dados, "nome")
    if "telefone" in dados:
        pessoa.telefone = _validar_texto_obrigatorio(dados, "telefone")
    if "email" in dados:
        novo_email = _validar_texto_obrigatorio(dados, "email")
        existente = db_session.scalar(
            select(Pessoa).where(Pessoa.email == novo_email, Pessoa.id != pessoa_id)
        )
        if existente is not None:
            raise ErroValidacao("Já existe uma pessoa cadastrada com este e-mail.")
        pessoa.email = novo_email

    try:
        db_session.commit()
    except IntegrityError as erro:
        db_session.rollback()
        raise ErroValidacao("Já existe uma pessoa cadastrada com este e-mail.") from erro
    except SQLAlchemyError as erro:
        db_session.rollback()
        raise ErroServico(f"Erro ao atualizar pessoa: {erro}") from erro

    return _obter_pessoa_entidade(pessoa.id).to_dict()


def excluir_pessoa(pessoa_id: int) -> str:
    """Exclui uma pessoa e todos os seus celulares vinculados (cascade)."""
    pessoa = _obter_pessoa_entidade(pessoa_id)
    try:
        db_session.delete(pessoa)
        db_session.commit()
    except SQLAlchemyError as erro:
        db_session.rollback()
        raise ErroServico(f"Erro ao excluir pessoa: {erro}") from erro

    return f"Pessoa com id {pessoa_id} excluída com sucesso."


# ---------------------------------------------------------------------------
# Serviços de Celular
# ---------------------------------------------------------------------------


def listar_celulares(pessoa_id: int | None = None) -> list[dict[str, Any]]:
    """Retorna os celulares cadastrados, com filtro opcional por pessoa_id."""
    stmt = (
        select(Celular)
        .options(joinedload(Celular.pessoa))
        .order_by(Celular.id)
    )
    if pessoa_id is not None:
        stmt = stmt.where(Celular.pessoa_id == pessoa_id)

    celulares = db_session.scalars(stmt).all()
    return [celular.to_dict() for celular in celulares]


def buscar_celular(celular_id: int) -> dict[str, Any]:
    """Busca um celular pelo ID."""
    celular = _obter_celular_entidade(celular_id)
    return celular.to_dict()


def criar_celular(dados: dict[str, Any]) -> dict[str, Any]:
    """Insere um novo celular vinculado a uma pessoa existente."""
    if not isinstance(dados, dict):
        raise ErroValidacao("Os dados do celular devem ser um objeto JSON.")

    numero = _validar_texto_obrigatorio(dados, "numero")
    modelo = _validar_texto_obrigatorio(dados, "modelo")
    marca = _validar_texto_obrigatorio(dados, "marca")
    pessoa_id = _extrair_pessoa_id(dados)

    # Garante que a pessoa vinculada existe
    _obter_pessoa_entidade(pessoa_id)

    celular = Celular(
        numero=numero,
        modelo=modelo,
        marca=marca,
        pessoa_id=pessoa_id,
    )
    try:
        db_session.add(celular)
        db_session.commit()
    except IntegrityError as erro:
        db_session.rollback()
        raise ErroValidacao("Erro de integridade ao cadastrar celular.") from erro
    except SQLAlchemyError as erro:
        db_session.rollback()
        raise ErroServico(f"Erro ao inserir celular: {erro}") from erro

    return _obter_celular_entidade(celular.id).to_dict()


def atualizar_celular(celular_id: int, dados: dict[str, Any]) -> dict[str, Any]:
    """Atualiza os dados de um celular existente."""
    if not isinstance(dados, dict) or not dados:
        raise ErroValidacao("Informe ao menos um campo para atualizar o celular.")

    campos_permitidos = {"numero", "modelo", "marca", "pessoa_id", "pessoa"}
    campos_enviados = campos_permitidos.intersection(dados.keys())
    if not campos_enviados:
        raise ErroValidacao(
            "Nenhum campo válido informado. Campos aceitos: numero, modelo, marca, pessoa_id."
        )

    celular = _obter_celular_entidade(celular_id)

    if "numero" in dados:
        celular.numero = _validar_texto_obrigatorio(dados, "numero")
    if "modelo" in dados:
        celular.modelo = _validar_texto_obrigatorio(dados, "modelo")
    if "marca" in dados:
        celular.marca = _validar_texto_obrigatorio(dados, "marca")
    if "pessoa_id" in dados or "pessoa" in dados:
        novo_pessoa_id = _extrair_pessoa_id(dados)
        _obter_pessoa_entidade(novo_pessoa_id)
        celular.pessoa_id = novo_pessoa_id

    try:
        db_session.commit()
    except IntegrityError as erro:
        db_session.rollback()
        raise ErroValidacao("Erro de integridade ao atualizar celular.") from erro
    except SQLAlchemyError as erro:
        db_session.rollback()
        raise ErroServico(f"Erro ao atualizar celular: {erro}") from erro

    return _obter_celular_entidade(celular.id).to_dict()


def excluir_celular(celular_id: int) -> str:
    """Exclui um celular pelo ID."""
    celular = _obter_celular_entidade(celular_id)
    try:
        db_session.delete(celular)
        db_session.commit()
    except SQLAlchemyError as erro:
        db_session.rollback()
        raise ErroServico(f"Erro ao excluir celular: {erro}") from erro

    return f"Celular com id {celular_id} excluído com sucesso."
