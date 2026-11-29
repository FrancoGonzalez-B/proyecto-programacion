from datetime import datetime
from interfaz.servicio_simulado import ServicioEstacionamientoSimulado
from reportes.procesador_reportes import resumir_recaudacion


def ejecutar_pruebas_reportes() -> None:
    servicio = ServicioEstacionamientoSimulado()

    # Escenario 1: Período vacío (sin pagos registrados en octubre 2026)
    rep_vacio = resumir_recaudacion(
        servicio.obtener_pagos(),
        fecha_inicio=datetime(2026, 10, 1, 0, 0),
        fecha_fin=datetime(2026, 10, 31, 23, 59),
    )
    assert rep_vacio["total_general"] == 0
    assert rep_vacio["cantidad_pagos"] == 0
    print("OK Escenario 1 (Período vacío):", rep_vacio)

    # Escenario 2: Período con pagos de las 3 modalidades (noviembre 2026)
    # - Suscripción mensual ABCD12: $65.000
    # - Estadía por minuto EFGH34 (2 min): $60
    # - Estadía diaria IJKL56 (2 días): $24.000
    rep_nov = resumir_recaudacion(
        servicio.obtener_pagos(),
        fecha_inicio=datetime(2026, 11, 1, 0, 0),
        fecha_fin=datetime(2026, 11, 30, 23, 59),
    )
    assert rep_nov["por_modalidad"]["mensual"]["monto"] == 65000
    assert rep_nov["por_modalidad"]["minuto"]["monto"] == 60
    assert rep_nov["por_modalidad"]["diaria"]["monto"] == 24000
    assert rep_nov["total_general"] == 89060
    assert rep_nov["cantidad_pagos"] == 3
    print("OK Escenario 2 (Tres modalidades):", rep_nov["por_modalidad"], "Total:", rep_nov["total_general"])

    # Escenario 3: Suscripción con múltiples estadías cubiertas cuenta el pago mensual una sola vez
    estadias_abcd12 = [e for e in servicio.obtener_historial_estadias() if e["patente"] == "ABCD12"]
    assert len(estadias_abcd12) == 2
    assert all(e["monto_cobrado"] == 0 for e in estadias_abcd12)
    assert rep_nov["por_modalidad"]["mensual"]["cantidad"] == 1
    assert rep_nov["por_modalidad"]["mensual"]["monto"] == 65000
    print("OK Escenario 3 (Suscripción con 2 estadías cubiertas -> 1 solo pago mensual de $65.000).")


if __name__ == "__main__":
    ejecutar_pruebas_reportes()