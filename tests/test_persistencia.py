"""Pruebas del repositorio SQLite y su integridad transaccional."""

import sqlite3
import unittest

from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

from dominio.cobros import Modalidad
from dominio.entidades import (
    Estadia,
    Pago,
    Suscripcion,
    Vehiculo,
)

from persistencia.repositorio import RepositorioSQLite


class TestPersistencia(unittest.TestCase):
    """Verifica las operaciones del repositorio SQLite."""

    def setUp(self):
        self.directorio = TemporaryDirectory()
        self.addCleanup(self.directorio.cleanup)

        self.ruta = (
            Path(self.directorio.name)
            / "estacionamiento_prueba.db"
        )

        self.repositorio = RepositorioSQLite(self.ruta)
        self.addCleanup(self.repositorio.cerrar)

        self.patente = "ABCD12"
        self.inicio = datetime(2026, 11, 1, 8, 0)

        self.vehiculo = Vehiculo(
            self.patente,
            "Usuario de prueba",
            "usuario@example.com",
        )

        self.repositorio.guardar_vehiculo(self.vehiculo)

    def crear_estadia(
        self,
        modalidad=Modalidad.MINUTO,
        ingreso=None,
        patente=None,
    ):
        estadia = Estadia(
            patente or self.patente,
            ingreso or self.inicio,
            modalidad,
        )

        self.repositorio.abrir_estadia(estadia)

        return estadia

    def cerrar_estadia(
        self,
        estadia,
        monto=3000,
    ):
        estadia.salida = (
            estadia.ingreso + timedelta(hours=1)
        )

        pago = None

        if estadia.modalidad != Modalidad.MENSUAL:
            pago = Pago(
                estadia,
                estadia.salida,
                monto,
            )

        self.repositorio.cerrar_estadia(estadia, pago)

        return estadia

    def crear_suscripcion(self, inicio=None):
        suscripcion = Suscripcion(
            self.patente,
            inicio or self.inicio,
        )

        pago = Pago(
            suscripcion,
            suscripcion.inicio,
            35000,
        )

        self.repositorio.guardar_contratacion(
            suscripcion,
            pago,
        )

        return suscripcion

    def bloquear_insercion_pagos(self):
        """Provoca un fallo real al insertar un pago."""

        conexion = sqlite3.connect(self.ruta)

        try:
            conexion.execute(
                """
                CREATE TRIGGER bloquear_pagos_prueba
                BEFORE INSERT ON pagos
                BEGIN
                    SELECT RAISE(
                        ABORT,
                        'Fallo de pago provocado por la prueba'
                    );
                END;
                """
            )

            conexion.commit()

        finally:
            conexion.close()

    def desbloquear_insercion_pagos(self):
        conexion = sqlite3.connect(self.ruta)

        try:
            conexion.execute(
                "DROP TRIGGER bloquear_pagos_prueba"
            )

            conexion.commit()

        finally:
            conexion.close()

    def test_registrar_y_buscar_vehiculo(self):
        recuperado = self.repositorio.buscar_vehiculo(
            " abcd12 "
        )

        self.assertIsNotNone(recuperado)
        self.assertEqual(recuperado.patente, self.patente)
        self.assertEqual(
            recuperado.responsable,
            self.vehiculo.responsable,
        )
        self.assertEqual(
            recuperado.contacto,
            self.vehiculo.contacto,
        )

    def test_buscar_vehiculo_inexistente(self):
        self.assertIsNone(
            self.repositorio.buscar_vehiculo("ZZZZ99")
        )

    def test_rechazar_patente_duplicada(self):
        duplicado = Vehiculo(
            " abcd12 ",
            "Otro usuario",
            "otro@example.com",
        )

        with self.assertRaises(ValueError):
            self.repositorio.guardar_vehiculo(duplicado)

    def test_vehiculo_recuperado_independiente(self):
        recuperado = self.repositorio.buscar_vehiculo(
            self.patente
        )

        recuperado.responsable = "Nombre modificado"

        original = self.repositorio.buscar_vehiculo(
            self.patente
        )

        self.assertEqual(
            original.responsable,
            self.vehiculo.responsable,
        )

    def test_listar_vehiculos_vacio(self):
        repositorio_vacio = RepositorioSQLite(":memory:")

        try:
            self.assertEqual(
                repositorio_vacio.listar_vehiculos(),
                [],
            )

        finally:
            repositorio_vacio.cerrar()

    def test_listar_vehiculos_registrados(self):
        segundo = Vehiculo(
            "EFGH34",
            "Segundo usuario",
            "segundo@example.com",
        )

        tercero = Vehiculo(
            "IJKL56",
            "Tercer usuario",
            "tercero@example.com",
        )

        self.repositorio.guardar_vehiculo(segundo)
        self.repositorio.guardar_vehiculo(tercero)

        resultado = self.repositorio.listar_vehiculos()

        self.assertEqual(len(resultado), 3)

        esperados = {
            vehiculo.patente: (
                vehiculo.responsable,
                vehiculo.contacto,
            )
            for vehiculo in (
                self.vehiculo,
                segundo,
                tercero,
            )
        }

        for vehiculo in resultado:
            self.assertIsInstance(vehiculo, Vehiculo)

        recuperados = {
            vehiculo.patente: (
                vehiculo.responsable,
                vehiculo.contacto,
            )
            for vehiculo in resultado
        }

        self.assertEqual(recuperados, esperados)

    def test_listar_vehiculos_ordenados_por_patente(self):
        for patente in ("ZZZZ99", "AAAA01"):
            self.repositorio.guardar_vehiculo(
                Vehiculo(
                    patente,
                    "Usuario de prueba",
                    "usuario@example.com",
                )
            )

        resultado = self.repositorio.listar_vehiculos()

        self.assertEqual(
            [vehiculo.patente for vehiculo in resultado],
            ["AAAA01", "ABCD12", "ZZZZ99"],
        )

    def test_listar_vehiculos_entidades_independientes(self):
        resultado = self.repositorio.listar_vehiculos()

        self.assertEqual(len(resultado), 1)

        recuperado = resultado[0]

        recuperado.responsable = "Nombre modificado"
        recuperado.contacto = "modificado@example.com"

        original = self.repositorio.buscar_vehiculo(
            self.patente
        )

        self.assertIsNotNone(original)

        self.assertEqual(
            original.responsable,
            self.vehiculo.responsable,
        )

        self.assertEqual(
            original.contacto,
            self.vehiculo.contacto,
        )

        self.assertIsNot(recuperado, original)

    def test_abrir_y_buscar_estadia_activa(self):
        self.crear_estadia()

        activa = self.repositorio.buscar_estadia_activa(
            " abcd12 "
        )

        self.assertIsNotNone(activa)
        self.assertEqual(activa.ingreso, self.inicio)
        self.assertIsNone(activa.salida)
        self.assertEqual(activa.modalidad, Modalidad.MINUTO)

    def test_rechazar_dos_estadias_activas(self):
        self.crear_estadia()

        with self.assertRaises(ValueError):
            self.crear_estadia(
                ingreso=self.inicio + timedelta(hours=1)
            )

        self.assertEqual(
            len(self.repositorio.listar_presentes()),
            1,
        )

    def test_rechazar_estadia_sin_vehiculo(self):
        with self.assertRaises(ValueError):
            self.crear_estadia(patente="ZZZZ99")

        self.assertEqual(
            self.repositorio.listar_estadias(),
            [],
        )

    def test_estadia_recuperada_independiente(self):
        self.crear_estadia()

        activa = self.repositorio.buscar_estadia_activa(
            self.patente
        )

        activa.salida = self.inicio + timedelta(hours=1)

        original = self.repositorio.buscar_estadia_activa(
            self.patente
        )

        self.assertIsNone(original.salida)

    def test_cerrar_estadia_y_registrar_pago(self):
        estadia = self.crear_estadia()
        self.cerrar_estadia(estadia)

        self.assertIsNone(
            self.repositorio.buscar_estadia_activa(
                self.patente
            )
        )

        cerradas = (
            self.repositorio.listar_estadias_cerradas()
        )

        pagos = self.repositorio.listar_pagos()

        self.assertEqual(len(cerradas), 1)
        self.assertEqual(len(pagos), 1)
        self.assertEqual(pagos[0].monto, 3000)
        self.assertEqual(pagos[0].fecha, estadia.salida)
        self.assertEqual(pagos[0].patente, self.patente)
        self.assertIsInstance(pagos[0].origen, Estadia)

    def test_rechazar_cierre_sin_pago_ordinario(self):
        estadia = self.crear_estadia()

        estadia.salida = self.inicio + timedelta(hours=1)

        with self.assertRaises(ValueError):
            self.repositorio.cerrar_estadia(
                estadia,
                None,
            )

        self.assertIsNotNone(
            self.repositorio.buscar_estadia_activa(
                self.patente
            )
        )

        self.assertEqual(self.repositorio.listar_pagos(), [])

    def test_rechazar_cierre_repetido(self):
        estadia = self.crear_estadia()
        self.cerrar_estadia(estadia)

        pago = Pago(
            estadia,
            estadia.salida,
            3000,
        )

        with self.assertRaises(ValueError):
            self.repositorio.cerrar_estadia(estadia, pago)

        self.assertEqual(
            len(self.repositorio.listar_pagos()),
            1,
        )

    def test_permitir_nueva_estadia_tras_cierre(self):
        estadia = self.crear_estadia()
        self.cerrar_estadia(estadia)

        self.crear_estadia(
            ingreso=self.inicio + timedelta(hours=2)
        )

        self.assertEqual(
            len(self.repositorio.listar_estadias()),
            2,
        )

        self.assertEqual(
            len(self.repositorio.listar_presentes()),
            1,
        )

    def test_guardar_suscripcion_y_pago(self):
        suscripcion = self.crear_suscripcion()

        suscripciones = (
            self.repositorio.listar_suscripciones(
                self.patente
            )
        )

        pagos = self.repositorio.listar_pagos()

        self.assertEqual(len(suscripciones), 1)
        self.assertEqual(len(pagos), 1)

        self.assertEqual(
            suscripciones[0].termino,
            suscripcion.inicio + timedelta(days=30),
        )

        self.assertEqual(pagos[0].monto, 35000)
        self.assertEqual(
            pagos[0].modalidad,
            Modalidad.MENSUAL,
        )
        self.assertIsInstance(
            pagos[0].origen,
            Suscripcion,
        )

    def test_rechazar_suscripcion_superpuesta(self):
        self.crear_suscripcion()

        with self.assertRaises(ValueError):
            self.crear_suscripcion(
                self.inicio + timedelta(days=15)
            )

        self.assertEqual(
            len(
                self.repositorio.listar_suscripciones(
                    self.patente
                )
            ),
            1,
        )

        self.assertEqual(
            len(self.repositorio.listar_pagos()),
            1,
        )

    def test_permitir_suscripciones_contiguas(self):
        primera = self.crear_suscripcion()

        self.crear_suscripcion(primera.termino)

        self.assertEqual(
            len(
                self.repositorio.listar_suscripciones(
                    self.patente
                )
            ),
            2,
        )

        self.assertEqual(
            len(self.repositorio.listar_pagos()),
            2,
        )

    def test_estadias_mensuales_sin_pago_adicional(self):
        self.crear_suscripcion()

        for dia in (1, 2):
            estadia = self.crear_estadia(
                modalidad=Modalidad.MENSUAL,
                ingreso=self.inicio + timedelta(days=dia),
            )

            self.cerrar_estadia(estadia)

        self.assertEqual(
            len(
                self.repositorio.listar_estadias_cerradas()
            ),
            2,
        )

        self.assertEqual(
            len(self.repositorio.listar_pagos()),
            1,
        )

        self.assertEqual(
            self.repositorio.listar_presentes(),
            [],
        )

    def test_filtrar_estadias(self):
        primera = self.crear_estadia()
        self.cerrar_estadia(primera)

        segunda = self.crear_estadia(
            modalidad=Modalidad.DIARIA,
            ingreso=self.inicio + timedelta(days=1),
        )

        self.cerrar_estadia(segunda, monto=4000)

        resultado = self.repositorio.listar_estadias(
            patente=" abcd12 ",
            modalidad="minuto",
            desde=self.inicio,
            hasta=self.inicio + timedelta(days=1),
        )

        self.assertEqual(len(resultado), 1)
        self.assertEqual(resultado[0].ingreso, self.inicio)
        self.assertEqual(
            resultado[0].modalidad,
            Modalidad.MINUTO,
        )

    def test_filtrar_pagos_y_limites_temporales(self):
        estadia = self.crear_estadia()
        self.cerrar_estadia(estadia)

        fecha_pago = estadia.salida

        self.assertEqual(
            self.repositorio.listar_pagos(
                hasta=fecha_pago
            ),
            [],
        )

        resultado = self.repositorio.listar_pagos(
            patente=" abcd12 ",
            modalidad="minuto",
            desde=fecha_pago,
            hasta=fecha_pago + timedelta(seconds=1),
        )

        self.assertEqual(len(resultado), 1)
        self.assertEqual(resultado[0].monto, 3000)

    def test_rechazar_periodo_invertido(self):
        desde = self.inicio + timedelta(days=1)
        hasta = self.inicio

        with self.assertRaises(ValueError):
            self.repositorio.listar_estadias(
                desde=desde,
                hasta=hasta,
            )

        with self.assertRaises(ValueError):
            self.repositorio.listar_pagos(
                desde=desde,
                hasta=hasta,
            )

    def test_rollback_cierre_estadia_si_falla_pago(self):
        estadia = self.crear_estadia()

        estadia.salida = self.inicio + timedelta(hours=1)

        pago = Pago(
            estadia,
            estadia.salida,
            3000,
        )

        self.bloquear_insercion_pagos()

        with self.assertRaises(ValueError) as error:
            self.repositorio.cerrar_estadia(
                estadia,
                pago,
            )

        self.assertIn(
            "Fallo de pago provocado",
            str(error.exception.__cause__),
        )

        activa = self.repositorio.buscar_estadia_activa(
            self.patente
        )

        self.assertIsNotNone(activa)
        self.assertIsNone(activa.salida)

        self.assertEqual(
            self.repositorio.listar_estadias_cerradas(),
            [],
        )

        self.assertEqual(
            self.repositorio.listar_pagos(),
            [],
        )

        self.desbloquear_insercion_pagos()

        self.repositorio.cerrar_estadia(estadia, pago)

        self.assertEqual(
            len(self.repositorio.listar_pagos()),
            1,
        )

    def test_rollback_suscripcion_si_falla_pago(self):
        suscripcion = Suscripcion(
            self.patente,
            self.inicio,
        )

        pago = Pago(
            suscripcion,
            self.inicio,
            35000,
        )

        self.bloquear_insercion_pagos()

        with self.assertRaises(ValueError) as error:
            self.repositorio.guardar_contratacion(
                suscripcion,
                pago,
            )

        self.assertIn(
            "Fallo de pago provocado",
            str(error.exception.__cause__),
        )

        self.assertEqual(
            self.repositorio.listar_suscripciones(
                self.patente
            ),
            [],
        )

        self.assertEqual(
            self.repositorio.listar_pagos(),
            [],
        )

        self.desbloquear_insercion_pagos()

        self.repositorio.guardar_contratacion(
            suscripcion,
            pago,
        )

        self.assertEqual(
            len(
                self.repositorio.listar_suscripciones(
                    self.patente
                )
            ),
            1,
        )

        self.assertEqual(
            len(self.repositorio.listar_pagos()),
            1,
        )

    def test_persistencia_despues_de_reabrir(self):
        self.crear_suscripcion()

        estadia = self.crear_estadia()
        self.cerrar_estadia(estadia)

        self.crear_estadia(
            modalidad=Modalidad.MENSUAL,
            ingreso=self.inicio + timedelta(days=1),
        )

        self.repositorio.cerrar()

        reabierto = RepositorioSQLite(self.ruta)

        try:
            vehiculo = reabierto.buscar_vehiculo(
                self.patente
            )

            self.assertIsNotNone(vehiculo)
            self.assertEqual(vehiculo.patente, self.patente)

            self.assertEqual(
                len(reabierto.listar_estadias()),
                2,
            )

            self.assertEqual(
                len(reabierto.listar_estadias_cerradas()),
                1,
            )

            self.assertEqual(
                len(reabierto.listar_presentes()),
                1,
            )

            self.assertEqual(
                len(
                    reabierto.listar_suscripciones(
                        self.patente
                    )
                ),
                1,
            )

            pagos = reabierto.listar_pagos()

            self.assertEqual(len(pagos), 2)

            self.assertEqual(
                sum(pago.monto for pago in pagos),
                38000,
            )

        finally:
            reabierto.cerrar()


if __name__ == "__main__":
    unittest.main()
