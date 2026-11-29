from datetime import datetime, timedelta
from unittest import TestCase

from dominio.cobros import CobroPorMinuto, Modalidad, ModalidadCobro
from servicios.estacionamiento import ServicioEstacionamiento
from servicios.repositorio import RepositorioEnMemoria


class ServicioEstacionamientoTest(TestCase):
    def setUp(self):
        self.repositorio = RepositorioEnMemoria()
        self.servicio = ServicioEstacionamiento(self.repositorio, 50, 4_000, 35_000)
        self.patente = 'ABCD12'
        self.inicio = datetime(2026, 11, 1, 8)
        self.servicio.registrar_vehiculo(self.patente, 'Ana', 'ana@example.com')

    def cerrar_con_duracion(self, modalidad, duracion):
        self.servicio.registrar_ingreso(self.patente, self.inicio, modalidad)
        return self.servicio.registrar_salida(self.patente, self.inicio + duracion)

    def test_un_minuto_y_diez_segundos_se_cobran_como_dos(self):
        duracion = timedelta(seconds=70)
        resultado = self.cerrar_con_duracion('minuto', duracion)
        self.assertEqual((resultado.duracion, resultado.monto), (duracion, 100))
        pago, = self.repositorio.listar_pagos()
        self.assertEqual(pago.fecha, self.inicio + duracion)
        self.assertEqual(pago.origen.salida, pago.fecha)
        self.assertIsNone(self.repositorio.buscar_estadia_activa(self.patente))

    def test_un_bloque_de_24_horas(self):
        self.assertEqual(self.cerrar_con_duracion('diaria', timedelta(days=1)).monto, 4_000)

    def test_24_horas_y_un_minuto_son_dos_bloques(self):
        duracion = timedelta(days=1, minutes=1)
        self.assertEqual(self.cerrar_con_duracion('diaria', duracion).monto, 8_000)

    def test_duracion_cero_cobra_el_minimo(self):
        for modalidad, minimo in [('minuto', 50), ('diaria', 4_000)]:
            with self.subTest(modalidad=modalidad):
                self.assertEqual(self.cerrar_con_duracion(modalidad, timedelta()).monto, minimo)

    def test_ingreso_justo_al_vencimiento_requiere_modalidad_ordinaria(self):
        suscripcion = self.servicio.contratar_suscripcion(self.patente, self.inicio, self.inicio)
        self.assertEqual(suscripcion.termino, self.inicio + timedelta(days=30))
        with self.assertRaisesRegex(ValueError, 'Seleccione'):
            self.servicio.registrar_ingreso(self.patente, suscripcion.termino, 'mensual')
        estadia = self.servicio.registrar_ingreso(self.patente, suscripcion.termino, 'diaria')
        self.assertIs(estadia.modalidad, Modalidad.DIARIA)

    def test_cobertura_persiste_y_la_contratacion_es_el_unico_pago(self):
        fecha_pago = self.inicio - timedelta(days=1)
        suscripcion = self.servicio.contratar_suscripcion(self.patente, self.inicio, fecha_pago)
        for ingreso, salida in [
            (self.inicio, self.inicio + timedelta(hours=1)),
            (suscripcion.termino - timedelta(minutes=1), suscripcion.termino + timedelta(hours=2)),
        ]:
            estadia = self.servicio.registrar_ingreso(self.patente, ingreso, 'diaria')
            self.assertIs(estadia.modalidad, Modalidad.MENSUAL)
            self.assertEqual(self.servicio.registrar_salida(self.patente, salida).monto, 0)
        pago, = self.repositorio.listar_pagos()
        self.assertEqual((pago.modalidad, pago.monto, pago.fecha), (Modalidad.MENSUAL, 35_000, fecha_pago))
        self.assertEqual(len(self.repositorio.listar_estadias_cerradas()), 2)

    def test_rechaza_superposicion_y_permite_periodos_contiguos(self):
        suscripcion = self.servicio.contratar_suscripcion(self.patente, self.inicio, self.inicio)
        with self.assertRaisesRegex(ValueError, 'superpone'):
            self.servicio.contratar_suscripcion(self.patente, suscripcion.termino - timedelta(seconds=1), self.inicio)
        self.assertEqual(len(self.repositorio.listar_pagos()), 1)
        self.servicio.contratar_suscripcion(self.patente, suscripcion.termino, self.inicio)
        self.assertEqual(len(self.repositorio.listar_pagos()), 2)

    def test_ingreso_duplicado_con_patente_normalizada(self):
        self.servicio.registrar_ingreso(self.patente, self.inicio, 'minuto')
        with self.assertRaisesRegex(ValueError, 'estadía activa'):
            self.servicio.registrar_ingreso(' abcd12 ', self.inicio, 'diaria')
        self.assertEqual(self.servicio.consultar_vehiculo(' abcd12 ').patente, self.patente)

    def test_salida_anterior_conserva_estadia_y_no_registra_pago(self):
        self.servicio.registrar_ingreso(self.patente, self.inicio, 'minuto')
        with self.assertRaisesRegex(ValueError, 'anterior'):
            self.servicio.registrar_salida(self.patente, self.inicio - timedelta(seconds=1))
        self.assertIsNone(self.repositorio.buscar_estadia_activa(self.patente).salida)
        self.assertEqual(self.repositorio.listar_pagos(), [])

    def test_rechaza_patente_vacia_y_duplicada(self):
        with self.assertRaisesRegex(ValueError, 'obligatoria'):
            self.servicio.registrar_vehiculo('  ', 'Ana', 'ana@example.com')
        with self.assertRaisesRegex(ValueError, 'Ya existe'):
            self.servicio.registrar_vehiculo(' abcd12 ', 'Ana', 'ana@example.com')

    def test_tarifa_validada_y_clase_abstracta(self):
        with self.assertRaises(TypeError):
            ModalidadCobro(50)
        cobro = CobroPorMinuto(50)
        for tarifa in [0, -1, 1.5, True]:
            with self.subTest(tarifa=tarifa), self.assertRaisesRegex(ValueError, 'positiv'):
                cobro.tarifa = tarifa
        self.assertEqual(cobro.tarifa, 50)
