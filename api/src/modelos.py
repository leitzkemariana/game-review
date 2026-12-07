"""Classes persistentes (modelos SQLAlchemy 2.x) do sistema GameReview."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from src.configuracoes import (
    Base,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    Mapped,
    String,
    Text,
    UniqueConstraint,
    mapped_column,
    relationship,
)


def _agora_utc() -> datetime:
    return datetime.now(timezone.utc)


TIPOS_USUARIO = ("usuario", "critica", "admin")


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


class Jogo(Base):
    """Representa um jogo publicado no catálogo por um administrador."""

    __tablename__ = "jogos"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    titulo: Mapped[str] = mapped_column(String(160), unique=True, nullable=False, index=True)
    desenvolvedora: Mapped[str] = mapped_column(String(120), nullable=False)
    ano_lancamento: Mapped[int] = mapped_column(Integer, nullable=False)
    plataforma: Mapped[str] = mapped_column(String(80), nullable=False)
    genero: Mapped[str] = mapped_column(String(60), nullable=False)
    sinopse: Mapped[str] = mapped_column(Text, nullable=False)
    capa_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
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

    admin: Mapped["Usuario | None"] = relationship(back_populates="jogos_cadastrados")
    reviews: Mapped[list["Review"]] = relationship(
        back_populates="jogo",
        cascade="all, delete-orphan",
    )

    def to_dict(
        self,
        incluir_reviews: bool = False,
        usuario_atual_id: int | None = None,
    ) -> dict[str, Any]:
        """Serializa o jogo com métricas calculadas de notas médias."""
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

        dados: dict[str, Any] = {
            "id": self.id,
            "titulo": self.titulo,
            "desenvolvedora": self.desenvolvedora,
            "ano_lancamento": self.ano_lancamento,
            "plataforma": self.plataforma,
            "genero": self.genero,
            "sinopse": self.sinopse,
            "capa_url": self.capa_url,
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
            dados["reviews"] = [r.to_dict(incluir_jogo=False) for r in ordenadas]

        return dados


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

    def to_dict(self, incluir_autor: bool = True, incluir_jogo: bool = True) -> dict[str, Any]:
        """Serializa a review para dicionário JSON."""
        dados: dict[str, Any] = {
            "id": self.id,
            "jogo_id": self.jogo_id,
            "usuario_id": self.usuario_id,
            "nota": round(float(self.nota), 1),
            "status": self.status,
            "resumo": self.resumo,
            "comentario": self.comentario,
            "criado_em": self.criado_em.isoformat() if self.criado_em else None,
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
                "plataforma": self.jogo.plataforma,
                "genero": self.jogo.genero,
                "desenvolvedora": self.jogo.desenvolvedora,
                "ano_lancamento": self.jogo.ano_lancamento,
            }
        return dados
