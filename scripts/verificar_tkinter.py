"""Reproduce los nueve casos del enunciado con Tkinter y una base SQLite temporal."""

from contextlib import contextmanager
from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from interfaz.app_tkinter import AplicacionEstacionamiento
from main import crear_servicio


@contextmanager
def abrir_aplicacion(ruta):
    adaptador, repositorio = crear_servicio(ruta)
    try:
        aplicacion = AplicacionEstacionamiento(adaptador)
        try:
            aplicacion.withdraw()
            yield aplicacion, adaptador
        finally:
            aplicacion.destroy()
    finally:
        repositorio.cerrar()


def poner(campo, valor):
    campo.delete(0, "end")
    if isinstance(valor, datetime):
        valor = valor.strftime("%Y-%m-%d %H:%M:%S")
    campo.insert(0, valor)


def filas(tabla):
    return [tabla.item(fila, "values") for fila in tabla.get_children()]


def registrar(app, patente):
    poner(app.ent_veh_patente, patente)
    poner(app.ent_veh_nombre, "Ana Pérez")
    poner(app.ent_veh_telefono, "12345678")
    app._accion_registrar_vehiculo()


def ingresar(app, patente, momento, modalidad="minuto"):
    poner(app.ent_ing_patente, patente)
    poner(app.ent_ing_fecha, momento)
    app.cmb_ing_modalidad.set(modalidad)
    app._accion_registrar_ingreso()


def salir(app, patente, momento):
    poner(app.ent_sal_patente, patente)
    poner(app.ent_sal_fecha, momento)
    app._accion_registrar_salida()


def verificar_casos():
    inicio = datetime(2026, 11, 1, 8)
    termino = inicio + timedelta(days=30)
    with TemporaryDirectory() as directorio, patch(
        "interfaz.app_tkinter.messagebox.showinfo"
    ) as confirmacion, patch("interfaz.app_tkinter.messagebox.showerror") as error:
        ruta = Path(directorio) / "verificacion.db"
        with abrir_aplicacion(ruta) as (app, adaptador):
            registrar(app, "AA1122")
            ingresar(app, "AA1122", inicio)
            assert [fila[1] for fila in filas(app.tree_presentes)] == ["AA1122"]
            salir(app, "AA1122", inicio + timedelta(seconds=70))
            assert not filas(app.tree_presentes)
            assert "Monto cobrado: $100" in confirmacion.call_args.args[1]
            assert "0:01:10" in confirmacion.call_args.args[1]
            assert adaptador.obtener_pagos()[0]["monto"] == 100
            print("Casos 1 y 2: entrada, salida y $100 por 70 segundos")

            for patente, duracion, monto in (
                ("BB1122", timedelta(days=1), "$4.000"),
                ("CC1122", timedelta(days=1, minutes=1), "$8.000"),
            ):
                registrar(app, patente)
                ingresar(app, patente, inicio, "diaria")
                salir(app, patente, inicio + duracion)
                assert f"Monto cobrado: {monto}" in confirmacion.call_args.args[1]
            print("Caso 3: $4.000 por 24 horas y $8.000 por 24 horas y un minuto")

            registrar(app, "DD1122")
            poner(app.ent_susc_patente, "DD1122")
            poner(app.ent_susc_inicio, inicio)
            app._accion_contratar_suscripcion()
            ingresar(app, "DD1122", inicio)
            salir(app, "DD1122", inicio + timedelta(minutes=2))
            ingresar(app, "DD1122", termino - timedelta(minutes=1))
            salir(app, "DD1122", termino + timedelta(minutes=1))
            assert "Monto cobrado: $0" in confirmacion.call_args.args[1]
            pagos_mensuales = [p for p in adaptador.obtener_pagos() if p["modalidad"] == "mensual"]
            assert len(pagos_mensuales) == 1 and pagos_mensuales[0]["monto"] == 35000
            print("Caso 4: cobertura mensual incluso al salir después del vencimiento")

            ingresar(app, "DD1122", termino, "diaria")
            assert adaptador.obtener_vehiculos_presentes()[0]["modalidad"] == "diaria"
            print("Caso 5: entrada diaria al vencimiento exacto")

            error.assert_not_called()
            ingresar(app, "DD1122", termino, "diaria")
            assert "estadía activa" in error.call_args.args[1]
            assert len(filas(app.tree_presentes)) == 1
            print("Caso 6: rechazo de ingreso duplicado")

            app._generar_reporte()
            assert "$35.000 (1 pagos)" in app.lbl_rep_mensual.cget("text")
            assert "$47.100 (4 pagos)" in app.lbl_rep_total.cget("text")
            print("Caso 8: un solo pago mensual de $35.000, total $47.100")

            registrar(app, "")
            assert "patente" in error.call_args.args[1].lower()
            salir(app, "DD1122", termino - timedelta(seconds=1))
            assert "anterior" in error.call_args.args[1]
            assert app.winfo_exists() and len(filas(app.tree_presentes)) == 1
            print("Caso 9: mensajes de validación y la ventana sigue operativa")

        with abrir_aplicacion(ruta) as (app, adaptador):
            assert len(adaptador.consultar_vehiculos()) == 4
            assert len(filas(app.tree_presentes)) == 1
            assert len(filas(app.tree_estadias)) == 6
            assert len(filas(app.tree_pagos)) == 4
            print("Caso 7: historial, pagos y presentes tras reabrir SQLite")


if __name__ == "__main__":
    verificar_casos()
