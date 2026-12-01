"""Pruebas de actualización y eliminación de vehículos."""

import unittest
from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

from dominio.cobros import Modalidad
from interfaz.adaptador_servicio import AdaptadorServicioEstacionamiento
from persistencia.repositorio import RepositorioSQLite
from servicios.estacionamiento import ServicioEstacionamiento
from servicios.repositorio import RepositorioEnMemoria


class CasosCRUD:
    def setUp(self):
        self.repo = self.crear_repositorio()

        self.servicio = ServicioEstacionamiento(
            self.repo,
            tarifa_minuto=50,
            tarifa_diaria=4000,
            tarifa_mensual=35000,
        )

        self.fecha = datetime(2026, 12, 1, 12, 0)

        self.servicio.registrar_vehiculo(
            "BCDF12",
            "Pedro Silva",
            "912345678",
        )

    def actualizar(
        self,
        patente="BCDF12",
        responsable="Pedro Rojas",
        contacto="987654321",
    ):
        return self.servicio.actualizar_vehiculo(
            "BCDF12",
            patente,
            responsable,
            contacto,
        )

    def test_actualizar_registro_completo(self):
        actualizado = self.actualizar("BCDG12")

        self.assertEqual(actualizado.patente, "BCDG12")
        self.assertEqual(actualizado.responsable, "Pedro Rojas")
        self.assertEqual(actualizado.contacto, "987654321")

        self.assertIsNone(
            self.repo.buscar_vehiculo("BCDF12")
        )

        guardado = self.servicio.consultar_vehiculo("BCDG12")

        self.assertEqual(guardado.responsable, "Pedro Rojas")
        self.assertEqual(guardado.contacto, "987654321")

    def test_normalizar_patente_durante_edicion(self):
        actualizado = self.servicio.actualizar_vehiculo(
            "bc-df-12",
            "bc-dg-12",
            "Pedro Rojas",
            "987654321",
        )

        self.assertEqual(actualizado.patente, "BCDG12")

    def test_rechazar_patente_invalida(self):
        with self.assertRaises(ValueError):
            self.actualizar("GIU2")

        self.assertEqual(
            self.servicio.consultar_vehiculo(
                "BCDF12"
            ).responsable,
            "Pedro Silva",
        )

    def test_rechazar_patente_duplicada(self):
        self.servicio.registrar_vehiculo(
            "BCDG12",
            "Ana Torres",
            "911111111",
        )

        with self.assertRaises(ValueError):
            self.actualizar("BCDG12")

        self.assertEqual(
            self.servicio.consultar_vehiculo(
                "BCDF12"
            ).responsable,
            "Pedro Silva",
        )

        self.assertEqual(
            self.servicio.consultar_vehiculo(
                "BCDG12"
            ).responsable,
            "Ana Torres",
        )

    def test_rechazar_responsable_vacio(self):
        with self.assertRaises(ValueError):
            self.actualizar(responsable="")

    def test_rechazar_contacto_vacio(self):
        with self.assertRaises(ValueError):
            self.actualizar(contacto="")

    def test_actualizar_vehiculo_inexistente(self):
        with self.assertRaises(ValueError):
            self.servicio.actualizar_vehiculo(
                "BCDF99",
                "BCDF98",
                "Ana Torres",
                "911111111",
            )

    def test_eliminar_vehiculo_sin_historial(self):
        self.servicio.eliminar_vehiculo("bc-df-12")

        self.assertIsNone(
            self.repo.buscar_vehiculo("BCDF12")
        )

    def test_eliminar_vehiculo_inexistente(self):
        with self.assertRaises(ValueError):
            self.servicio.eliminar_vehiculo("BCDF99")

    def test_proteger_estadia_activa(self):
        self.servicio.registrar_ingreso(
            "BCDF12",
            self.fecha,
            Modalidad.MINUTO,
        )

        with self.assertRaises(ValueError):
            self.servicio.eliminar_vehiculo("BCDF12")

        with self.assertRaises(ValueError):
            self.actualizar("BCDG12")

        self.assertIsNotNone(
            self.repo.buscar_estadia_activa("BCDF12")
        )

    def test_actualizar_contacto_con_estadia_activa(self):
        self.servicio.registrar_ingreso(
            "BCDF12",
            self.fecha,
            Modalidad.MINUTO,
        )

        self.actualizar()

        guardado = self.servicio.consultar_vehiculo("BCDF12")

        self.assertEqual(guardado.responsable, "Pedro Rojas")
        self.assertEqual(guardado.contacto, "987654321")

        self.assertIsNotNone(
            self.repo.buscar_estadia_activa("BCDF12")
        )

    def test_proteger_estadia_finalizada_y_pago(self):
        self.servicio.registrar_ingreso(
            "BCDF12",
            self.fecha,
            Modalidad.MINUTO,
        )

        resultado = self.servicio.registrar_salida(
            "BCDF12",
            self.fecha + timedelta(seconds=70),
        )

        self.assertEqual(resultado.monto, 100)

        with self.assertRaises(ValueError):
            self.servicio.eliminar_vehiculo("BCDF12")

        with self.assertRaises(ValueError):
            self.actualizar("BCDG12")

        self.actualizar()

        pagos = self.repo.listar_pagos()

        self.assertEqual(len(pagos), 1)
        self.assertEqual(pagos[0].monto, 100)
        self.assertEqual(pagos[0].patente, "BCDF12")

    def test_proteger_suscripcion_y_pago(self):
        self.servicio.contratar_suscripcion(
            "BCDF12",
            self.fecha,
            self.fecha,
        )

        with self.assertRaises(ValueError):
            self.servicio.eliminar_vehiculo("BCDF12")

        with self.assertRaises(ValueError):
            self.actualizar("BCDG12")

        self.actualizar()

        suscripciones = self.repo.listar_suscripciones(
            "BCDF12"
        )

        pagos = self.repo.listar_pagos()

        self.assertEqual(len(suscripciones), 1)
        self.assertEqual(len(pagos), 1)
        self.assertEqual(pagos[0].monto, 35000)


