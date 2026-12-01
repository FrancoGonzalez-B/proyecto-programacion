import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from interfaz.adaptador_servicio import AdaptadorServicioEstacionamiento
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

                adaptador.contratar_suscripcion("AA1122", datetime(2026, 11, 1, 8, 0))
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
                motor = getattr(repo, "_RepositorioSQLite__motor", None)
                if motor is not None:
                    motor.dispose()


if __name__ == "__main__":
    unittest.main()
