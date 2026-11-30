# Informe del proyecto de estacionamiento

## Diseño y reglas de cobro

Organizamos el programa en módulos para que cada parte pueda probarse por separado. En `dominio/cobros.py`, la clase abstracta `ModalidadCobro` define `calcular_importe`. Sus tres subclases aplican las reglas de minuto, día y mes. Al registrar una salida, el servicio llama al mismo método sobre la modalidad elegida al ingresar. La tarifa se guarda en un atributo privado y su setter acepta solo enteros positivos.

En `dominio/entidades.py`, `Vehiculo` valida la patente y el contacto, y `Estadia` valida que la salida no sea anterior al ingreso. `Suscripcion` calcula los 30 días de vigencia y comprueba si dos períodos se superponen. El servicio guarda la modalidad cuando abre la estadía. Por eso, si el plan vence mientras el vehículo sigue adentro, la estadía mantiene la cobertura hasta la salida. El dinero del plan se registra al contratarlo.

## Reportes y datos

En `reportes/procesador_reportes.py`, `filter` con expresiones `lambda` selecciona los registros, `map` prepara las filas y `reduce` suma los importes. `filtrar_pagos` y `resumir_recaudacion` trabajan con los datos que reciben como argumentos. Tkinter llama estas funciones para preparar sus tablas y el reporte.

El PR de Gabriel contiene los modelos SQLite, el repositorio con SQLAlchemy y un generador de datos. El repositorio guarda juntos la salida y su pago, o la suscripción y su pago. El resultado de integración con la aplicación de escritorio todavía se debe registrar; por ahora `main.py` abre el servicio simulado.

## Evidencia disponible

| Comando | Resultado observado | Alcance |
| --- | --- | --- |
| `python -B -m unittest discover -s tests` | 11 pruebas, OK | Servicio y cobros con repositorio en memoria |
| `python -B -m tests.test_reportes` | 3 escenarios, OK | Período vacío, tres modalidades y una sola recaudación mensual para dos estadías cubiertas, con datos simulados |

La [tabla de pruebas](PRUEBAS.md) separa la evidencia disponible de la verificación en Tkinter y SQLite. El [UML](../UML.md) describe las clases de dominio y servicio. Al integrar, actualizaremos el UML con los modelos y la conexión final y agregaremos al informe los resultados observados al usar la aplicación completa.
