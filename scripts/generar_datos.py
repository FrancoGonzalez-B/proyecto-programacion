"""Genera una base de datos de demostracion del estacionamiento."""

import argparse

from datetime import datetime, timedelta
from pathlib import Path

from dominio.cobros import Modalidad

from persistencia.database import RUTA_PROYECTO
from persistencia.repositorio import RepositorioSQLite

from servicios.estacionamiento import ServicioEstacionamiento


RUTA_DEMO = RUTA_PROYECTO / "estacionamiento_demo.db"

TARIFA_MINUTO = 50
TARIFA_DIARIA = 4000
TARIFA_MENSUAL = 35000

FECHA_REFERENCIA = datetime(2026, 11, 29, 12, 0)


def registrar_vehiculos(
    servicio: ServicioEstacionamiento,
) -> None:
    """Registra los vehiculos ficticios de demostracion."""

    vehiculos = [
        (
            "ABCD12",
            "Ana Torres",
            "ana@example.com",
        ),
        (
            "EFGH34",
            "Pedro Silva",
            "pedro@example.com",
        ),
        (
            "IJKL56",
            "Maria Lopez",
            "maria@example.com",
        ),
        (
            "MNOP78",
            "Diego Soto",
            "diego@example.com",
        ),
        (
            "QRST90",
            "Camila Rojas",
            "camila@example.com",
        ),
        (
            "UVWX12",
            "Felipe Diaz",
            "felipe@example.com",
        ),
    ]

    for patente, responsable, contacto in vehiculos:
        servicio.registrar_vehiculo(
            patente,
            responsable,
            contacto,
        )


def registrar_suscripciones(
    servicio: ServicioEstacionamiento,
) -> None:
    """Contrata dos suscripciones mensuales."""

    inicio = FECHA_REFERENCIA - timedelta(days=10)

    for patente in ("IJKL56", "UVWX12"):
        servicio.contratar_suscripcion(
            patente,
            inicio,
            inicio,
        )


def registrar_estadias_cerradas(
    servicio: ServicioEstacionamiento,
) -> None:
    """Registra estadias finalizadas de distintas modalidades."""

    ingreso_minuto = (
        FECHA_REFERENCIA - timedelta(days=3)
    )

    servicio.registrar_ingreso(
        "ABCD12",
        ingreso_minuto,
        Modalidad.MINUTO,
    )

    servicio.registrar_salida(
        "ABCD12",
        ingreso_minuto + timedelta(hours=1),
    )

    ingreso_diario = (
        FECHA_REFERENCIA - timedelta(days=2)
    )

    servicio.registrar_ingreso(
        "EFGH34",
        ingreso_diario,
        Modalidad.DIARIA,
    )

    servicio.registrar_salida(
        "EFGH34",
        ingreso_diario + timedelta(hours=24),
    )

    for dias in (5, 2):
        ingreso_mensual = (
            FECHA_REFERENCIA - timedelta(days=dias)
        )

        servicio.registrar_ingreso(
            "IJKL56",
            ingreso_mensual,
        )

        servicio.registrar_salida(
            "IJKL56",
            ingreso_mensual + timedelta(hours=2),
        )


def registrar_estadias_activas(
    servicio: ServicioEstacionamiento,
) -> None:
    """Deja tres vehiculos presentes en el estacionamiento."""

    servicio.registrar_ingreso(
        "MNOP78",
        FECHA_REFERENCIA - timedelta(minutes=45),
        Modalidad.MINUTO,
    )

    servicio.registrar_ingreso(
        "QRST90",
        FECHA_REFERENCIA - timedelta(hours=8),
        Modalidad.DIARIA,
    )

    servicio.registrar_ingreso(
        "UVWX12",
        FECHA_REFERENCIA - timedelta(hours=1),
    )


def mostrar_resumen(
    repositorio: RepositorioSQLite,
) -> None:
    """Muestra los resultados de la generacion."""

    estadias = repositorio.listar_estadias()
    cerradas = repositorio.listar_estadias_cerradas()
    presentes = repositorio.listar_presentes()
    pagos = repositorio.listar_pagos()

    suscripciones = sum(
        len(repositorio.listar_suscripciones(patente))
        for patente in ("IJKL56", "UVWX12")
    )

    total = sum(pago.monto for pago in pagos)

    print("\nResumen de datos de demostracion")
    print("-" * 40)
    print("Vehiculos registrados: 6")
    print(f"Estadias totales: {len(estadias)}")
    print(f"Estadias cerradas: {len(cerradas)}")
    print(f"Vehiculos presentes: {len(presentes)}")
    print(f"Suscripciones: {suscripciones}")
    print(f"Pagos registrados: {len(pagos)}")
    print(f"Recaudacion total: ${total}")

    print("\nVehiculos presentes:")

    for estadia in presentes:
        print(
            f"- {estadia.patente}: "
            f"{estadia.modalidad.value}"
        )


def generar_datos(
    ruta: str | Path = RUTA_DEMO,
) -> None:
    """Crea una base nueva con datos de demostracion."""

    ruta = Path(ruta).expanduser().resolve()

    ruta.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    # La creacion exclusiva evita sobrescribir archivos.
    with ruta.open("xb"):
        pass

    repositorio = None

    try:
        repositorio = RepositorioSQLite(ruta)

        servicio = ServicioEstacionamiento(
            repositorio,
            TARIFA_MINUTO,
            TARIFA_DIARIA,
            TARIFA_MENSUAL,
        )

        registrar_vehiculos(servicio)
        registrar_suscripciones(servicio)
        registrar_estadias_cerradas(servicio)
        registrar_estadias_activas(servicio)

        mostrar_resumen(repositorio)

    except Exception:
        if repositorio is not None:
            repositorio.cerrar()
            repositorio = None

        ruta.unlink(missing_ok=True)

        raise

    finally:
        if repositorio is not None:
            repositorio.cerrar()

    print(f"\nBase de datos generada: {ruta}")


def main() -> None:
    """Punto de entrada del generador."""

    parser = argparse.ArgumentParser(
        description=(
            "Genera datos de demostracion "
            "para el estacionamiento."
        )
    )

    parser.add_argument(
        "--ruta",
        type=Path,
        default=RUTA_DEMO,
        help="Ruta del nuevo archivo SQLite.",
    )

    argumentos = parser.parse_args()

    try:
        generar_datos(argumentos.ruta)

    except FileExistsError:
        parser.exit(
            status=1,
            message=(
                "Error: la base de datos ya existe. "
                "Selecciona una ruta diferente.\n"
            ),
        )


if __name__ == "__main__":
    main()
