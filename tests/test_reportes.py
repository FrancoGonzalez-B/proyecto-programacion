import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import Mock, patch

from interfaz.adaptador_servicio import AdaptadorServicioEstacionamiento
from interfaz.app_tkinter import AplicacionEstacionamiento
from persistencia.repositorio import RepositorioSQLite
from reportes.procesador_reportes import (
    filtrar_estadias,
    filtrar_pagos,
    resumir_recaudacion,
    transformar_estadias_a_filas,
    transformar_pagos_a_filas,
)
from servicios.estacionamiento import ServicioEstacionamiento


class TestReportesYAdaptador(unittest.TestCase):
    def crear_adaptador(self) -> AdaptadorServicioEstacionamiento:
        directorio = tempfile.TemporaryDirectory()
        self.addCleanup(directorio.cleanup)
        repo = RepositorioSQLite(Path(directorio.name) / "test.db")
        self.addCleanup(repo.cerrar)
        servicio = ServicioEstacionamiento(repo, tarifa_minuto=50, tarifa_diaria=4000, tarifa_mensual=35000)
        return AdaptadorServicioEstacionamiento(servicio, repo)

    def test_contacto_solo_correo_o_solo_telefono(self) -> None:
        adaptador = self.crear_adaptador()
        adaptador.registrar_vehiculo("AA1122", "Ana Perez", "", "ana@example.com")
        adaptador.registrar_vehiculo("BB1122", "Luis Soto", "12345678")

        ana, luis = adaptador.consultar_vehiculos()
        self.assertEqual((ana["telefono"], ana["correo"]), ("", "ana@example.com"))
        self.assertEqual((luis["telefono"], luis["correo"]), ("12345678", ""))
        with self.assertRaisesRegex(ValueError, "teléfono o un correo"):
            adaptador.registrar_vehiculo("CC1122", "Sin contacto", " ", "")
        with self.assertRaisesRegex(ValueError, "correo de contacto"):
            adaptador.registrar_vehiculo("CC1122", "Correo inválido", "12345678", "ejemplo")

    def test_interfaz_rechaza_periodo_invertido(self) -> None:
        acciones = (
            ("hist", AplicacionEstacionamiento._refrescar_historiales),
            ("rep", AplicacionEstacionamiento._generar_reporte),
        )
        for prefijo, accion in acciones:
            with self.subTest(vista=prefijo):
                ventana = Mock()
                getattr(ventana, f"ent_{prefijo}_desde").get.return_value = "2026-11-30 12:00"
                getattr(ventana, f"ent_{prefijo}_hasta").get.return_value = "2026-11-29 12:00"
                with patch("interfaz.app_tkinter.messagebox.showerror") as aviso:
                    accion(ventana)

                aviso.assert_called_once()
                self.assertIn("Desde debe ser anterior o igual", aviso.call_args.args[1])
                self.assertEqual(ventana.servicio.mock_calls, [])

    def test_pago_mensual_se_registra_al_contratar(self) -> None:
        adaptador = self.crear_adaptador()
        adaptador.registrar_vehiculo("AA1122", "Ana Perez", "12345678")

        antes = datetime.now()
        inicio = antes + timedelta(days=7)
        adaptador.contratar_suscripcion("AA1122", inicio)
        despues = datetime.now()

        pago, = adaptador.obtener_pagos()
        self.assertLessEqual(antes, pago["fecha_pago"])
        self.assertLessEqual(pago["fecha_pago"], despues)
        self.assertEqual(pago["monto"], 35000)

    def test_historial_muestra_pago_de_cada_estadia_y_duracion_real(self) -> None:
        adaptador = self.crear_adaptador()
        adaptador.registrar_vehiculo("AA1122", "Ana Perez", "12345678")
        ingreso = datetime(2026, 11, 1, 8, 0)

        for segundos in (30, 70):
            adaptador.registrar_ingreso("AA1122", "minuto", ingreso)
            adaptador.registrar_salida("AA1122", ingreso + timedelta(seconds=segundos))

        estadias = adaptador.obtener_historial_estadias()
        self.assertEqual([e["monto_cobrado"] for e in estadias], [50, 100])
        self.assertEqual([e["duracion_texto"] for e in estadias], ["0:00:30", "0:01:10"])

    def test_pureza_y_limites_exclusivos(self) -> None:
        pagos_originales = [
            {"id_pago": "#1", "patente": "ABCD12", "modalidad": "mensual", "fecha_pago": datetime(2026, 11, 1, 8, 0), "monto": 35000},
            {"id_pago": "#2", "patente": "EFGH34", "modalidad": "minuto", "fecha_pago": datetime(2026, 11, 10, 12, 0), "monto": 100},
            {"id_pago": "#3", "patente": "IJKL56", "modalidad": "diaria", "fecha_pago": datetime(2026, 11, 20, 9, 0), "monto": 4000},
        ]
        copia = [dict(p) for p in pagos_originales]

        filtrados = filtrar_pagos(
            pagos_originales,
            fecha_inicio=datetime(2026, 11, 10, 12, 0),
            fecha_fin=datetime(2026, 11, 20, 9, 0),
        )
        self.assertEqual(len(filtrados), 1)
        self.assertEqual(filtrados[0]["patente"], "EFGH34")
        self.assertEqual(pagos_originales, copia)

    def test_pago_mensual_unico_en_recaudacion(self) -> None:
        pagos = [
            {"id_pago": "#1", "patente": "ABCD12", "modalidad": "mensual", "fecha_pago": datetime(2026, 11, 1, 8, 0), "monto": 35000},
            {"id_pago": "#1", "patente": "ABCD12", "modalidad": "mensual", "fecha_pago": datetime(2026, 11, 1, 8, 0), "monto": 35000},
            {"id_pago": "#2", "patente": "EFGH34", "modalidad": "minuto", "fecha_pago": datetime(2026, 11, 2, 10, 0), "monto": 100},
        ]
        resumen = resumir_recaudacion(pagos)
        self.assertEqual(resumen["total_general"], 35100)
        self.assertEqual(resumen["por_modalidad"]["mensual"]["cantidad"], 1)
        self.assertEqual(resumen["por_modalidad"]["mensual"]["monto"], 35000)

    def test_integracion_adaptador_con_sqlite_real(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            ruta_db = Path(tmpdir) / "test_int.db"
            repo = RepositorioSQLite(ruta_db)
            try:
                srv = ServicioEstacionamiento(repo, tarifa_minuto=50, tarifa_diaria=4000, tarifa_mensual=35000)
                adaptador = AdaptadorServicioEstacionamiento(srv, repo)

                adaptador.registrar_vehiculo("AA1122", "Ana Perez", "+56912345678", "ana@uct.cl")
                vehs = adaptador.consultar_vehiculos("AA11", fecha_referencia=datetime(2026, 11, 5, 10, 0))
                self.assertEqual(len(vehs), 1)
                self.assertEqual(vehs[0]["telefono"], "+56912345678")
                self.assertEqual(vehs[0]["correo"], "ana@uct.cl")

                inicio = datetime(2026, 11, 1, 8, 0)
                adaptador.contratar_suscripcion("AA1122", inicio, fecha_pago=inicio)
                adaptador.registrar_ingreso("AA1122", None, datetime(2026, 11, 5, 9, 0))
                res_sal = adaptador.registrar_salida("AA1122", datetime(2026, 11, 5, 11, 0))
                self.assertEqual(res_sal["modalidad"], "mensual")
                self.assertEqual(res_sal["monto_cobrado"], 0)

                estadias = adaptador.obtener_historial_estadias()
                pagos = adaptador.obtener_pagos()
                self.assertEqual(len(transformar_estadias_a_filas(estadias)), 1)
                self.assertEqual(len(transformar_pagos_a_filas(pagos)), 1)
                self.assertEqual(resumir_recaudacion(pagos)["total_general"], 35000)
            finally:
                repo.cerrar()


if __name__ == "__main__":
    unittest.main()
