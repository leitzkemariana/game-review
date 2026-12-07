"""Classes persistentes (8 entidades ORM SQLAlchemy 2.x) do sistema GameReview."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from src.configuracoes import (
    Base,
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    Mapped,
    String,
    Table,
    Text,
    UniqueConstraint,
    mapped_column,
    relationship,
)


def _agora_utc() -> datetime:
    return datetime.now(timezone.utc)


TIPOS_USUARIO = ("usuario", "critica", "admin")

# Tabelas associativas N:N (Jogo <-> Genero e Jogo <-> Plataforma)
jogo_generos = Table(
    "jogo_generos",
    Base.metadata,
    Column("jogo_id", ForeignKey("jogos.id", ondelete="CASCADE"), primary_key=True),
    Column("genero_id", ForeignKey("generos.id", ondelete="CASCADE"), primary_key=True),
)

jogo_plataformas = Table(
    "jogo_plataformas",
    Base.metadata,
    Column("jogo_id", ForeignKey("jogos.id", ondelete="CASCADE"), primary_key=True),
    Column("plataforma_id", ForeignKey("plataformas.id", ondelete="CASCADE"), primary_key=True),
)


# ---------------------------------------------------------------------------
# 1. Usuario
# ---------------------------------------------------------------------------


class Usuario(Base):
    """Representa um usuário do sistema (usuario, critica ou admin)."""

    __tablename__ = "usuarios"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    nome: Mapped[str] = mapped_column(String(120), nullable=False)
    username: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    tipo: Mapped[str] = mapped_column(String(20), nullable=False, default="usuario", index=True)
    senha_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=_agora_utc,
        nullable=False,
    )

    reviews: Mapped[list["Review"]] = relationship(
        back_populates="usuario",
        cascade="all, delete-orphan",
    )
    jogos_cadastrados: Mapped[list["Jogo"]] = relationship(
        back_populates="admin",
    )
    comentarios: Mapped[list["ComentarioReview"]] = relationship(
        back_populates="usuario",
        cascade="all, delete-orphan",
    )
    votos: Mapped[list["VotoReview"]] = relationship(
        back_populates="usuario",
        cascade="all, delete-orphan",
    )

    def to_dict(self) -> dict[str, Any]:
        """Serializa o usuário sem expor a senha."""
        return {
            "id": self.id,
            "nome": self.nome,
            "username": self.username,
            "email": self.email,
            "tipo": self.tipo,
            "criado_em": self.criado_em.isoformat() if self.criado_em else None,
        }


# ---------------------------------------------------------------------------
# 2. Desenvolvedora
# ---------------------------------------------------------------------------


class Desenvolvedora(Base):
    """Representa um estúdio ou desenvolvedora de jogos."""

    __tablename__ = "desenvolvedoras"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    nome: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    pais: Mapped[str | None] = mapped_column(String(80), nullable=True)
    site_url: Mapped[str | None] = mapped_column(String(255), nullable=True)
    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=_agora_utc,
        nullable=False,
    )

    jogos: Mapped[list["Jogo"]] = relationship(back_populates="desenvolvedora")

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "nome": self.nome,
            "pais": self.pais,
            "site_url": self.site_url,
            "criado_em": self.criado_em.isoformat() if self.criado_em else None,
        }


# ---------------------------------------------------------------------------
# 3. Genero
# ---------------------------------------------------------------------------


class Genero(Base):
    """Representa um gênero de jogo (ex.: RPG, Ação, Indie)."""

    __tablename__ = "generos"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    nome: Mapped[str] = mapped_column(String(60), unique=True, nullable=False, index=True)
    descricao: Mapped[str | None] = mapped_column(String(240), nullable=True)

    jogos: Mapped[list["Jogo"]] = relationship(
        secondary=jogo_generos,
        back_populates="generos",
    )

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "nome": self.nome,
            "descricao": self.descricao,
        }


# ---------------------------------------------------------------------------
# 4. Plataforma
# ---------------------------------------------------------------------------


class Plataforma(Base):
    """Representa uma plataforma de jogos (ex.: PC, PS5, Nintendo Switch)."""

    __tablename__ = "plataformas"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    nome: Mapped[str] = mapped_column(String(60), unique=True, nullable=False, index=True)
    fabricante: Mapped[str | None] = mapped_column(String(80), nullable=True)

    jogos: Mapped[list["Jogo"]] = relationship(
        secondary=jogo_plataformas,
        back_populates="plataformas",
    )

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "nome": self.nome,
            "fabricante": self.fabricante,
        }


# ---------------------------------------------------------------------------
# 5. Jogo
# ---------------------------------------------------------------------------


class Jogo(Base):
    """Representa um jogo publicado no catálogo por um administrador."""

    __tablename__ = "jogos"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    titulo: Mapped[str] = mapped_column(String(160), unique=True, nullable=False, index=True)
    ano_lancamento: Mapped[int] = mapped_column(Integer, nullable=False)
    sinopse: Mapped[str] = mapped_column(Text, nullable=False)
    capa_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    desenvolvedora_id: Mapped[int] = mapped_column(
        ForeignKey("desenvolvedoras.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    admin_id: Mapped[int | None] = mapped_column(
        ForeignKey("usuarios.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=_agora_utc,
        nullable=False,
    )

    desenvolvedora: Mapped["Desenvolvedora"] = relationship(back_populates="jogos")
    admin: Mapped["Usuario | None"] = relationship(back_populates="jogos_cadastrados")
    generos: Mapped[list["Genero"]] = relationship(
        secondary=jogo_generos,
        back_populates="jogos",
    )
    plataformas: Mapped[list["Plataforma"]] = relationship(
        secondary=jogo_plataformas,
        back_populates="jogos",
    )
    reviews: Mapped[list["Review"]] = relationship(
        back_populates="jogo",
        cascade="all, delete-orphan",
    )

    def to_dict(
        self,
        incluir_reviews: bool = False,
        usuario_atual_id: int | None = None,
    ) -> dict[str, Any]:
        """Serializa o jogo com desenvolvedora, gêneros, plataformas e médias calculadas."""
        lista_reviews = list(self.reviews or [])
        reviews_critica = [
            r for r in lista_reviews if r.usuario is not None and r.usuario.tipo == "critica"
        ]
        reviews_usuarios = [
            r for r in lista_reviews if r.usuario is not None and r.usuario.tipo == "usuario"
        ]

        total_reviews = len(lista_reviews)
        nota_media = (
            round(sum(r.nota for r in lista_reviews) / total_reviews, 1)
            if total_reviews > 0
            else None
        )
        nota_media_critica = (
            round(sum(r.nota for r in reviews_critica) / len(reviews_critica), 1)
            if reviews_critica
            else None
        )
        nota_media_usuarios = (
            round(sum(r.nota for r in reviews_usuarios) / len(reviews_usuarios), 1)
            if reviews_usuarios
            else None
        )

        minha_review_id: int | None = None
        if usuario_atual_id is not None:
            for rev in lista_reviews:
                if rev.usuario_id == usuario_atual_id:
                    minha_review_id = rev.id
                    break

        generos_ord = sorted(self.generos or [], key=lambda g: g.nome)
        plataformas_ord = sorted(self.plataformas or [], key=lambda p: p.nome)

        dados: dict[str, Any] = {
            "id": self.id,
            "titulo": self.titulo,
            "ano_lancamento": self.ano_lancamento,
            "sinopse": self.sinopse,
            "capa_url": self.capa_url,
            "desenvolvedora_id": self.desenvolvedora_id,
            "desenvolvedora": self.desenvolvedora.to_dict() if self.desenvolvedora else None,
            "generos": [g.to_dict() for g in generos_ord],
            "plataformas": [p.to_dict() for p in plataformas_ord],
            "admin_id": self.admin_id,
            "criado_em": self.criado_em.isoformat() if self.criado_em else None,
            "nota_media": nota_media,
            "nota_media_critica": nota_media_critica,
            "nota_media_usuarios": nota_media_usuarios,
            "total_reviews": total_reviews,
            "total_reviews_critica": len(reviews_critica),
            "total_reviews_usuarios": len(reviews_usuarios),
            "minha_review_id": minha_review_id,
        }

        if incluir_reviews:
            ordenadas = sorted(
                lista_reviews,
                key=lambda r: (
                    0 if (r.usuario and r.usuario.tipo == "critica") else 1,
                    -(r.criado_em.timestamp() if r.criado_em else 0),
                    -r.id,
                ),
            )
            dados["reviews"] = [
                r.to_dict(incluir_jogo=False, usuario_atual_id=usuario_atual_id)
                for r in ordenadas
            ]

        return dados


# ---------------------------------------------------------------------------
# 6. Review
# ---------------------------------------------------------------------------


class Review(Base):
    """Representa uma review publicada por um usuário comum ou crítica especializada."""

    __tablename__ = "reviews"
    __table_args__ = (
        UniqueConstraint("jogo_id", "usuario_id", name="uq_review_jogo_usuario"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    jogo_id: Mapped[int] = mapped_column(
        ForeignKey("jogos.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    usuario_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    nota: Mapped[float] = mapped_column(Float, nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="Finalizado")
    resumo: Mapped[str] = mapped_column(String(240), nullable=False)
    comentario: Mapped[str] = mapped_column(Text, nullable=False)
    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=_agora_utc,
        nullable=False,
    )

    jogo: Mapped["Jogo"] = relationship(back_populates="reviews")
    usuario: Mapped["Usuario"] = relationship(back_populates="reviews")
    comentarios: Mapped[list["ComentarioReview"]] = relationship(
        back_populates="review",
        cascade="all, delete-orphan",
    )
    votos: Mapped[list["VotoReview"]] = relationship(
        back_populates="review",
        cascade="all, delete-orphan",
    )

    def to_dict(
        self,
        incluir_autor: bool = True,
        incluir_jogo: bool = True,
        usuario_atual_id: int | None = None,
    ) -> dict[str, Any]:
        """Serializa a review com contagem de votos úteis e comentários."""
        votos_positivos = [v for v in (self.votos or []) if v.util]
        usuario_votou = (
            any(v.usuario_id == usuario_atual_id for v in votos_positivos)
            if usuario_atual_id is not None
            else False
        )
        comentarios_ord = sorted(
            self.comentarios or [],
            key=lambda c: (c.criado_em.timestamp() if c.criado_em else 0, c.id),
        )

        dados: dict[str, Any] = {
            "id": self.id,
            "jogo_id": self.jogo_id,
            "usuario_id": self.usuario_id,
            "nota": round(float(self.nota), 1),
            "status": self.status,
            "resumo": self.resumo,
            "comentario": self.comentario,
            "criado_em": self.criado_em.isoformat() if self.criado_em else None,
            "votos_uteis": len(votos_positivos),
            "usuario_votou_util": usuario_votou,
            "total_comentarios": len(comentarios_ord),
            "comentarios": [c.to_dict() for c in comentarios_ord],
        }
        if incluir_autor and self.usuario is not None:
            dados["autor"] = {
                "id": self.usuario.id,
                "nome": self.usuario.nome,
                "username": self.usuario.username,
                "tipo": self.usuario.tipo,
            }
        if incluir_jogo and self.jogo is not None:
            dados["jogo"] = {
                "id": self.jogo.id,
                "titulo": self.jogo.titulo,
                "ano_lancamento": self.jogo.ano_lancamento,
                "desenvolvedora": self.jogo.desenvolvedora.nome if self.jogo.desenvolvedora else "",
                "generos": [g.nome for g in (self.jogo.generos or [])],
                "plataformas": [p.nome for p in (self.jogo.plataformas or [])],
            }
        return dados


# ---------------------------------------------------------------------------
# 7. ComentarioReview
# ---------------------------------------------------------------------------


class ComentarioReview(Base):
    """Representa um comentário feito por um usuário em uma review."""

    __tablename__ = "comentarios_review"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    review_id: Mapped[int] = mapped_column(
        ForeignKey("reviews.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    usuario_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    conteudo: Mapped[str] = mapped_column(Text, nullable=False)
    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=_agora_utc,
        nullable=False,
    )

    review: Mapped["Review"] = relationship(back_populates="comentarios")
    usuario: Mapped["Usuario"] = relationship(back_populates="comentarios")

    def to_dict(self) -> dict[str, Any]:
        dados: dict[str, Any] = {
            "id": self.id,
            "review_id": self.review_id,
            "usuario_id": self.usuario_id,
            "conteudo": self.conteudo,
            "criado_em": self.criado_em.isoformat() if self.criado_em else None,
        }
        if self.usuario is not None:
            dados["autor"] = {
                "id": self.usuario.id,
                "nome": self.usuario.nome,
                "username": self.usuario.username,
                "tipo": self.usuario.tipo,
            }
        return dados


# ---------------------------------------------------------------------------
# 8. VotoReview
# ---------------------------------------------------------------------------


class VotoReview(Base):
    """Representa o voto de utilidade ('Útil') de um usuário em uma review."""

    __tablename__ = "votos_review"
    __table_args__ = (
        UniqueConstraint("review_id", "usuario_id", name="uq_voto_review_usuario"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    review_id: Mapped[int] = mapped_column(
        ForeignKey("reviews.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    usuario_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    util: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=_agora_utc,
        nullable=False,
    )

    review: Mapped["Review"] = relationship(back_populates="votos")
    usuario: Mapped["Usuario"] = relationship(back_populates="votos")

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "review_id": self.review_id,
            "usuario_id": self.usuario_id,
            "util": self.util,
            "criado_em": self.criado_em.isoformat() if self.criado_em else None,
        }
