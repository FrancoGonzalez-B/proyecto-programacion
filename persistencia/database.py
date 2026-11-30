"""Configuracion de la base de datos SQLite."""

from pathlib import Path

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine, URL
from sqlalchemy.orm import DeclarativeBase, sessionmaker


RUTA_PROYECTO = Path(__file__).resolve().parent.parent
RUTA_BASE_DATOS = RUTA_PROYECTO / "estacionamiento.db"


class Base(DeclarativeBase):
    """Clase base para los modelos ORM."""


def crear_motor(
    ruta: str | Path = RUTA_BASE_DATOS,
) -> Engine:
    """Crea un motor SQLite con claves foraneas habilitadas."""

    url = URL.create(
        drivername="sqlite",
        database=str(ruta),
    )

    motor = create_engine(url)

    @event.listens_for(motor, "connect")
    def habilitar_claves_foraneas(
        conexion_dbapi,
        registro_conexion,
    ):
        cursor = conexion_dbapi.cursor()

        try:
            cursor.execute("PRAGMA foreign_keys = ON")
        finally:
            cursor.close()

    return motor


def crear_fabrica_sesiones(motor: Engine) -> sessionmaker:
    """Crea una fabrica de sesiones para operar con la base de datos."""

    return sessionmaker(
        bind=motor,
        autoflush=False,
        expire_on_commit=False,
    )


def inicializar_base_datos(motor: Engine) -> None:
    """Registra los modelos ORM y crea las tablas."""

    from persistencia import modelos

    Base.metadata.create_all(bind=motor)
