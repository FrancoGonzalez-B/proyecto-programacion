"""Modelos de persistencia del sistema de estacionamiento."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from persistencia.database import Base


class Vehiculo(Base):
    """Representa un vehiculo registrado."""

    __tablename__ = "vehiculos"

    __table_args__ = (
        CheckConstraint(
            "length(trim(patente)) > 0",
            name="ck_vehiculo_patente_no_vacia",
        ),
        CheckConstraint(
            "patente = upper(trim(patente))",
            name="ck_vehiculo_patente_normalizada",
        ),
        CheckConstraint(
            """
            patente GLOB '[A-Z][A-Z][0-9][0-9][0-9][0-9]'
            OR patente GLOB '[A-Z][A-Z][A-Z][A-Z][0-9][0-9]'
            OR patente GLOB '[A-Z][A-Z][0-9][0-9][0-9]'
            OR patente GLOB '[A-Z][A-Z][A-Z][0-9][0-9]'
            """,
            name="ck_vehiculo_patente_formato_chileno",
        ),
    )

    patente: Mapped[str] = mapped_column(
        String,
        primary_key=True,
    )

    responsable: Mapped[str] = mapped_column(
        String,
        nullable=False,
    )

    contacto: Mapped[str] = mapped_column(
        String,
        nullable=False,
    )

    estadias: Mapped[list[Estadia]] = relationship(
        back_populates="vehiculo",
    )

    suscripciones: Mapped[list[Suscripcion]] = relationship(
        back_populates="vehiculo",
    )


class Estadia(Base):
    """Representa el ingreso y salida de un vehiculo."""

    __tablename__ = "estadias"

    __table_args__ = (
        CheckConstraint(
            "modalidad IN ('minuto', 'diaria', 'mensual')",
            name="ck_estadia_modalidad",
        ),
        CheckConstraint(
            "salida IS NULL OR salida >= ingreso",
            name="ck_estadia_fechas",
        ),
        Index(
            "uq_estadia_activa_por_vehiculo",
            "patente",
            unique=True,
            sqlite_where=text("salida IS NULL"),
        ),
        Index(
            "ix_estadias_patente_ingreso",
            "patente",
            "ingreso",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )

    patente: Mapped[str] = mapped_column(
        ForeignKey("vehiculos.patente"),
        nullable=False,
    )

    ingreso: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
    )

    salida: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
        default=None,
    )

    modalidad: Mapped[str] = mapped_column(
        String,
        nullable=False,
    )

    vehiculo: Mapped[Vehiculo] = relationship(
        back_populates="estadias",
    )

    pago: Mapped[Pago | None] = relationship(
        back_populates="estadia",
        uselist=False,
    )


class Suscripcion(Base):
    """Representa una suscripcion mensual."""

    __tablename__ = "suscripciones"

    __table_args__ = (
        CheckConstraint(
            "termino > inicio",
            name="ck_suscripcion_fechas",
        ),
        UniqueConstraint(
            "patente",
            "inicio",
            name="uq_suscripcion_patente_inicio",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )

    patente: Mapped[str] = mapped_column(
        ForeignKey("vehiculos.patente"),
        nullable=False,
    )

    inicio: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
    )

    termino: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
    )

    vehiculo: Mapped[Vehiculo] = relationship(
        back_populates="suscripciones",
    )

    pago: Mapped[Pago | None] = relationship(
        back_populates="suscripcion",
        uselist=False,
    )


class Pago(Base):
    """Representa un pago asociado a un unico origen."""

    __tablename__ = "pagos"

    __table_args__ = (
        CheckConstraint(
            """
            (
                estadia_id IS NOT NULL
                AND suscripcion_id IS NULL
            )
            OR
            (
                estadia_id IS NULL
                AND suscripcion_id IS NOT NULL
            )
            """,
            name="ck_pago_origen_exclusivo",
        ),
        CheckConstraint(
            "monto > 0",
            name="ck_pago_monto_positivo",
        ),
        UniqueConstraint(
            "estadia_id",
            name="uq_pago_estadia",
        ),
        UniqueConstraint(
            "suscripcion_id",
            name="uq_pago_suscripcion",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )

    estadia_id: Mapped[int | None] = mapped_column(
        ForeignKey("estadias.id"),
        nullable=True,
    )

    suscripcion_id: Mapped[int | None] = mapped_column(
        ForeignKey("suscripciones.id"),
        nullable=True,
    )

    fecha: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
    )

    monto: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    estadia: Mapped[Estadia | None] = relationship(
        back_populates="pago",
    )

    suscripcion: Mapped[Suscripcion | None] = relationship(
        back_populates="pago",
    )
