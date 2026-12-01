from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from dominio.cobros import Modalidad
from dominio.entidades import Estadia, Pago, Suscripcion, Vehiculo
from persistencia.repositorio import RepositorioSQLite
from servicios.estacionamiento import ServicioEstacionamiento


class AdaptadorServicioEstacionamiento:
    """Adapta ServicioEstacionamiento y RepositorioSQLite al formato de Tkinter y reportes."""

    def __init__(
        self,
        servicio: ServicioEstacionamiento,
        repositorio: RepositorioSQLite,
    ) -> None:
        self._servicio = servicio
        self._repositorio = repositorio

    @staticmethod
    def _combinar_contacto(telefono: str, correo: str = "") -> str:
        tel = (telefono or "").strip()
        mail = (correo or "").strip()
        if not tel:
            raise ValueError("Debe ingresar un teléfono de contacto.")
        return f"{tel} | {mail}" if mail else tel

    @staticmethod
    def _separar_contacto(contacto: str) -> tuple[str, str]:
        texto = (contacto or "").strip()
        if " | " in texto:
            tel, mail = texto.split(" | ", 1)
            return tel.strip(), mail.strip()
        return texto, ""

    @staticmethod
    def _formatear_duracion(duracion: timedelta, modalidad: Modalidad) -> str:
        segundos = max(0, int(duracion.total_seconds()))
        if modalidad is Modalidad.DIARIA:
            dias = max(1, (segundos + 86399) // 86400) if segundos > 0 else 1
            return f"{dias} día(s)"
        minutos = max(1, (segundos + 59) // 60) if segundos > 0 else 1
        if modalidad is Modalidad.MENSUAL:
            return f"{minutos} min (Cubierta)"
        return f"{minutos} min"

    def registrar_vehiculo(
        self,
        patente: str,
        nombre_responsable: str,
        telefono: str,
        correo: str = "",
    ) -> Dict[str, Any]:
        contacto = self._combinar_contacto(telefono, correo)
        vehiculo: Vehiculo = self._servicio.registrar_vehiculo(
            patente,
            nombre_responsable,
            contacto,
        )
        tel, mail = self._separar_contacto(vehiculo.contacto)
        return {
            "patente": vehiculo.patente,
            "nombre_responsable": vehiculo.responsable,
            "telefono": tel,
            "correo": mail,
        }

    def consultar_vehiculos(
        self,
        filtro_patente: str = "",
        fecha_referencia: Optional[datetime] = None,
    ) -> List[Dict[str, Any]]:
        filtro = (filtro_patente or "").strip().upper()
        ref = fecha_referencia if fecha_referencia is not None else datetime.now()
        resultado: List[Dict[str, Any]] = []

        for veh in self._repositorio.listar_vehiculos():
            if filtro and filtro not in veh.patente:
                continue
            tel, mail = self._separar_contacto(veh.contacto)
            suscripciones = self._repositorio.listar_suscripciones(veh.patente)
            vigente = next((s for s in suscripciones if s.vigente_en(ref)), None)
            estado_susc = (
                f"Vigente hasta {vigente.termino.strftime('%Y-%m-%d %H:%M')}"
                if vigente is not None
                else "Sin suscripción vigente"
            )
            resultado.append(
                {
                    "patente": veh.patente,
                    "nombre_responsable": veh.responsable,
                    "telefono": tel,
                    "correo": mail,
                    "suscripcion_activa": estado_susc,
                }
            )
        return resultado

    def contratar_suscripcion(
        self,
        patente: str,
        fecha_inicio: datetime,
        fecha_pago: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        pago_ts = fecha_pago if fecha_pago is not None else fecha_inicio
        susc: Suscripcion = self._servicio.contratar_suscripcion(
            patente,
            fecha_inicio,
            pago_ts,
        )
        return {
            "patente": susc.patente,
            "fecha_inicio": susc.inicio,
            "fecha_fin": susc.termino,
        }

    def registrar_ingreso(
        self,
        patente: str,
        modalidad_solicitada: Optional[str],
        fecha_ingreso: datetime,
    ) -> Dict[str, Any]:
        mod_param: Optional[Modalidad] = None
        if modalidad_solicitada:
            mod_norm = modalidad_solicitada.strip().lower()
            if mod_norm in ("minuto", "diaria"):
                mod_param = Modalidad(mod_norm)

        estadia: Estadia = self._servicio.registrar_ingreso(
            patente,
            fecha_ingreso,
            mod_param,
        )
        return {
            "id_estadia": f"{estadia.patente}@{estadia.ingreso.strftime('%H:%M')}",
            "patente": estadia.patente,
            "modalidad": estadia.modalidad.value,
            "fecha_ingreso": estadia.ingreso,
            "fecha_salida": estadia.salida,
            "duracion_texto": "En curso",
            "monto_cobrado": 0,
        }

    def registrar_salida(self, patente: str, fecha_salida: datetime) -> Dict[str, Any]:
        pat_norm = (patente or "").strip().upper()
        resultado = self._servicio.registrar_salida(pat_norm, fecha_salida)
        return {
            "patente": pat_norm,
            "modalidad": resultado.modalidad.value,
            "duracion_texto": self._formatear_duracion(resultado.duracion, resultado.modalidad),
            "monto_cobrado": resultado.monto,
        }

    def obtener_vehiculos_presentes(self) -> List[Dict[str, Any]]:
        presentes: List[Dict[str, Any]] = []
        for idx, est in enumerate(self._repositorio.listar_presentes(), start=1):
            presentes.append(
                {
                    "id_estadia": f"#{idx}",
                    "patente": est.patente,
                    "modalidad": est.modalidad.value,
                    "fecha_ingreso": est.ingreso,
                }
            )
        return presentes

    def obtener_historial_estadias(self) -> List[Dict[str, Any]]:
        pagos_estadias: Dict[tuple[str, datetime], int] = {}
        for p in self._repositorio.listar_pagos():
            if isinstance(p.origen, Estadia):
                pagos_estadias[(p.origen.patente, p.origen.ingreso)] = p.monto

        filas: List[Dict[str, Any]] = []
        for idx, est in enumerate(self._repositorio.listar_estadias(), start=1):
            if est.salida is None:
                dur_txt = "En curso"
                monto = 0
            else:
                dur_txt = self._formatear_duracion(est.salida - est.ingreso, est.modalidad)
                monto = (
                    0
                    if est.modalidad is Modalidad.MENSUAL
                    else pagos_estadias.get((est.patente, est.ingreso), 0)
                )

            filas.append(
                {
                    "id_estadia": f"#{idx}",
                    "patente": est.patente,
                    "modalidad": est.modalidad.value,
                    "fecha_ingreso": est.ingreso,
                    "fecha_salida": est.salida,
                    "duracion_texto": dur_txt,
                    "monto_cobrado": monto,
                }
            )
        return filas

    def obtener_pagos(self) -> List[Dict[str, Any]]:
        filas: List[Dict[str, Any]] = []
        for idx, pago in enumerate(self._repositorio.listar_pagos(), start=1):
            es_suscripcion = isinstance(pago.origen, Suscripcion)
            origen_txt = (
                f"Suscripción ({pago.origen.inicio.strftime('%Y-%m-%d')})"
                if es_suscripcion
                else f"Estadía ({pago.origen.ingreso.strftime('%Y-%m-%d %H:%M')})"
            )
            filas.append(
                {
                    "id_pago": f"#{idx}",
                    "patente": pago.patente,
                    "modalidad": pago.modalidad.value,
                    "origen": origen_txt,
                    "fecha_pago": pago.fecha,
                    "monto": pago.monto,
                }
            )
        return filas
