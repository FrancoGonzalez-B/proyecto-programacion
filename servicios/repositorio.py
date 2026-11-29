"""Contrato provisional para el adaptador SQLite y su doble de prueba."""

from copy import deepcopy
from threading import RLock
from typing import Protocol

from dominio.entidades import Estadia, Pago, Suscripcion, Vehiculo


class RepositorioEstacionamiento(Protocol):
    def guardar_vehiculo(self, vehiculo: Vehiculo) -> None: ...
    def buscar_vehiculo(self, patente: str) -> Vehiculo | None: ...
    def buscar_estadia_activa(self, patente: str) -> Estadia | None: ...
    def listar_suscripciones(self, patente: str) -> list[Suscripcion]: ...
    def abrir_estadia(self, estadia: Estadia) -> None: ...
    def cerrar_estadia(self, estadia: Estadia, pago: Pago | None) -> None: ...
    def guardar_contratacion(self, suscripcion: Suscripcion, pago: Pago) -> None: ...


class RepositorioEnMemoria:
    def __init__(self):
        self.__vehiculos = {}
        self.__activas = {}
        self.__cerradas = []
        self.__suscripciones = []
        self.__pagos = []
        self.__bloqueo = RLock()

    def guardar_vehiculo(self, vehiculo: Vehiculo) -> None:
        with self.__bloqueo:
            if vehiculo.patente in self.__vehiculos:
                raise ValueError('Ya existe un vehículo con esa patente.')
            self.__vehiculos[vehiculo.patente] = deepcopy(vehiculo)

    def buscar_vehiculo(self, patente: str) -> Vehiculo | None:
        with self.__bloqueo:
            return deepcopy(self.__vehiculos.get(patente))

    def buscar_estadia_activa(self, patente: str) -> Estadia | None:
        with self.__bloqueo:
            return deepcopy(self.__activas.get(patente))

    def listar_suscripciones(self, patente: str) -> list[Suscripcion]:
        with self.__bloqueo:
            return deepcopy([s for s in self.__suscripciones if s.patente == patente])

    def abrir_estadia(self, estadia: Estadia) -> None:
        with self.__bloqueo:
            if estadia.patente not in self.__vehiculos:
                raise ValueError('El vehículo debe estar registrado.')
            if estadia.patente in self.__activas:
                raise ValueError('El vehículo ya tiene una estadía activa.')
            if estadia.salida is not None:
                raise ValueError('La estadía ya está finalizada.')
            self.__activas[estadia.patente] = deepcopy(estadia)

    def cerrar_estadia(self, estadia: Estadia, pago: Pago | None) -> None:
        with self.__bloqueo:
            activa = self.__activas.get(estadia.patente)
            if activa is None or activa.ingreso != estadia.ingreso:
                raise ValueError('No se encontró la estadía activa que se intenta cerrar.')
            cerrada, pago_guardado = deepcopy((estadia, pago))
            self.__cerradas.append(cerrada)
            if pago_guardado is not None:
                self.__pagos.append(pago_guardado)
            del self.__activas[estadia.patente]

    def guardar_contratacion(self, suscripcion: Suscripcion, pago: Pago) -> None:
        with self.__bloqueo:
            if suscripcion.patente not in self.__vehiculos:
                raise ValueError('El vehículo debe estar registrado.')
            if any(s.se_superpone(suscripcion) for s in self.listar_suscripciones(suscripcion.patente)):
                raise ValueError('La suscripción se superpone con otra del mismo vehículo.')
            suscripcion_guardada, pago_guardado = deepcopy((suscripcion, pago))
            self.__suscripciones.append(suscripcion_guardada)
            self.__pagos.append(pago_guardado)

    def listar_pagos(self) -> list[Pago]:
        with self.__bloqueo:
            return deepcopy(self.__pagos)

    def listar_estadias_cerradas(self) -> list[Estadia]:
        with self.__bloqueo:
            return deepcopy(self.__cerradas)