class TestCRUDEnMemoria(CasosCRUD, unittest.TestCase):
    def crear_repositorio(self):
        return RepositorioEnMemoria()


class TestCRUDSQLite(CasosCRUD, unittest.TestCase):
    def crear_repositorio(self):
        directorio = TemporaryDirectory()
        self.addCleanup(directorio.cleanup)

        self.ruta = Path(directorio.name) / "crud.db"

        repo = RepositorioSQLite(self.ruta)
        self.addCleanup(repo.cerrar)

        return repo

    def test_persistencia_despues_de_reiniciar(self):
        self.actualizar("BCDG12")

        self.servicio.registrar_vehiculo(
            "BCDF34",
            "Ana Torres",
            "911111111",
        )

        self.servicio.eliminar_vehiculo("BCDF34")

        self.repo.cerrar()

        reabierto = RepositorioSQLite(self.ruta)

        try:
            guardado = reabierto.buscar_vehiculo("BCDG12")

            self.assertIsNotNone(guardado)
            self.assertEqual(
                guardado.responsable,
                "Pedro Rojas",
            )
            self.assertEqual(
                guardado.contacto,
                "987654321",
            )

            self.assertIsNone(
                reabierto.buscar_vehiculo("BCDF12")
            )

            self.assertIsNone(
                reabierto.buscar_vehiculo("BCDF34")
            )
        finally:
            reabierto.cerrar()

    def test_integracion_crud_adaptador(self):
        adaptador = AdaptadorServicioEstacionamiento(
            self.servicio,
            self.repo,
        )

        actualizado = adaptador.actualizar_vehiculo(
            "BCDF12",
            "BCDG12",
            "Pedro Rojas",
            "987654321",
            "pedro@ejemplo.cl",
        )

        self.assertEqual(
            actualizado,
            {
                "patente": "BCDG12",
                "nombre_responsable": "Pedro Rojas",
                "telefono": "987654321",
                "correo": "pedro@ejemplo.cl",
            },
        )

        self.assertEqual(
            adaptador.consultar_vehiculos("BCDF12"),
            [],
        )

        self.assertEqual(
            len(adaptador.consultar_vehiculos("BCDG12")),
            1,
        )

        adaptador.eliminar_vehiculo("BCDG12")

        self.assertEqual(
            adaptador.consultar_vehiculos("BCDG12"),
            [],
        )

    def test_adaptador_rechaza_correo_invalido(self):
        adaptador = AdaptadorServicioEstacionamiento(
            self.servicio,
            self.repo,
        )

        with self.assertRaises(ValueError):
            adaptador.actualizar_vehiculo(
                "BCDF12",
                "BCDF12",
                "Pedro Rojas",
                "987654321",
                "correo-invalido",
            )

        self.assertEqual(
            self.servicio.consultar_vehiculo(
                "BCDF12"
            ).responsable,
            "Pedro Silva",
        )


if __name__ == "__main__":
    unittest.main()
