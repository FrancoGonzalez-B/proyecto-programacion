# Sistema de gestión y cobro de estacionamiento

Proyecto de Programación 2. La aplicación de escritorio sirve para registrar vehículos, controlar sus entradas y salidas y revisar cuánto se ha recaudado. El proyecto usa Python, Tkinter, SQLAlchemy y SQLite.

## Equipo

| Integrante | GitHub | Aporte |
| --- | --- | --- |
| Franco González | [@FrancoGonzalez-B](https://github.com/FrancoGonzalez-B) | Reglas de cobro, clases de dominio y servicio de estacionamiento |
| Gabriel Rivas | [@Nvyffrvn19](https://github.com/Nvyffrvn19) | Base de datos, repositorio SQLite y datos de demostración |
| Sebastian SanMartin | [@HermoSanMartin](https://github.com/HermoSanMartin) | Ventanas de Tkinter, filtros y reportes |

## Tarifas acordadas

| Modalidad | Tarifa |
| --- | ---: |
| Por minuto | $50 por minuto iniciado |
| Diaria | $4.000 por bloque iniciado de 24 horas |
| Mensual | $35.000 por 30 días |

En las modalidades por minuto y diaria se cobra al menos un bloque. Si el vehículo entra con una suscripción vigente, esa estadía queda cubierta hasta que salga.

## Instalación y ejecución

Se necesita Python 3.10 o posterior con Tkinter. Con tu entorno virtual activo, ejecuta desde la carpeta del proyecto:

```bash
python -m pip install -r requirements.txt
python main.py
```

La aplicación usa `estacionamiento.db` por defecto. Para probar con datos de ejemplo en otra base, genérala y abre esa misma ruta:

```bash
python -B -m scripts.generar_datos --ruta demo.db
python main.py --db demo.db
```

El generador se detiene si la ruta ya existe. Si ya generaste `demo.db`, puedes volver a abrirla con el segundo comando.

## Ejemplo de uso

Registra un vehículo, ingrésalo por minuto y registra la salida 1 minuto y 10 segundos después. El cobro es de $100 porque se cobran dos minutos iniciados. Luego revisa el historial para ubicar el pago.

## Pruebas y documentación

```bash
python -B -m unittest discover -s tests -v
```

- [Informe en preparación](docs/INFORME.md)
- [Nueve casos de verificación](docs/PRUEBAS.md)
- [Borrador del diagrama UML](UML.md)
- [Contrato entre módulos](CONTRATO.md)
