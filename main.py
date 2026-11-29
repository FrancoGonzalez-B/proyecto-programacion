from interfaz.app_tkinter import AplicacionEstacionamiento
from interfaz.servicio_simulado import ServicioEstacionamientoSimulado


USAR_SERVICIO_SIMULADO = True


def crear_servicio():
    if USAR_SERVICIO_SIMULADO:
        return ServicioEstacionamientoSimulado()


    raise NotImplementedError("El servicio real aún no ha sido conectado en main.py.")


if __name__ == "__main__":
    servicio = crear_servicio()
    app = AplicacionEstacionamiento(servicio)
    app.mainloop()
