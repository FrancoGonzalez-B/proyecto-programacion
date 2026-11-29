# Contrato provisional para dominio y servicios

Requiere Python 3.10 o posterior. Desde la carpeta que contiene `dominio/`, `servicios/` y `tests/`, ejecutar `python -B -m unittest discover -s tests -v`. Las pruebas usan un repositorio en memoria y solo la biblioteca estándar. Las tarifas de $50 por minuto, $4.000 por día y $35.000 por mes son ejemplos de prueba. El equipo debe fijar los valores definitivos y pasarlos al construir el servicio.

## Tkinter → servicio

| Operación | Resultado |
|---|---|
| `registrar_vehiculo(patente, responsable, contacto)` | `Vehiculo` con esas tres propiedades |
| `consultar_vehiculo(patente)` | `Vehiculo` encontrado |
| `registrar_ingreso(patente, fecha_ingreso, modalidad=None)` | `Estadia` con `patente`, `ingreso`, `modalidad` y `salida` |
| `registrar_salida(patente, fecha_salida)` | `ResultadoSalida` con `duracion` (`timedelta`), `modalidad` y `monto` (pesos enteros) |
| `contratar_suscripcion(patente, inicio, fecha_pago)` | `Suscripcion` con `patente`, `inicio` y `termino` |

Las fechas son `datetime` locales sin zona horaria y se pasan explícitamente. Para operar con la hora actual, la interfaz puede inyectar `datetime.now()` al momento de la acción. El inicio de vigencia y la fecha efectiva del pago se reciben por separado. La patente se recorta y se convierte a mayúsculas. Las modalidades devueltas son valores de `Modalidad` (`minuto`, `diaria`, `mensual`). En ingreso se aceptan `minuto` y `diaria`, o se puede omitir la selección si existe cobertura mensual. Los errores de negocio se comunican mediante `ValueError` con un mensaje en español.

## Servicio → repositorio

`RepositorioEstacionamiento` enumera las firmas. Las búsquedas individuales devuelven `None` cuando no hay coincidencias. `listar_suscripciones` devuelve las de la patente indicada. Las entidades leídas deben poder modificarse en memoria sin alterar el almacenamiento hasta que se invoque una escritura.

- `guardar_vehiculo` y `abrir_estadia` deben rechazar, respectivamente, la patente duplicada y una segunda estadía activa.
- `cerrar_estadia(estadia, pago)` persiste la salida y el pago en la misma transacción. `pago` es `None` si la estadía queda cubierta por una suscripción.
- `guardar_contratacion(suscripcion, pago)` rechaza períodos superpuestos para la misma patente y guarda ambos registros en una sola transacción. Los intervalos contiguos son válidos.
- Cada `Pago` expone `origen`, `patente`, `modalidad`, `fecha` y `monto`. `origen` es la estadía cerrada o suscripción que generó el pago.

El equipo debe acordar las firmas adicionales de presentes, historiales y reportes cuando conecte la interfaz y el adaptador SQLite.

## Consultas para integrar

Estas firmas complementarias son una propuesta para que persistencia e interfaz puedan empezar con registros de prueba. Los filtros ausentes se representan con `None`. Los períodos usan inicio inclusivo y fin exclusivo.

| Consulta del servicio | Datos devueltos |
|---|---|
| `listar_presentes()` | Filas con patente, ingreso y modalidad |
| `listar_estadias(patente=None, desde=None, hasta=None, modalidad=None)` | Filas con patente, ingreso, salida y modalidad. El período filtra por ingreso |
| `listar_pagos(patente=None, desde=None, hasta=None, modalidad=None)` | Filas con patente, fecha, monto y modalidad. El período filtra por fecha de pago |

Para trabajar en paralelo, persistencia puede probar los registros con una SQLite temporal e interfaz puede devolver estas mismas filas desde un servicio simulado. Confirmen con el equipo el tipo concreto de las filas antes de integrar.

## Escenarios de referencia

Con las tarifas de ejemplo, una estadía de 70 segundos cuesta $100. Una diaria de 24 horas cuesta $4.000 y una de 24 horas y 1 minuto cuesta $8.000. Una suscripción iniciada el 1 de noviembre de 2026 a las 08:00 termina el 1 de diciembre a las 08:00. Un ingreso anterior al término queda cubierto incluso si la salida es posterior. El reporte cuenta el pago de $35.000 de la contratación una sola vez.
