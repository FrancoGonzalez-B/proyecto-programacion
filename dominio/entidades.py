"""Entidades independientes del ORM y de la interfaz gráfica."""

import re
from datetime import datetime, timedelta

from .cobros import Modalidad


# Formatos ordinarios de placas patentes chilenas.
PATRON_PATENTE = re.compile(
    r'(?:'
    r'[A-Z]{2}[0-9]{4}|'
    r'[A-Z]{4}[0-9]{2}|'
    r'[A-Z]{2}[0-9]{3}|'
    r'[A-Z]{3}[0-9]{2}'
    r')'
)


def normalizar_patente(patente: str) -> str:
    """Normaliza y valida el formato de una patente chilena."""

    if not isinstance(patente, str) or not patente.strip():
        raise ValueError('La patente es obligatoria.')

    patente = patente.strip().upper()

    # Permite separadores habituales en la escritura.
    patente = re.sub(r'[ .-]', '', patente)

    if not PATRON_PATENTE.fullmatch(patente):
        raise ValueError(
            'Formato de patente chilena inválido. '
            'Ejemplos válidos: BCDF12, AB1234, BCD12 o BC123.'
        )

    return patente


def validar_fecha(fecha: datetime) -> datetime:
    if not isinstance(fecha, datetime) or fecha.tzinfo is not None:
        raise ValueError('Ingrese una fecha y hora local sin zona horaria.')
    return fecha


class Vehiculo:
    def __init__(self, patente: str, responsable: str, contacto: str):
        self.__patente = normalizar_patente(patente)
        self.responsable = responsable
        self.contacto = contacto

    @property
    def patente(self) -> str:
        return self.__patente

    @property
    def responsable(self) -> str:
        return self.__responsable

    @responsable.setter
    def responsable(self, valor: str) -> None:
        if not isinstance(valor, str) or not valor.strip():
            raise ValueError('El nombre del responsable es obligatorio.')
        self.__responsable = valor.strip()

    @property
    def contacto(self) -> str:
        return self.__contacto

    @contacto.setter
    def contacto(self, valor: str) -> None:
        if not isinstance(valor, str) or not valor.strip():
            raise ValueError('Los datos de contacto son obligatorios.')
        self.__contacto = valor.strip()


class Estadia:
    def __init__(self, patente: str, ingreso: datetime, modalidad: Modalidad):
        self.__patente = normalizar_patente(patente)
        self.__ingreso = validar_fecha(ingreso)
        self.__modalidad = Modalidad(modalidad)
        self.__salida: datetime | None = None

    @property
    def patente(self) -> str:
        return self.__patente

    @property
    def ingreso(self) -> datetime:
        return self.__ingreso

    @property
    def modalidad(self) -> Modalidad:
        return self.__modalidad

    @property
    def salida(self) -> datetime | None:
        return self.__salida

    @salida.setter
    def salida(self, fecha: datetime) -> None:
        if self.__salida is not None:
            raise ValueError('La estadía ya está finalizada.')
        fecha = validar_fecha(fecha)
        if fecha < self.ingreso:
            raise ValueError('La salida no puede ser anterior al ingreso.')
        self.__salida = fecha


class Suscripcion:
    def __init__(self, patente: str, inicio: datetime):
        self.__patente = normalizar_patente(patente)
        self.__inicio = validar_fecha(inicio)
        try:
            self.__termino = self.__inicio + timedelta(days=30)
        except OverflowError as error:
            raise ValueError('La vigencia excede el rango de fechas permitido.') from error

    @property
    def patente(self) -> str:
        return self.__patente

    @property
    def inicio(self) -> datetime:
        return self.__inicio

    @property
    def termino(self) -> datetime:
        return self.__termino

    def vigente_en(self, fecha: datetime) -> bool:
        return self.inicio <= validar_fecha(fecha) < self.termino

    def se_superpone(self, otra: 'Suscripcion') -> bool:
        return self.inicio < otra.termino and otra.inicio < self.termino


class Pago:
    def __init__(self, origen: Estadia | Suscripcion, fecha: datetime, monto: int):
        if type(monto) is not int or monto <= 0:
            raise ValueError('El pago debe ser un entero positivo.')
        fecha = validar_fecha(fecha)
        if isinstance(origen, Estadia):
            if origen.salida != fecha or origen.modalidad is Modalidad.MENSUAL:
                raise ValueError('El pago requiere una salida con cobro en la fecha indicada.')
        elif not isinstance(origen, Suscripcion):
            raise ValueError('El pago debe corresponder a una estadía o suscripción.')
        self.__origen = origen
        self.__fecha = fecha
        self.__monto = monto

    @property
    def origen(self) -> Estadia | Suscripcion:
        return self.__origen

    @property
    def patente(self) -> str:
        return self.origen.patente

    @property
    def modalidad(self) -> Modalidad:
        if isinstance(self.origen, Suscripcion):
            return Modalidad.MENSUAL
        return self.origen.modalidad

    @property
    def fecha(self) -> datetime:
        return self.__fecha

    @property
    def monto(self) -> int:
        return self.__monto
