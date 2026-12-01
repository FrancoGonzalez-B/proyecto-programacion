# Evidencia de ejecución

Verificación en Windows con Python 3.12.14, SQLAlchemy 2.0.58 y Tkinter. Los comandos se ejecutaron desde una copia limpia del paquete de entrega. El [informe](INFORME.md) explica el diseño y la [matriz](PRUEBAS.md) detalla el resultado esperado y observado de cada caso.

## Suite automatizada

Comando `python -B -m unittest discover -s tests -v`

```text
Ran 62 tests
OK
```

La suite incluye 18 pruebas de modelos, 26 de persistencia, 11 del servicio y 7 de reportes y adaptación a Tkinter. Entre ellas están la reversión de operaciones si falla un pago, la reapertura de SQLite, el aviso por rangos invertidos y la separación de teléfono y correo.

## Nueve casos de Tkinter y SQLite

Comando `python -B -m scripts.verificar_tkinter`

```text
Casos 1 y 2: entrada, salida y $100 por 70 segundos
Caso 3: $4.000 por 24 horas y $8.000 por 24 horas y un minuto
Caso 4: cobertura mensual incluso al salir después del vencimiento
Caso 5: entrada diaria al vencimiento exacto
Caso 6: rechazo de ingreso duplicado
Caso 8: un solo pago mensual de $35.000, total $47.100
Caso 9: mensajes de validación y la ventana sigue operativa
Caso 7: historial, pagos y presentes tras reabrir SQLite
```

La ejecución usa los widgets y las acciones de los formularios de Tkinter con una base SQLite temporal. La ventana se mantiene oculta y se interceptan los cuadros de diálogo para comprobar sus mensajes. El caso 7 se ejecuta al final porque vuelve a abrir la base. La salida es evidencia automatizada de la interacción y de la persistencia.

## Base de demostración

La base se generó por separado con `python -B -m scripts.generar_datos --ruta demo.db`. Al abrir esa ruta, se recuperaron 6 vehículos, 7 estadías, 2 suscripciones y 4 pagos por $77.000. Se comprobó que los seis contactos de la demostración aparecen en la columna Correo y que ambos filtros muestran un aviso y conservan la vista anterior al recibir un rango invertido.

## Verificación posterior en macOS — 1 de diciembre de 2026

Resultados de la ampliación de validación y CRUD, conservando arriba la evidencia histórica de Windows. En el entorno macOS del integrante responsable de persistencia se ejecutó:

```text
python -B -m unittest discover -s tests -v
Ran 110 tests in 0.310s
OK
```

Distribución: 18 modelos, 26 persistencia, 11 servicio, 7 reportes y adaptación, 19 patentes y 29 CRUD. Las 29 pruebas específicas de CRUD se aprobaron en 0.091 s. El commit de testing es `b1ec961`.

Se volvió a ejecutar `python -B -m scripts.verificar_tkinter` y se obtuvieron los mismos ocho mensajes correspondientes a los nueve casos originales indicados arriba, incluido el total de $47.100 y la reapertura de SQLite. El integrante informó además que el CRUD gráfico funciona correctamente. Esta comprobación manual no equivale a una prueba automatizada de cada botón nuevo.
