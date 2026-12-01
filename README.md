# Sistema de gestión y cobro de estacionamiento

Proyecto de Programación 2. La aplicación de escritorio sirve para registrar vehículos, controlar sus entradas y salidas y revisar cuánto se ha recaudado. El proyecto usa Python, Tkinter, SQLAlchemy y SQLite.

## Equipo

| Integrante | GitHub | Aporte |
| --- | --- | --- |
| Franco González | [@FrancoGonzalez-B](https://github.com/FrancoGonzalez-B) | Reglas de cobro, clases de dominio y servicio de estacionamiento |
| Gabriel Rivas | [@Nvyffrvn19](https://github.com/Nvyffrvn19) | Base de datos, repositorio SQLite, datos de demostración y ampliación posterior de validación y CRUD de vehículos |
| Sebastian SanMartin | [@HermoSanMartin](https://github.com/HermoSanMartin) | Ventanas de Tkinter, filtros y reportes |

## Gestión de vehículos

En la pestaña Vehículos se puede registrar, consultar, editar y eliminar registros. Selecciona una fila para editar sus datos o solicitar su eliminación. Si tiene estadías o suscripciones asociadas, solo se permite modificar responsable y contacto; la patente y el registro se conservan para proteger el historial.

Se aceptan cuatro estructuras de patente: dos letras y cuatro dígitos, cuatro letras y dos dígitos, dos letras y tres dígitos, o tres letras y dos dígitos. Se convierten a mayúsculas y se eliminan espacios, puntos y guiones. Esta validación estructural no verifica inscripción oficial ni cubre todas las series especiales.

Las bases nuevas incorporan la restricción de formato en SQLite. Las bases existentes no se migran automáticamente: conserva un respaldo y utiliza una base nueva para demostraciones; los datos reales requieren una migración explícita.

## Tarifas acordadas

| Modalidad | Tarifa |
| --- | ---: |
| Por minuto | $50 por minuto iniciado |
| Diaria | $4.000 por bloque iniciado de 24 horas |
| Mensual | $35.000 por 30 días |

En las modalidades por minuto y diaria se cobra al menos un bloque. Si el vehículo entra con una suscripción vigente, esa estadía queda cubierta hasta que salga.

## Instalación y ejecución

Se necesita Python 3.10 o posterior con Tkinter. Desde la raíz del proyecto, crea un entorno virtual y actívalo.

**Windows PowerShell**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS o Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Con el entorno activo, instala las dependencias y abre la aplicación.

```bash
python -m pip install -r requirements.txt
python main.py
```

La aplicación usa `estacionamiento.db` por defecto. Para probar con datos de ejemplo en otra base, genérala y abre esa misma ruta:

```bash
python -B -m scripts.generar_datos --ruta demo.db
python main.py --db demo.db
```

El generador se detiene si `demo.db` ya existe. Para volver a usar esos datos, abre directamente la base con el segundo comando. Las fechas de la demostración son fijas, así que la vigencia de los planes de ejemplo depende de la fecha consultada.

## Ejemplo de uso

1. En **Vehículos**, registra la patente `AA1122`, el nombre del responsable y un dato de contacto.
2. En **Ingresos y Salidas**, registra el ingreso por minuto con `2026-11-01 08:00:00` y la salida con `2026-11-01 08:01:10`. La duración es de 1 minuto y 10 segundos. El cobro es de $100 por los dos minutos iniciados.
3. En **Historial de Estadías y Pagos**, busca la patente para ver el pago. En **Reporte de Recaudación**, consulta el total y el desglose por modalidad.

## Pruebas y documentación

```bash
python -B -m unittest discover -s tests -v
python -B -m scripts.verificar_tkinter
```

La suite actual contiene 110 pruebas automatizadas. El segundo comando necesita una sesión gráfica. Ejecuta los formularios de Tkinter con una base SQLite temporal.

- [Informe técnico](docs/INFORME.md)
- [Nueve casos de verificación](docs/PRUEBAS.md)
- [Evidencia de ejecución](docs/EVIDENCIA.md)
- [Diagrama de clases UML](UML.md)
- [Contrato entre módulos](CONTRATO.md)
