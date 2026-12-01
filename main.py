import argparse
from pathlib import Path

from interfaz.adaptador_servicio import AdaptadorServicioEstacionamiento
from interfaz.app_tkinter import AplicacionEstacionamiento
from persistencia.database import RUTA_BASE_DATOS
from persistencia.repositorio import RepositorioSQLite
from servicios.estacionamiento import ServicioEstacionamiento

TARIFA_MINUTO = 50
TARIFA_DIARIA = 4000
TARIFA_MENSUAL = 35000


def crear_servicio(ruta_db: str | Path = RUTA_BASE_DATOS) -> tuple[AdaptadorServicioEstacionamiento, RepositorioSQLite]:
    repositorio = RepositorioSQLite(ruta_db)
    servicio_real = ServicioEstacionamiento(
        repositorio=repositorio,
        tarifa_minuto=TARIFA_MINUTO,
        tarifa_diaria=TARIFA_DIARIA,
        tarifa_mensual=TARIFA_MENSUAL,
    )
    adaptador = AdaptadorServicioEstacionamiento(servicio_real, repositorio)
    return adaptador, repositorio


def _cerrar_recursos(repositorio: RepositorioSQLite) -> None:
    if hasattr(repositorio, "cerrar"):
        repositorio.cerrar()
    else:
        motor = getattr(repositorio, "_RepositorioSQLite__motor", None)
        if motor is not None:
            motor.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description="Sistema de Gestión y Cobro de Estacionamiento")
    parser.add_argument(
        "--db",
        default=str(RUTA_BASE_DATOS),
        help="Ruta al archivo de base de datos SQLite (por defecto: estacionamiento.db)",
    )
    args = parser.parse_args()

    repositorio = None
    try:
        adaptador, repositorio = crear_servicio(args.db)
        app = AplicacionEstacionamiento(adaptador)

        def al_cerrar() -> None:
            app.destroy()

        app.protocol("WM_DELETE_WINDOW", al_cerrar)
        app.mainloop()
    finally:
        if repositorio is not None:
            _cerrar_recursos(repositorio)


if __name__ == "__main__":
    main()
