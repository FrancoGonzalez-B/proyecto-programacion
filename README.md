# Sistema de gestión y cobro de estacionamiento

Proyecto de Programación 2. La aplicación de escritorio sirve para registrar vehículos, controlar sus entradas y salidas y revisar cuánto se ha recaudado. El proyecto usa Python, Tkinter, SQLAlchemy y SQLite.

## Equipo

| Integrante | GitHub | Aporte |
| --- | --- | --- |
| Franco González | [@FrancoGonzalez-B](https://github.com/FrancoGonzalez-B) | Reglas de cobro, clases de dominio y servicio de estacionamiento |
| Gabriel Rivas | [@Nvyffrvn19](https://github.com/Nvyffrvn19) | Base de datos, repositorio SQLite y datos de demostración |
| Hermo (nombre completo por confirmar) | [@HermoSanMartin](https://github.com/HermoSanMartin) | Ventanas de Tkinter, filtros y reportes |

## Tarifas acordadas

| Modalidad | Tarifa |
| --- | ---: |
| Por minuto | $50 por minuto iniciado |
| Diaria | $4.000 por bloque iniciado de 24 horas |
| Mensual | $35.000 por 30 días |

En las modalidades por minuto y diaria se cobra al menos un bloque. Si el vehículo entra con una suscripción vigente, esa estadía queda cubierta hasta que salga.

## Cómo ejecutar la versión actual

Se necesita Python 3.10 o posterior con Tkinter. Desde la carpeta del proyecto, ejecuta:

```bash
python main.py
```

Esta versión abre la interfaz con datos simulados. El repositorio SQLite y el generador de datos están en el [PR de persistencia](https://github.com/FrancoGonzalez-B/proyecto-programacion/pull/2). Cuando se integre la conexión real, queda por validar y documentar aquí la instalación con `requirements.txt`, la generación de datos y la apertura de la base de demostración.

## Ejemplo de uso

Registra un vehículo, ingrésalo con la modalidad por minuto y registra la salida 1 minuto y 10 segundos después. Con la tarifa acordada, el cobro esperado es de $100 porque se cobran dos minutos. Luego revisa el historial para ubicar el pago. El ejemplo describe el resultado esperado con las tarifas finales, pendiente de comprobar en Tkinter con SQLite.

## Pruebas y documentación

```bash
python -B -m unittest discover -s tests -v
python -B -m tests.test_reportes
```

- [Informe en preparación](docs/INFORME.md)
- [Nueve casos de verificación](docs/PRUEBAS.md)
- [Borrador del diagrama UML](UML.md)
- [Contrato entre módulos](CONTRATO.md)
