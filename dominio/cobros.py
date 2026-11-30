"""Modalidades de cobro en pesos chilenos enteros."""

from abc import ABC, abstractmethod
from datetime import timedelta
from enum import Enum


class Modalidad(str, Enum):
    MINUTO = 'minuto'
    DIARIA = 'diaria'
    MENSUAL = 'mensual'


class ModalidadCobro(ABC):
    def __init__(self, tarifa: int):
        self.tarifa = tarifa

    @property
    def tarifa(self) -> int:
        return self.__tarifa

    @tarifa.setter
    def tarifa(self, valor: int) -> None:
        if type(valor) is not int or valor <= 0:
            raise ValueError('La tarifa debe ser un entero positivo en pesos chilenos.')
        self.__tarifa = valor

    @abstractmethod
    def calcular_importe(self, duracion: timedelta) -> int:
        """Devuelve el cobro adicional por finalizar la estadía."""

    @staticmethod
    def bloques(duracion: timedelta, unidad: timedelta) -> int:
        if duracion < timedelta():
            raise ValueError('La duración no puede ser negativa.')
        completos, resto = divmod(duracion, unidad)
        return max(1, completos + bool(resto))


class CobroPorMinuto(ModalidadCobro):
    def calcular_importe(self, duracion: timedelta) -> int:
        return self.tarifa * self.bloques(duracion, timedelta(minutes=1))


class CobroDiario(ModalidadCobro):
    def calcular_importe(self, duracion: timedelta) -> int:
        return self.tarifa * self.bloques(duracion, timedelta(days=1))


class CobroMensual(ModalidadCobro):
    def calcular_importe(self, duracion: timedelta) -> int:
        if duracion < timedelta():
            raise ValueError('La duración no puede ser negativa.')
        return 0

    def importe_contratacion(self) -> int:
        return self.tarifa
