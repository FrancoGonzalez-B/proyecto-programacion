# Casos de verificación

Ejecutar desde la raíz del proyecto, con las dependencias instaladas y una sesión gráfica disponible:

```bash
python -B -m unittest discover -s tests -v
python -B -m scripts.verificar_tkinter
```

El script utiliza una base SQLite temporal, llama a las acciones de los formularios de Tkinter e intercepta los cuadros de diálogo para comprobar sus mensajes. En los casos de estadías se usan fechas fijas. El caso de recaudación consulta todos los pagos registrados en la base de prueba, incluida la contratación mensual ingresada durante la ejecución. [Salida de la verificación](EVIDENCIA.md)

| Nº | Caso del enunciado | Resultado esperado | Resultado observado |
| --- | --- | --- | --- |
| 1 | Registrar `AA1122`, ingresarlo el `2026-11-01` a las `08:00:00` y registrar la salida. Consultar la lista de presentes antes y después. | La patente aparece al ingresar y sale de la lista al cerrar la estadía. | Correcto. La lista mostró `AA1122` y quedó vacía después de registrar la salida. |
| 2 | Salir de la estadía por minuto del caso 1 a las `08:01:10`. | La duración es 1 minuto y 10 segundos. El cobro por dos minutos iniciados es de $100. | Correcto. La ventana informó `0:01:10` y $100. |
| 3 | Registrar dos estadías diarias con duraciones de 24 horas y de 24 horas y 1 minuto. | Los cobros respectivos son $4.000 y $8.000. | Correcto. Se informaron los dos cobros esperados. |
| 4 | Contratar un plan que empieza el `2026-11-01 08:00:00`. Ingresar un minuto antes del vencimiento y salir un minuto después. | La estadía queda cubierta hasta la salida. El cobro es $0 y permanece un solo pago de contratación para esa patente. | Correcto. La salida mostró $0 y se encontró un único pago por la patente. |
| 5 | Ingresar el `2026-12-01 08:00:00`, justo al vencer el plan, eligiendo modalidad diaria. | La suscripción vencida no cubre el nuevo ingreso. | Correcto. La estadía activa se guardó en modalidad diaria. |
| 6 | Volver a ingresar la misma patente sin cerrar la estadía activa. | Se rechaza el segundo ingreso y la primera estadía sigue activa. | Correcto. La ventana avisó que ya existía una estadía activa y la lista conservó una sola. |
| 7 | Cerrar la aplicación y reabrir la misma base SQLite. | Se conservan vehículos, estadías, pagos y presentes. | Correcto. Se recuperaron 4 vehículos, 6 estadías, 4 pagos y 1 vehículo presente. |
| 8 | Contratar un plan y completar dos estadías cubiertas. Consultar la recaudación de todas las operaciones de esta tabla. | El reporte cuenta un único pago mensual de $35.000. El total, con los cobros de los casos 2 y 3, es de $47.100. | Correcto. La recaudación mostró un pago mensual de $35.000 y cuatro pagos por $47.100 en total. |
| 9 | Intentar registrar un vehículo con patente vacía y una salida anterior al ingreso. | Se informa cada error y se puede seguir usando la interfaz. El vehículo presente conserva su estadía activa. | Correcto. Se observaron los dos avisos y la ventana siguió operativa con una estadía activa. |

La suite también prueba la superposición de suscripciones, el límite de los filtros y la reversión de escrituras fallidas. [Evidencias de integridad](PERSISTENCIA.md#15-evidencias-de-integridad)

## Pruebas adicionales de la ampliación

| Grupo | Pruebas aprobadas |
| --- | ---: |
| Patentes: dominio y ORM | 19/19 |
| CRUD en memoria | 13/13 |
| CRUD SQLite y adaptador | 16/16 |
| Suite integrada (incluye 62 originales) | 110/110 |

Los casos cubren normalización, formatos inválidos, duplicados, edición completa, contacto obligatorio, eliminación sin historial, protección de estadías activas y cerradas, suscripciones y pagos, persistencia tras reapertura e integración del adaptador. Los nueve casos gráficos originales se repitieron correctamente. La comprobación manual del CRUD gráfico fue informada como funcional; no se dispone de un registro individual de cada interacción manual.

```bash
python -B -m unittest discover -s tests -p "test_patentes.py" -v
python -B -m unittest discover -s tests -p "test_crud_vehiculos.py" -v
```
