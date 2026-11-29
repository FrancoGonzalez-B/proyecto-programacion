from interfaz.app_tkinter import AplicacionEstacionamiento
from interfaz.servicio_simulado import ServicioEstacionamientoSimulado

# ==============================================================================
# PUNTO DE CONEXIÓN ÚNICO (INTERFAZ <-> SERVICIO REAL)
# Cambiar USAR_SERVICIO_SIMULADO = False cuando se integre el servicio con BD.
# ==============================================================================
USAR_SERVICIO_SIMULADO = True


def crear_servicio():
    if USAR_SERVICIO_SIMULADO:
        return ServicioEstacionamientoSimulado()

    # Descomentar al integrar con Integrante 1 (lógica) e Integrante 2 (SQLAlchemy):
    # from persistencia.repositorio_sqlite import RepositorioSQLite
    # from negocio.servicio_estacionamiento import ServicioEstacionamiento
    # repo = RepositorioSQLite("sqlite:///estacionamiento.db")
    # return ServicioEstacionamiento(repo)
    raise NotImplementedError("El servicio real aún no ha sido conectado en main.py.")


if __name__ == "__main__":
    servicio = crear_servicio()
    app = AplicacionEstacionamiento(servicio)
    app.mainloop()