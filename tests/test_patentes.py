"""Pruebas de validacion estructural de patentes chilenas."""

import unittest

from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from dominio.entidades import Vehiculo, normalizar_patente
from persistencia.database import Base
from persistencia.modelos import Vehiculo as ModeloVehiculo


class TestPatentesDominio(unittest.TestCase):
    """Comprueba la validacion y normalizacion del dominio."""

    def test_formato_automovil_historico(self):
        self.assertEqual(normalizar_patente("AB1234"), "AB1234")

    def test_formato_automovil_moderno(self):
        self.assertEqual(normalizar_patente("BCDF12"), "BCDF12")

    def test_formato_motocicleta_historico(self):
        self.assertEqual(normalizar_patente("BC123"), "BC123")

    def test_formato_motocicleta_sucesivo(self):
        self.assertEqual(normalizar_patente("BCD12"), "BCD12")

    def test_normalizar_minusculas(self):
        self.assertEqual(normalizar_patente("bcdf12"), "BCDF12")

    def test_normalizar_espacios_exteriores(self):
        self.assertEqual(normalizar_patente(" BCDF12 "), "BCDF12")

    def test_normalizar_separadores(self):
        for patente in ("BC-DF-12", "BC.DF.12", "BC DF 12"):
            with self.subTest(patente=patente):
                self.assertEqual(
                    normalizar_patente(patente),
                    "BCDF12",
                )

    def test_rechazar_patente_giu2(self):
        with self.assertRaises(ValueError):
            normalizar_patente("GIU2")

    def test_rechazar_formatos_invalidos(self):
        patentes = (
            "123456",
            "ABCDEF",
            "A12345",
            "BCDF123",
            "BCDF",
            "BC@DF12",
            "BCDF12!",
            "12BCDF",
        )

        for patente in patentes:
            with self.subTest(patente=patente):
                with self.assertRaises(ValueError):
                    normalizar_patente(patente)

    def test_rechazar_patentes_vacias(self):
        for patente in ("", "   "):
            with self.subTest(patente=patente):
                with self.assertRaises(ValueError):
                    normalizar_patente(patente)

    def test_rechazar_tipos_invalidos(self):
        for patente in (None, 123456, True, []):
            with self.subTest(patente=patente):
                with self.assertRaises(ValueError):
                    normalizar_patente(patente)

    def test_vehiculo_rechaza_patente_invalida(self):
        with self.assertRaises(ValueError):
            Vehiculo(
                "GIU2",
                "Usuario de prueba",
                "usuario@ejemplo.cl",
            )

    def test_vehiculo_normaliza_patente(self):
        vehiculo = Vehiculo(
            "bc-df-12",
            "Usuario de prueba",
            "usuario@ejemplo.cl",
        )

        self.assertEqual(vehiculo.patente, "BCDF12")


class TestPatentesORM(unittest.TestCase):
    """Comprueba las restricciones de formato en SQLite."""

    def setUp(self):
        self.motor = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(self.motor)
        self.sesion = Session(self.motor)

    def tearDown(self):
        self.sesion.close()
        self.motor.dispose()

    def guardar_vehiculo(self, patente):
        vehiculo = ModeloVehiculo(
            patente=patente,
            responsable="Usuario de prueba",
            contacto="usuario@ejemplo.cl",
        )

        self.sesion.add(vehiculo)
        self.sesion.commit()

    def test_orm_acepta_formatos_validos(self):
        for patente in ("BCDF12", "AB1234", "BCD12", "BC123"):
            with self.subTest(patente=patente):
                self.guardar_vehiculo(patente)

                vehiculo = self.sesion.get(
                    ModeloVehiculo,
                    patente,
                )

                self.assertIsNotNone(vehiculo)

    def test_orm_rechaza_patente_giu2(self):
        with self.assertRaises(IntegrityError):
            self.guardar_vehiculo("GIU2")

        self.sesion.rollback()

    def test_orm_rechaza_formatos_invalidos(self):
        for patente in ("123456", "ABCDEF", "BCDF123", "BC@DF12"):
            with self.subTest(patente=patente):
                with self.assertRaises(IntegrityError):
                    self.guardar_vehiculo(patente)

                self.sesion.rollback()

    def test_orm_rechaza_patentes_no_normalizadas(self):
        for patente in ("bcdf12", " BCDF12 ", "BC-DF-12"):
            with self.subTest(patente=patente):
                with self.assertRaises(IntegrityError):
                    self.guardar_vehiculo(patente)

                self.sesion.rollback()

    def test_orm_rechaza_patente_vacia(self):
        with self.assertRaises(IntegrityError):
            self.guardar_vehiculo("")

        self.sesion.rollback()

    def test_orm_permite_guardar_despues_de_rollback(self):
        with self.assertRaises(IntegrityError):
            self.guardar_vehiculo("GIU2")

        self.sesion.rollback()

        self.guardar_vehiculo("BCDF12")

        vehiculo = self.sesion.get(
            ModeloVehiculo,
            "BCDF12",
        )

        self.assertIsNotNone(vehiculo)


if __name__ == "__main__":
    unittest.main()
