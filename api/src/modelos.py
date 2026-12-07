"""Classes persistentes (modelos SQLAlchemy 2.x)."""

from __future__ import annotations

from typing import Any

from src.configuracoes import (
    Base,
    ForeignKey,
    Mapped,
    String,
    mapped_column,
    relationship,
)


class Pessoa(Base):
    """Representa uma pessoa que pode possuir vários celulares."""

    __tablename__ = "pessoas"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    nome: Mapped[str] = mapped_column(String(150), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    telefone: Mapped[str] = mapped_column(String(30), nullable=False)

    celulares: Mapped[list["Celular"]] = relationship(
        back_populates="pessoa",
        cascade="all, delete-orphan",
    )

    def to_dict(self, incluir_celulares: bool = True) -> dict[str, Any]:
        """Serializa a instância de Pessoa para dicionário JSON."""
        dados: dict[str, Any] = {
            "id": self.id,
            "nome": self.nome,
            "email": self.email,
            "telefone": self.telefone,
        }
        if incluir_celulares:
            dados["celulares"] = [
                celular.to_dict(incluir_pessoa=False) for celular in self.celulares
            ]
        return dados


class Celular(Base):
    """Representa um celular vinculado obrigatoriamente a uma Pessoa."""

    __tablename__ = "celulares"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    numero: Mapped[str] = mapped_column(String(30), nullable=False)
    modelo: Mapped[str] = mapped_column(String(100), nullable=False)
    marca: Mapped[str] = mapped_column(String(100), nullable=False)
    pessoa_id: Mapped[int] = mapped_column(
        ForeignKey("pessoas.id", ondelete="CASCADE"),
        nullable=False,
    )

    pessoa: Mapped["Pessoa"] = relationship(back_populates="celulares")

    def to_dict(self, incluir_pessoa: bool = True) -> dict[str, Any]:
        """Serializa a instância de Celular para dicionário JSON."""
        dados: dict[str, Any] = {
            "id": self.id,
            "numero": self.numero,
            "modelo": self.modelo,
            "marca": self.marca,
            "pessoa_id": self.pessoa_id,
        }
        if incluir_pessoa and self.pessoa is not None:
            dados["pessoa"] = self.pessoa.to_dict(incluir_celulares=False)
        return dados
