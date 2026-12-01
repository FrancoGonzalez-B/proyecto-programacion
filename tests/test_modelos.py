"""Pruebas de integridad de los modelos de persistencia."""

import unittest
from datetime import datetime, timedelta

from sqlalchemy import inspect, select
from sqlalchemy.exc import IntegrityError

from persistencia.database import (
    crear_motor,
    crear_fabrica_sesiones,
    inicializar_base_datos,
)
from persistencia.modelos import (
    Vehiculo,
    Estadia,
    Suscripcion,
    Pago,
)


class TestModelos(unittest.TestCase):
    """Verifica las restricciones de la base de datos."""

    def setUp(self):
        self.motor = crear_motor(":memory:")
        inicializar_base_datos(self.motor)

        self.FabricaSesion = crear_fabrica_sesiones(
            self.motor
        )

        self.fecha = datetime(2026, 11, 29, 9, 0)

        with self.FabricaSesion.begin() as sesion:
            sesion.add(
                Vehiculo(
                    patente="ABCD12",
                    responsable="Usuario de prueba",
                    contacto="123456789",
                )
            )

    def tearDown(self):
        self.motor.dispose()

    def crear_estadia(self, cerrada=False):
        with self.FabricaSesion.begin() as sesion:
            estadia = Estadia(
                patente="ABCD12",
                ingreso=self.fecha,
                modalidad="minuto",
                salida=(
                    self.fecha + timedelta(hours=1)
                    if cerrada
                    else None
                ),
            )

            sesion.add(estadia)
            sesion.flush()

            return estadia.id

    def crear_suscripcion(self):
        with self.FabricaSesion.begin() as sesion:
            suscripcion = Suscripcion(
                patente="ABCD12",
                inicio=self.fecha,
                termino=self.fecha + timedelta(days=30),
            )

            sesion.add(suscripcion)
            sesion.flush()

            return suscripcion.id

    def test_creacion_automatica_de_tablas(self):
        tablas = inspect(self.motor).get_table_names()

        self.assertEqual(
            set(tablas),
            {
                "vehiculos",
                "estadias",
                "suscripciones",
                "pagos",
            },
        )

    def test_claves_foraneas_habilitadas(self):
        with self.motor.connect() as conexion:
            resultado = conexion.exec_driver_sql(
                "PRAGMA foreign_keys"
            ).scalar_one()

            self.assertEqual(resultado, 1)

    def test_patente_duplicada_rechazada(self):
        with self.assertRaises(IntegrityError):
            with self.FabricaSesion.begin() as sesion:
                sesion.add(
                    Vehiculo(
                        patente="ABCD12",
                        responsable="Otro usuario",
                        contacto="987654321",
                    )
                )

    def test_patente_no_normalizada_rechazada(self):
        with self.assertRaises(IntegrityError):
            with self.FabricaSesion.begin() as sesion:
                sesion.add(
                    Vehiculo(
                        patente=" abcd12 ",
                        responsable="Usuario",
                        contacto="123456789",
                    )
                )

    def test_patente_vacia_rechazada(self):
        with self.assertRaises(IntegrityError):
            with self.FabricaSesion.begin() as sesion:
                sesion.add(
                    Vehiculo(
                        patente="",
                        responsable="Usuario",
                        contacto="123456789",
                    )
                )

    def test_estadia_sin_vehiculo_rechazada(self):
        with self.assertRaises(IntegrityError):
            with self.FabricaSesion.begin() as sesion:
                sesion.add(
                    Estadia(
                        patente="ZZZZ99",
                        ingreso=self.fecha,
                        modalidad="minuto",
                    )
                )

    def test_dos_estadias_activas_rechazadas(self):
        self.crear_estadia()

        with self.assertRaises(IntegrityError):
            with self.FabricaSesion.begin() as sesion:
                sesion.add(
                    Estadia(
                        patente="ABCD12",
                        ingreso=self.fecha + timedelta(hours=1),
                        modalidad="minuto",
                    )
                )

    def test_nueva_estadia_despues_de_cerrar_anterior(self):
        self.crear_estadia(cerrada=True)

        with self.FabricaSesion.begin() as sesion:
            sesion.add(
                Estadia(
                    patente="ABCD12",
                    ingreso=self.fecha + timedelta(hours=2),
                    modalidad="diaria",
                )
            )

        with self.FabricaSesion() as sesion:
            estadias = sesion.scalars(
                select(Estadia)
            ).all()

            activas = [
                estadia
                for estadia in estadias
                if estadia.salida is None
            ]

            self.assertEqual(len(estadias), 2)
            self.assertEqual(len(activas), 1)

    def test_modalidad_invalida_rechazada(self):
        with self.assertRaises(IntegrityError):
            with self.FabricaSesion.begin() as sesion:
                sesion.add(
                    Estadia(
                        patente="ABCD12",
                        ingreso=self.fecha,
                        modalidad="invalida",
                    )
                )

    def test_salida_anterior_al_ingreso_rechazada(self):
        with self.assertRaises(IntegrityError):
            with self.FabricaSesion.begin() as sesion:
                sesion.add(
                    Estadia(
                        patente="ABCD12",
                        ingreso=self.fecha,
                        salida=self.fecha - timedelta(hours=1),
                        modalidad="minuto",
                    )
                )

    def test_suscripcion_con_fechas_invalidas(self):
        with self.assertRaises(IntegrityError):
            with self.FabricaSesion.begin() as sesion:
                sesion.add(
                    Suscripcion(
                        patente="ABCD12",
                        inicio=self.fecha,
                        termino=self.fecha,
                    )
                )

    def test_pago_asociado_a_estadia(self):
        estadia_id = self.crear_estadia(cerrada=True)

        with self.FabricaSesion.begin() as sesion:
            sesion.add(
                Pago(
                    estadia_id=estadia_id,
                    fecha=self.fecha + timedelta(hours=1),
                    monto=3000,
                )
            )

        with self.FabricaSesion() as sesion:
            pago = sesion.scalars(select(Pago)).one()

            self.assertEqual(pago.estadia.id, estadia_id)
            self.assertIsNone(pago.suscripcion)
            self.assertEqual(pago.monto, 3000)

    def test_pago_asociado_a_suscripcion(self):
        suscripcion_id = self.crear_suscripcion()

        with self.FabricaSesion.begin() as sesion:
            sesion.add(
                Pago(
                    suscripcion_id=suscripcion_id,
                    fecha=self.fecha,
                    monto=35000,
                )
            )

        with self.FabricaSesion() as sesion:
            pago = sesion.scalars(select(Pago)).one()

            self.assertEqual(
                pago.suscripcion.id,
                suscripcion_id,
            )
            self.assertIsNone(pago.estadia)

    def test_pago_sin_origen_rechazado(self):
        with self.assertRaises(IntegrityError):
            with self.FabricaSesion.begin() as sesion:
                sesion.add(
                    Pago(
                        fecha=self.fecha,
                        monto=3000,
                    )
                )

    def test_pago_con_dos_origenes_rechazado(self):
        estadia_id = self.crear_estadia(cerrada=True)
        suscripcion_id = self.crear_suscripcion()

        with self.assertRaises(IntegrityError):
            with self.FabricaSesion.begin() as sesion:
                sesion.add(
                    Pago(
                        estadia_id=estadia_id,
                        suscripcion_id=suscripcion_id,
                        fecha=self.fecha + timedelta(hours=1),
                        monto=3000,
                    )
                )

    def test_pago_con_monto_no_positivo_rechazado(self):
        estadia_id = self.crear_estadia(cerrada=True)

        for monto in (0, -100):
            with self.subTest(monto=monto):
                with self.assertRaises(IntegrityError):
                    with self.FabricaSesion.begin() as sesion:
                        sesion.add(
                            Pago(
                                estadia_id=estadia_id,
                                fecha=self.fecha + timedelta(hours=1),
                                monto=monto,
                            )
                        )

    def test_pago_duplicado_por_estadia_rechazado(self):
        estadia_id = self.crear_estadia(cerrada=True)

        with self.FabricaSesion.begin() as sesion:
            sesion.add(
                Pago(
                    estadia_id=estadia_id,
                    fecha=self.fecha + timedelta(hours=1),
                    monto=3000,
                )
            )

        with self.assertRaises(IntegrityError):
            with self.FabricaSesion.begin() as sesion:
                sesion.add(
                    Pago(
                        estadia_id=estadia_id,
                        fecha=self.fecha + timedelta(hours=1),
                        monto=3000,
                    )
                )

    def test_pago_duplicado_por_suscripcion_rechazado(self):
        suscripcion_id = self.crear_suscripcion()

        with self.FabricaSesion.begin() as sesion:
            sesion.add(
                Pago(
                    suscripcion_id=suscripcion_id,
                    fecha=self.fecha,
                    monto=35000,
                )
            )

        with self.assertRaises(IntegrityError):
            with self.FabricaSesion.begin() as sesion:
                sesion.add(
                    Pago(
                        suscripcion_id=suscripcion_id,
                        fecha=self.fecha,
                        monto=35000,
                    )
                )


if __name__ == "__main__":
    unittest.main()
