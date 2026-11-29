import math
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional


class ErrorEstacionamiento(Exception):
    """Excepción de negocio acordada en CONTRATO.md."""


class ServicioEstacionamientoSimulado:
    """
    Servicio Mock en memoria para desarrollar y probar la interfaz gráfica y los reportes
    antes de integrar la capa de dominio y SQLAlchemy.
    """

    TARIFA_MINUTO = 30
    TARIFA_DIARIA = 12000
    TARIFA_MENSUAL = 65000

    def __init__(self) -> None:
        self._vehiculos: Dict[str, Dict[str, Any]] = {}
        self._suscripciones: List[Dict[str, Any]] = []
        self._estadias: List[Dict[str, Any]] = []
        self._pagos: List[Dict[str, Any]] = []
        self._seq_susc = 1
        self._seq_est = 1
        self._seq_pago = 1
        self._cargar_datos_ejemplo()

    def _cargar_datos_ejemplo(self) -> None:
        # Vehículos de ejemplo
        self.registrar_vehiculo("ABCD12", "Camila Soto", "+56911112222", "camila@uct.cl")
        self.registrar_vehiculo("EFGH34", "Matías Rivas", "+56933334444", "matias@uct.cl")
        self.registrar_vehiculo("IJKL56", "Valentina Muñoz", "+56955556666", "vale@uct.cl")
        self.registrar_vehiculo("MNOP78", "Diego Herrera", "+56977778888", "diego@uct.cl")

        # 1) Suscripción mensual vigente (01 nov 2026 al 01 dic 2026) con 2 estadías cubiertas ($0)
        self.contratar_suscripcion("ABCD12", datetime(2026, 11, 1, 8, 0))
        self.registrar_ingreso("ABCD12", None, datetime(2026, 11, 5, 9, 0))
        self.registrar_salida("ABCD12", datetime(2026, 11, 5, 14, 30))
        self.registrar_ingreso("ABCD12", None, datetime(2026, 11, 10, 10, 0))
        self.registrar_salida("ABCD12", datetime(2026, 11, 10, 18, 0))

        # 2) Estadía finalizada por minuto (1 min 10 seg -> cobra 2 min = $60)
        self.registrar_ingreso("EFGH34", "minuto", datetime(2026, 11, 12, 11, 0, 0))
        self.registrar_salida("EFGH34", datetime(2026, 11, 12, 11, 1, 10))

        # 3) Estadía finalizada diaria (24h 1m -> cobra 2 días = $24.000)
        self.registrar_ingreso("IJKL56", "diaria", datetime(2026, 11, 15, 8, 0))
        self.registrar_salida("IJKL56", datetime(2026, 11, 16, 8, 1))

        # 4) Vehículo actualmente dentro del estacionamiento
        self.registrar_ingreso("MNOP78", "minuto", datetime(2026, 11, 28, 20, 15))

    @staticmethod
    def _normalizar_patente(patente: str) -> str:
        pat = (patente or "").strip().upper()
        if not pat:
            raise ErrorEstacionamiento("La patente no puede estar vacía.")
        return pat

    def _suscripcion_vigente_en(self, patente: str, fecha: datetime) -> Optional[Dict[str, Any]]:
        for s in self._suscripciones:
            if s["patente"] == patente and s["fecha_inicio"] <= fecha < s["fecha_fin"]:
                return s
        return None

    # --- OPERACIONES DEL CONTRATO ---

    def registrar_vehiculo(self, patente: str, nombre_responsable: str, telefono: str, correo: str = "") -> Dict[str, Any]:
        pat = self._normalizar_patente(patente)
        if not (nombre_responsable or "").strip():
            raise ErrorEstacionamiento("Debe ingresar el nombre del responsable.")
        if not (telefono or "").strip():
            raise ErrorEstacionamiento("Debe ingresar un teléfono de contacto.")
        if pat in self._vehiculos:
            raise ErrorEstacionamiento(f"Ya existe un vehículo registrado con la patente {pat}.")

        vehiculo = {
            "patente": pat,
            "nombre_responsable": nombre_responsable.strip(),
            "telefono": telefono.strip(),
            "correo": (correo or "").strip(),
        }
        self._vehiculos[pat] = vehiculo
        return dict(vehiculo)

    def consultar_vehiculos(self, filtro_patente: str = "") -> List[Dict[str, Any]]:
        filtro = (filtro_patente or "").strip().upper()
        resultado = []
        for pat, v in self._vehiculos.items():
            if not filtro or filtro in pat:
                susc = self._suscripcion_vigente_en(pat, datetime.now())
                item = dict(v)
                item["suscripcion_activa"] = (
                    f"Vigente hasta {susc['fecha_fin'].strftime('%Y-%m-%d %H:%M')}" if susc else "Sin suscripción vigente"
                )
                resultado.append(item)
        return resultado

    def contratar_suscripcion(self, patente: str, fecha_inicio: datetime) -> Dict[str, Any]:
        pat = self._normalizar_patente(patente)
        if pat not in self._vehiculos:
            raise ErrorEstacionamiento(f"El vehículo {pat} no está registrado.")

        fecha_fin = fecha_inicio + timedelta(days=30)
        for s in self._suscripciones:
            if s["patente"] == pat:
                if fecha_inicio < s["fecha_fin"] and fecha_fin > s["fecha_inicio"]:
                    raise ErrorEstacionamiento(
                        f"El vehículo {pat} ya tiene una suscripción superpuesta ({s['fecha_inicio']} a {s['fecha_fin']})."
                    )

        susc = {
            "id_suscripcion": self._seq_susc,
            "patente": pat,
            "fecha_inicio": fecha_inicio,
            "fecha_fin": fecha_fin,
            "monto_pagado": self.TARIFA_MENSUAL,
        }
        self._seq_susc += 1
        self._suscripciones.append(susc)

        pago = {
            "id_pago": self._seq_pago,
            "patente": pat,
            "modalidad": "mensual",
            "origen": f"Suscripción #{susc['id_suscripcion']}",
            "fecha_pago": fecha_inicio,
            "monto": self.TARIFA_MENSUAL,
            "id_suscripcion": susc["id_suscripcion"],
            "id_estadia": None,
        }
        self._seq_pago += 1
        self._pagos.append(pago)
        return dict(susc)

    def registrar_ingreso(
        self, patente: str, modalidad_solicitada: Optional[str], fecha_ingreso: datetime
    ) -> Dict[str, Any]:
        pat = self._normalizar_patente(patente)
        if pat not in self._vehiculos:
            raise ErrorEstacionamiento(f"El vehículo {pat} debe registrarse antes de ingresar.")

        if any(e["patente"] == pat and e["fecha_salida"] is None for e in self._estadias):
            raise ErrorEstacionamiento(f"El vehículo {pat} ya tiene una estadía activa en el estacionamiento.")

        susc_vigente = self._suscripcion_vigente_en(pat, fecha_ingreso)
        if susc_vigente is not None:
            modalidad_final = "mensual"
            id_susc = susc_vigente["id_suscripcion"]
        else:
            mod = (modalidad_solicitada or "").strip().lower()
            if mod == "mensual":
                raise ErrorEstacionamiento(
                    f"El vehículo {pat} no posee una suscripción mensual vigente en la fecha indicada."
                )
            if mod not in ("minuto", "diaria"):
                raise ErrorEstacionamiento("Debe seleccionar modalidad 'minuto' o 'diaria'.")
            modalidad_final = mod
            id_susc = None

        estadia = {
            "id_estadia": self._seq_est,
            "patente": pat,
            "modalidad": modalidad_final,
            "fecha_ingreso": fecha_ingreso,
            "fecha_salida": None,
            "duracion_texto": "En curso",
            "monto_cobrado": 0,
            "id_suscripcion": id_susc,
        }
        self._seq_est += 1
        self._estadias.append(estadia)
        return dict(estadia)

    def registrar_salida(self, patente: str, fecha_salida: datetime) -> Dict[str, Any]:
        pat = self._normalizar_patente(patente)
        activa = next((e for e in self._estadias if e["patente"] == pat and e["fecha_salida"] is None), None)
        if activa is None:
            raise ErrorEstacionamiento(f"El vehículo {pat} no registra un ingreso activo.")

        if fecha_salida < activa["fecha_ingreso"]:
            raise ErrorEstacionamiento("La fecha de salida no puede ser anterior a la fecha de ingreso.")

        segundos = (fecha_salida - activa["fecha_ingreso"]).total_seconds()
        minutos_totales = max(1, math.ceil(segundos / 60.0))

        if activa["modalidad"] == "mensual":
            monto = 0
            duracion_txt = f"{minutos_totales} min (Cubierta)"
        elif activa["modalidad"] == "minuto":
            monto = minutos_totales * self.TARIFA_MINUTO
            duracion_txt = f"{minutos_totales} min"
        else:  # diaria
            dias = max(1, math.ceil(segundos / 86400.0))
            monto = dias * self.TARIFA_DIARIA
            duracion_txt = f"{dias} día(s)"

        activa["fecha_salida"] = fecha_salida
        activa["duracion_texto"] = duracion_txt
        activa["monto_cobrado"] = monto

        if activa["modalidad"] in ("minuto", "diaria"):
            pago = {
                "id_pago": self._seq_pago,
                "patente": pat,
                "modalidad": activa["modalidad"],
                "origen": f"Estadía #{activa['id_estadia']}",
                "fecha_pago": fecha_salida,
                "monto": monto,
                "id_suscripcion": None,
                "id_estadia": activa["id_estadia"],
            }
            self._seq_pago += 1
            self._pagos.append(pago)

        return dict(activa)

    def obtener_vehiculos_presentes(self) -> List[Dict[str, Any]]:
        return [dict(e) for e in self._estadias if e["fecha_salida"] is None]

    def obtener_historial_estadias(self) -> List[Dict[str, Any]]:
        return [dict(e) for e in self._estadias]

    def obtener_pagos(self) -> List[Dict[str, Any]]:
        return [dict(p) for p in self._pagos]