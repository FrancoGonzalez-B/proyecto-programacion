"""Repositorio SQLite del sistema de estacionamiento."""

from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from dominio.cobros import Modalidad
from dominio.entidades import (
    Estadia,
    Pago,
    Suscripcion,
    Vehiculo,
    normalizar_patente,
    validar_fecha,
)

from persistencia.database import (
    RUTA_BASE_DATOS,
    crear_motor,
    crear_fabrica_sesiones,
    inicializar_base_datos,
)

from persistencia.modelos import (
    Estadia as ModeloEstadia,
    Pago as ModeloPago,
    Suscripcion as ModeloSuscripcion,
    Vehiculo as ModeloVehiculo,
)


class RepositorioSQLite:
    """Implementa el contrato de persistencia mediante SQLAlchemy."""

    def __init__(
        self,
        ruta: str | Path = RUTA_BASE_DATOS,
    ):
        self.__motor = crear_motor(ruta)
        inicializar_base_datos(self.__motor)
        self.__fabrica_sesiones = crear_fabrica_sesiones(
            self.__motor
        )

    def cerrar(self) -> None:
        """Libera los recursos asociados al motor."""

        self.__motor.dispose()

    @contextmanager
    def __transaccion(self):
        """Ejecuta una escritura atomica en SQLite."""

        try:
            with self.__fabrica_sesiones.begin() as sesion:
                sesion.execute(text("BEGIN IMMEDIATE"))
                yield sesion

        except IntegrityError as error:
            raise ValueError(
                "La operacion incumple una restriccion "
                "de integridad de la base de datos."
            ) from error

    @staticmethod
    def __convertir_vehiculo(
        modelo: ModeloVehiculo,
    ) -> Vehiculo:
        """Reconstruye un vehiculo de dominio."""

        return Vehiculo(
            modelo.patente,
            modelo.responsable,
            modelo.contacto,
        )

    @staticmethod
    def __convertir_estadia(
        modelo: ModeloEstadia,
    ) -> Estadia:
        """Reconstruye una estadia de dominio."""

        estadia = Estadia(
            modelo.patente,
            modelo.ingreso,
            Modalidad(modelo.modalidad),
        )

        if modelo.salida is not None:
            estadia.salida = modelo.salida

        return estadia

    @staticmethod
    def __convertir_suscripcion(
        modelo: ModeloSuscripcion,
    ) -> Suscripcion:
        """Reconstruye una suscripcion de dominio."""

        suscripcion = Suscripcion(
            modelo.patente,
            modelo.inicio,
        )

        if suscripcion.termino != modelo.termino:
            raise ValueError(
                "La vigencia almacenada no coincide "
                "con la suscripcion de dominio."
            )

        return suscripcion

    @classmethod
    def __convertir_pago(
        cls,
        modelo: ModeloPago,
    ) -> Pago:
        """Reconstruye un pago y su origen."""

        if modelo.estadia is not None:
            origen = cls.__convertir_estadia(
                modelo.estadia
            )

        elif modelo.suscripcion is not None:
            origen = cls.__convertir_suscripcion(
                modelo.suscripcion
            )

        else:
            raise ValueError(
                "El pago no tiene un origen valido."
            )

        return Pago(
            origen,
            modelo.fecha,
            modelo.monto,
        )

    @staticmethod
    def __obtener_estadia_activa(
        sesion: Session,
        patente: str,
    ) -> ModeloEstadia | None:
        """Busca una estadia activa dentro de una sesion."""

        consulta = select(ModeloEstadia).where(
            ModeloEstadia.patente == patente,
            ModeloEstadia.salida.is_(None),
        )

        return sesion.scalars(consulta).one_or_none()

    def guardar_vehiculo(
        self,
        vehiculo: Vehiculo,
    ) -> None:
        """Registra un vehiculo con patente unica."""

        patente = normalizar_patente(vehiculo.patente)

        with self.__transaccion() as sesion:
            if sesion.get(ModeloVehiculo, patente) is not None:
                raise ValueError(
                    "Ya existe un vehículo con esa patente."
                )

            modelo = ModeloVehiculo(
                patente=patente,
                responsable=vehiculo.responsable,
                contacto=vehiculo.contacto,
            )

            sesion.add(modelo)

    def buscar_vehiculo(
        self,
        patente: str,
    ) -> Vehiculo | None:
        """Busca un vehiculo por su patente normalizada."""

        patente = normalizar_patente(patente)

        with self.__fabrica_sesiones() as sesion:
            modelo = sesion.get(
                ModeloVehiculo,
                patente,
            )

            if modelo is None:
                return None

            return self.__convertir_vehiculo(modelo)

    @staticmethod
    def __tiene_historial(sesion: Session, patente: str) -> bool:
        """Comprueba si existen estadías o suscripciones asociadas."""
        for modelo in (ModeloEstadia, ModeloSuscripcion):
            consulta = select(modelo.id).where(
                modelo.patente == patente
            ).limit(1)
            if sesion.scalar(consulta) is not None:
                return True
        return False

    def actualizar_vehiculo(
        self, patente_original: str, vehiculo: Vehiculo,
    ) -> None:
        """Actualiza los datos sin comprometer el historial."""
        patente_original = normalizar_patente(patente_original)
        nueva_patente = normalizar_patente(vehiculo.patente)

        with self.__transaccion() as sesion:
            modelo = sesion.get(ModeloVehiculo, patente_original)
            if modelo is None:
                raise ValueError("El vehículo no está registrado.")

            if nueva_patente != patente_original:
                if self.__tiene_historial(sesion, patente_original):
                    raise ValueError(
                        "No se puede modificar la patente de un "
                        "vehículo con historial asociado."
                    )
                if sesion.get(ModeloVehiculo, nueva_patente) is not None:
                    raise ValueError("Ya existe un vehículo con esa patente.")
                modelo.patente = nueva_patente

            modelo.responsable = vehiculo.responsable
            modelo.contacto = vehiculo.contacto

    def eliminar_vehiculo(self, patente: str) -> None:
        """Elimina exclusivamente vehículos sin historial."""
        patente = normalizar_patente(patente)

        with self.__transaccion() as sesion:
            modelo = sesion.get(ModeloVehiculo, patente)
            if modelo is None:
                raise ValueError("El vehículo no está registrado.")
            if self.__tiene_historial(sesion, patente):
                raise ValueError(
                    "No se puede eliminar un vehículo con historial asociado."
                )
            sesion.delete(modelo)

    def listar_vehiculos(self) -> list[Vehiculo]:
        """Recupera todos los vehiculos ordenados por patente."""

        with self.__fabrica_sesiones() as sesion:
            consulta = (
                select(ModeloVehiculo)
                .order_by(ModeloVehiculo.patente)
            )

            return [
                self.__convertir_vehiculo(modelo)
                for modelo in sesion.scalars(consulta)
            ]

    def buscar_estadia_activa(
        self,
        patente: str,
    ) -> Estadia | None:
        """Recupera la estadia activa de un vehiculo."""

        patente = normalizar_patente(patente)

        with self.__fabrica_sesiones() as sesion:
            modelo = self.__obtener_estadia_activa(
                sesion,
                patente,
            )

            if modelo is None:
                return None

            return self.__convertir_estadia(modelo)

    def abrir_estadia(
        self,
        estadia: Estadia,
    ) -> None:
        """Almacena una nueva estadia activa."""

        with self.__transaccion() as sesion:
            if sesion.get(
                ModeloVehiculo,
                estadia.patente,
            ) is None:
                raise ValueError(
                    "El vehículo debe estar registrado."
                )

            if estadia.salida is not None:
                raise ValueError(
                    "La estadía ya está finalizada."
                )

            activa = self.__obtener_estadia_activa(
                sesion,
                estadia.patente,
            )

            if activa is not None:
                raise ValueError(
                    "El vehículo ya tiene una estadía activa."
                )

            modelo = ModeloEstadia(
                patente=estadia.patente,
                ingreso=estadia.ingreso,
                modalidad=estadia.modalidad.value,
                salida=None,
            )

            sesion.add(modelo)

    def cerrar_estadia(
        self,
        estadia: Estadia,
        pago: Pago | None,
    ) -> None:
        """Guarda la salida y su pago en una transaccion."""

        if estadia.salida is None:
            raise ValueError(
                "La estadía debe tener una fecha de salida."
            )

        if estadia.modalidad is Modalidad.MENSUAL:
            if pago is not None:
                raise ValueError(
                    "Una estadía mensual no genera otro pago."
                )

        elif pago is None:
            raise ValueError(
                "La estadía requiere un pago."
            )

        if pago is not None:
            origen = pago.origen

            if (
                not isinstance(origen, Estadia)
                or origen.patente != estadia.patente
                or origen.ingreso != estadia.ingreso
                or origen.salida != estadia.salida
                or origen.modalidad != estadia.modalidad
                or pago.fecha != estadia.salida
            ):
                raise ValueError(
                    "El pago no corresponde a la estadía."
                )

        with self.__transaccion() as sesion:
            modelo = self.__obtener_estadia_activa(
                sesion,
                estadia.patente,
            )

            if (
                modelo is None
                or modelo.ingreso != estadia.ingreso
                or modelo.modalidad != estadia.modalidad.value
            ):
                raise ValueError(
                    "No se encontró la estadía activa "
                    "que se intenta cerrar."
                )

            modelo.salida = estadia.salida

            sesion.flush()

            if pago is not None:
                sesion.add(
                    ModeloPago(
                        estadia_id=modelo.id,
                        suscripcion_id=None,
                        fecha=pago.fecha,
                        monto=pago.monto,
                    )
                )

    def listar_suscripciones(
        self,
        patente: str,
    ) -> list[Suscripcion]:
        """Recupera las suscripciones de un vehiculo."""

        patente = normalizar_patente(patente)

        with self.__fabrica_sesiones() as sesion:
            consulta = (
                select(ModeloSuscripcion)
                .where(
                    ModeloSuscripcion.patente == patente
                )
                .order_by(
                    ModeloSuscripcion.inicio,
                    ModeloSuscripcion.id,
                )
            )

            return [
                self.__convertir_suscripcion(modelo)
                for modelo in sesion.scalars(consulta)
            ]

    def guardar_contratacion(
        self,
        suscripcion: Suscripcion,
        pago: Pago,
    ) -> None:
        """Guarda una suscripcion y su pago atomicamente."""

        if (
            not isinstance(pago, Pago)
            or not isinstance(pago.origen, Suscripcion)
            or pago.origen.patente != suscripcion.patente
            or pago.origen.inicio != suscripcion.inicio
            or pago.origen.termino != suscripcion.termino
        ):
            raise ValueError(
                "El pago no corresponde a la suscripción."
            )

        with self.__transaccion() as sesion:
            if sesion.get(
                ModeloVehiculo,
                suscripcion.patente,
            ) is None:
                raise ValueError(
                    "El vehículo debe estar registrado."
                )

            consulta = select(ModeloSuscripcion).where(
                ModeloSuscripcion.patente
                == suscripcion.patente,
                ModeloSuscripcion.inicio
                < suscripcion.termino,
                ModeloSuscripcion.termino
                > suscripcion.inicio,
            )

            if sesion.scalars(consulta).first() is not None:
                raise ValueError(
                    "La suscripción se superpone "
                    "con otra del mismo vehículo."
                )

            modelo = ModeloSuscripcion(
                patente=suscripcion.patente,
                inicio=suscripcion.inicio,
                termino=suscripcion.termino,
            )

            sesion.add(modelo)
            sesion.flush()

            sesion.add(
                ModeloPago(
                    estadia_id=None,
                    suscripcion_id=modelo.id,
                    fecha=pago.fecha,
                    monto=pago.monto,
                )
            )

    @staticmethod
    def __validar_periodo(
        desde: datetime | None,
        hasta: datetime | None,
    ) -> None:
        """Valida los limites de un periodo de consulta."""

        if desde is not None:
            validar_fecha(desde)

        if hasta is not None:
            validar_fecha(hasta)

        if (
            desde is not None
            and hasta is not None
            and hasta < desde
        ):
            raise ValueError(
                "El término del período no puede "
                "ser anterior al inicio."
            )

    def listar_presentes(self) -> list[Estadia]:
        """Recupera todas las estadias activas."""

        with self.__fabrica_sesiones() as sesion:
            consulta = (
                select(ModeloEstadia)
                .where(ModeloEstadia.salida.is_(None))
                .order_by(
                    ModeloEstadia.ingreso,
                    ModeloEstadia.id,
                )
            )

            return [
                self.__convertir_estadia(modelo)
                for modelo in sesion.scalars(consulta)
            ]

    def listar_estadias(
        self,
        patente: str | None = None,
        desde: datetime | None = None,
        hasta: datetime | None = None,
        modalidad: Modalidad | str | None = None,
    ) -> list[Estadia]:
        """Consulta estadias mediante filtros opcionales."""

        self.__validar_periodo(desde, hasta)

        consulta = select(ModeloEstadia)

        if patente is not None:
            consulta = consulta.where(
                ModeloEstadia.patente
                == normalizar_patente(patente)
            )

        if desde is not None:
            consulta = consulta.where(
                ModeloEstadia.ingreso >= desde
            )

        if hasta is not None:
            consulta = consulta.where(
                ModeloEstadia.ingreso < hasta
            )

        if modalidad is not None:
            consulta = consulta.where(
                ModeloEstadia.modalidad
                == Modalidad(modalidad).value
            )

        consulta = consulta.order_by(
            ModeloEstadia.ingreso,
            ModeloEstadia.id,
        )

        with self.__fabrica_sesiones() as sesion:
            return [
                self.__convertir_estadia(modelo)
                for modelo in sesion.scalars(consulta)
            ]

    def listar_estadias_con_monto(self) -> list[tuple[Estadia, int]]:
        """Devuelve cada estadía con su pago registrado, o cero si no tiene pago."""

        consulta = (
            select(ModeloEstadia, ModeloPago.monto)
            .outerjoin(ModeloPago, ModeloPago.estadia_id == ModeloEstadia.id)
            .order_by(ModeloEstadia.ingreso, ModeloEstadia.id)
        )
        with self.__fabrica_sesiones() as sesion:
            return [
                (self.__convertir_estadia(modelo), monto if monto is not None else 0)
                for modelo, monto in sesion.execute(consulta)
            ]

    def listar_estadias_cerradas(self) -> list[Estadia]:
        """Recupera exclusivamente estadias finalizadas."""

        with self.__fabrica_sesiones() as sesion:
            consulta = (
                select(ModeloEstadia)
                .where(ModeloEstadia.salida.is_not(None))
                .order_by(
                    ModeloEstadia.ingreso,
                    ModeloEstadia.id,
                )
            )

            return [
                self.__convertir_estadia(modelo)
                for modelo in sesion.scalars(consulta)
            ]

    def listar_pagos(
        self,
        patente: str | None = None,
        desde: datetime | None = None,
        hasta: datetime | None = None,
        modalidad: Modalidad | str | None = None,
    ) -> list[Pago]:
        """Consulta pagos por patente, fecha y modalidad."""

        self.__validar_periodo(desde, hasta)

        consulta = select(ModeloPago)

        if patente is not None:
            patente = normalizar_patente(patente)

            consulta = consulta.where(
                ModeloPago.estadia.has(
                    ModeloEstadia.patente == patente
                )
                | ModeloPago.suscripcion.has(
                    ModeloSuscripcion.patente == patente
                )
            )

        if desde is not None:
            consulta = consulta.where(
                ModeloPago.fecha >= desde
            )

        if hasta is not None:
            consulta = consulta.where(
                ModeloPago.fecha < hasta
            )

        if modalidad is not None:
            modalidad = Modalidad(modalidad)

            if modalidad is Modalidad.MENSUAL:
                consulta = consulta.where(
                    ModeloPago.suscripcion_id.is_not(None)
                )

            else:
                consulta = consulta.where(
                    ModeloPago.estadia.has(
                        ModeloEstadia.modalidad
                        == modalidad.value
                    )
                )

        consulta = consulta.order_by(
            ModeloPago.fecha,
            ModeloPago.id,
        )

        with self.__fabrica_sesiones() as sesion:
            return [
                self.__convertir_pago(modelo)
                for modelo in sesion.scalars(consulta)
            ]
