from datetime import datetime
from functools import reduce
from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple


def _parsear_fecha(valor: Any) -> datetime:
    """Función auxiliar pura para normalizar fechas ISO o objetos datetime."""
    if isinstance(valor, datetime):
        return valor
    return datetime.fromisoformat(str(valor))


def filtrar_pagos(
    pagos: Iterable[Dict[str, Any]],
    fecha_inicio: Optional[datetime] = None,
    fecha_fin: Optional[datetime] = None,
    modalidad: Optional[str] = None,
    patente: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """
    FUNCIÓN PURA: Filtra registros de pagos por fecha de registro, modalidad y patente.
    No modifica la colección original ni consulta estado externo.
    """
    patente_norm = patente.strip().upper() if patente else None
    modalidad_norm = modalidad.strip().lower() if modalidad and modalidad.lower() != "todas" else None

    condicion: Callable[[Dict[str, Any]], bool] = lambda p: (
        (fecha_inicio is None or _parsear_fecha(p["fecha_pago"]) >= fecha_inicio)
        and (fecha_fin is None or _parsear_fecha(p["fecha_pago"]) <= fecha_fin)
        and (modalidad_norm is None or str(p["modalidad"]).lower() == modalidad_norm)
        and (patente_norm is None or patente_norm in str(p["patente"]).upper())
    )

    return list(filter(condicion, pagos))


def filtrar_estadias(
    estadias: Iterable[Dict[str, Any]],
    fecha_inicio: Optional[datetime] = None,
    fecha_fin: Optional[datetime] = None,
    modalidad: Optional[str] = None,
    patente: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """
    FUNCIÓN PURA: Filtra el historial de estadías por patente, modalidad y rango de fechas.
    """
    patente_norm = patente.strip().upper() if patente else None
    modalidad_norm = modalidad.strip().lower() if modalidad and modalidad.lower() != "todas" else None

    condicion: Callable[[Dict[str, Any]], bool] = lambda e: (
        (fecha_inicio is None or _parsear_fecha(e["fecha_ingreso"]) >= fecha_inicio)
        and (fecha_fin is None or _parsear_fecha(e["fecha_ingreso"]) <= fecha_fin)
        and (modalidad_norm is None or str(e["modalidad"]).lower() == modalidad_norm)
        and (patente_norm is None or patente_norm in str(e["patente"]).upper())
    )

    return list(filter(condicion, estadias))


def resumir_recaudacion(
    pagos: Iterable[Dict[str, Any]],
    fecha_inicio: Optional[datetime] = None,
    fecha_fin: Optional[datetime] = None,
) -> Dict[str, Any]:
    """
    FUNCIÓN PURA: Calcula el total recaudado y su desglose por modalidad en un período,
    evaluando la fecha de registro de cada pago y evitando duplicar pagos mensuales.
    """
    pagos_periodo = filtrar_pagos(pagos, fecha_inicio=fecha_inicio, fecha_fin=fecha_fin)

    # Deduplicación defensiva por id_pago (garantiza que cada pago mensual se cuente una sola vez)
    ids_vistos = set()
    pagos_unicos = []
    for p in pagos_periodo:
        id_p = p.get("id_pago")
        if id_p is None or id_p not in ids_vistos:
            if id_p is not None:
                ids_vistos.add(id_p)
            pagos_unicos.append(p)

    # Uso de filter + lambda + reduce para acumular cada modalidad
    sumar_montos: Callable[[Iterable[Dict[str, Any]]], int] = lambda coleccion: reduce(
        lambda acc, item: acc + int(item["monto"]),
        coleccion,
        0,
    )

    pagos_minuto = list(filter(lambda p: str(p["modalidad"]).lower() == "minuto", pagos_unicos))
    pagos_diario = list(filter(lambda p: str(p["modalidad"]).lower() == "diaria", pagos_unicos))
    pagos_mensual = list(filter(lambda p: str(p["modalidad"]).lower() == "mensual", pagos_unicos))

    total_minuto = sumar_montos(pagos_minuto)
    total_diario = sumar_montos(pagos_diario)
    total_mensual = sumar_montos(pagos_mensual)
    total_general = sumar_montos(pagos_unicos)

    return {
        "total_general": total_general,
        "cantidad_pagos": len(pagos_unicos),
        "por_modalidad": {
            "minuto": {"cantidad": len(pagos_minuto), "monto": total_minuto},
            "diaria": {"cantidad": len(pagos_diario), "monto": total_diario},
            "mensual": {"cantidad": len(pagos_mensual), "monto": total_mensual},
        },
        "pagos_filtrados": pagos_unicos,
    }


def transformar_pagos_a_filas(pagos: Iterable[Dict[str, Any]]) -> List[Tuple[Any, ...]]:
    """
    FUNCIÓN PURA: Transforma diccionarios de pagos en tuplas listas para Treeview (Tkinter)
    utilizando map y lambda.
    """
    formatear: Callable[[Dict[str, Any]], Tuple[Any, ...]] = lambda p: (
        p.get("id_pago", "-"),
        p.get("patente", ""),
        str(p.get("modalidad", "")).capitalize(),
        p.get("origen", "Estadía" if p.get("modalidad") != "mensual" else "Suscripción"),
        _parsear_fecha(p["fecha_pago"]).strftime("%Y-%m-%d %H:%M"),
        f"${int(p.get('monto', 0)):,}".replace(",", "."),
    )
    return list(map(formatear, pagos))


def transformar_estadias_a_filas(estadias: Iterable[Dict[str, Any]]) -> List[Tuple[Any, ...]]:
    """
    FUNCIÓN PURA: Transforma diccionarios de estadías en tuplas para la tabla de historial.
    """
    formatear: Callable[[Dict[str, Any]], Tuple[Any, ...]] = lambda e: (
        e.get("id_estadia", "-"),
        e.get("patente", ""),
        str(e.get("modalidad", "")).capitalize(),
        _parsear_fecha(e["fecha_ingreso"]).strftime("%Y-%m-%d %H:%M"),
        _parsear_fecha(e["fecha_salida"]).strftime("%Y-%m-%d %H:%M") if e.get("fecha_salida") else "En curso",
        e.get("duracion_texto", "-"),
        f"${int(e.get('monto_cobrado', 0)):,}".replace(",", "."),
    )
    return list(map(formatear, estadias))
