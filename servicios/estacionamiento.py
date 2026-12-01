"""Casos de uso del estacionamiento."""

from dataclasses import dataclass
from datetime import datetime, timedelta

from dominio.cobros import CobroDiario, CobroMensual, CobroPorMinuto, Modalidad, ModalidadCobro
from dominio.entidades import Estadia, Pago, Suscripcion, Vehiculo, normalizar_patente, validar_fecha
from .repositorio import RepositorioEstacionamiento


@dataclass(frozen=True)
class ResultadoSalida:
    duracion: timedelta
    modalidad: Modalidad
    monto: int


class ServicioEstacionamiento:
    def __init__(self, repositorio: RepositorioEstacionamiento, tarifa_minuto: int,
                 tarifa_diaria: int, tarifa_mensual: int):
        self.__repositorio = repositorio
        self.__mensual = CobroMensual(tarifa_mensual)
        self.__cobros: dict[Modalidad, ModalidadCobro] = {
            Modalidad.MINUTO: CobroPorMinuto(tarifa_minuto),
            Modalidad.DIARIA: CobroDiario(tarifa_diaria),
            Modalidad.MENSUAL: self.__mensual,
        }

    def registrar_vehiculo(self, patente: str, responsable: str, contacto: str) -> Vehiculo:
        vehiculo = Vehiculo(patente, responsable, contacto)
        self.__repositorio.guardar_vehiculo(vehiculo)
        return vehiculo

    def consultar_vehiculo(self, patente: str) -> Vehiculo:
        vehiculo = self.__repositorio.buscar_vehiculo(normalizar_patente(patente))
        if vehiculo is None:
            raise ValueError('No hay un vehículo registrado con esa patente.')
        return vehiculo

    def actualizar_vehiculo(
        self,
        patente_original: str,
        patente: str,
        responsable: str,
        contacto: str,
    ) -> Vehiculo:
        """Actualiza la ficha de un vehículo registrado."""
        patente_original = normalizar_patente(patente_original)
        vehiculo = Vehiculo(patente, responsable, contacto)

        self.__repositorio.actualizar_vehiculo(
            patente_original,
            vehiculo,
        )

        return vehiculo

    def eliminar_vehiculo(self, patente: str) -> None:
        """Elimina un vehículo que no tenga historial asociado."""
        patente = normalizar_patente(patente)
        self.__repositorio.eliminar_vehiculo(patente)

    def registrar_ingreso(self, patente: str, fecha_ingreso: datetime,
                          modalidad: Modalidad | str | None = None) -> Estadia:
        patente = self.consultar_vehiculo(patente).patente
        fecha_ingreso = validar_fecha(fecha_ingreso)
        if self.__repositorio.buscar_estadia_activa(patente) is not None:
            raise ValueError('El vehículo ya tiene una estadía activa.')
        suscripciones = self.__repositorio.listar_suscripciones(patente)
        if any(suscripcion.vigente_en(fecha_ingreso) for suscripcion in suscripciones):
            elegida = Modalidad.MENSUAL
        else:
            if modalidad not in (Modalidad.MINUTO, Modalidad.DIARIA):
                raise ValueError('Seleccione cobro por minuto o diario para ingresar sin cobertura mensual.')
            elegida = Modalidad(modalidad)
        estadia = Estadia(patente, fecha_ingreso, elegida)
        self.__repositorio.abrir_estadia(estadia)
        return estadia

    def registrar_salida(self, patente: str, fecha_salida: datetime) -> ResultadoSalida:
        patente = self.consultar_vehiculo(patente).patente
        estadia = self.__repositorio.buscar_estadia_activa(patente)
        if estadia is None:
            raise ValueError('El vehículo no tiene una estadía activa.')
        estadia.salida = fecha_salida
        duracion = fecha_salida - estadia.ingreso
        monto = self.__cobros[estadia.modalidad].calcular_importe(duracion)
        pago = Pago(estadia, fecha_salida, monto) if monto else None
        self.__repositorio.cerrar_estadia(estadia, pago)
        return ResultadoSalida(duracion, estadia.modalidad, monto)

    def contratar_suscripcion(self, patente: str, inicio: datetime,
                              fecha_pago: datetime) -> Suscripcion:
        patente = self.consultar_vehiculo(patente).patente
        suscripcion = Suscripcion(patente, inicio)
        existentes = self.__repositorio.listar_suscripciones(patente)
        if any(existente.se_superpone(suscripcion) for existente in existentes):
            raise ValueError('La suscripción se superpone con otra del mismo vehículo.')
        pago = Pago(suscripcion, fecha_pago, self.__mensual.importe_contratacion())
        self.__repositorio.guardar_contratacion(suscripcion, pago)
        return suscripcion
