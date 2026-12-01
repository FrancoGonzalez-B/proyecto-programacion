# Capa de persistencia

## 1. Descripcion

La capa de persistencia del sistema de estacionamiento
utiliza SQLAlchemy y SQLite para almacenar permanentemente
vehiculos, estadias, suscripciones y pagos.

El repositorio implementa las operaciones definidas en
el contrato compartido del proyecto y permite que el
servicio de estacionamiento funcione independientemente
del mecanismo de almacenamiento.

## 2. Tecnologias

- Python 3.10 o superior.
- SQLAlchemy 2.0.58.
- SQLite.
- unittest para pruebas automatizadas.

Entorno de desarrollo verificado:

- Python 3.14.10.
- SQLite 3.50.4.
- SQLAlchemy 2.0.58.

## 3. Estructura

| Archivo | Responsabilidad |
| --- | --- |
| persistencia/database.py | Motor, sesiones y creacion de tablas |
| persistencia/modelos.py | Modelos ORM y restricciones |
| persistencia/repositorio.py | Operaciones y consultas |
| tests/test_modelos.py | Pruebas de integridad relacional |
| tests/test_persistencia.py | Pruebas del repositorio y transacciones |
| tests/test_patentes.py | Validación estructural en dominio y ORM |
| tests/test_crud_vehiculos.py | CRUD en memoria, SQLite y adaptador |
| scripts/generar_datos.py | Generacion de datos de demostracion |
| requirements.txt | Dependencias externas |

## 4. Arquitectura

```mermaid
flowchart TD
    A[Interfaz o generador de datos]
    B[ServicioEstacionamiento]
    C[RepositorioSQLite]
    D[Modelos SQLAlchemy]
    E[(SQLite)]

    A --> B
    B --> C
    C --> D
    D --> E
```

Las entidades de dominio se mantienen independientes
de SQLAlchemy.

El repositorio convierte las entidades de dominio en
modelos de persistencia y reconstruye las entidades
al recuperar informacion.

El servicio conserva la responsabilidad de validar las
reglas de negocio y calcular los importes.

La integracion del repositorio con el servicio fue
verificada mediante las pruebas de negocio existentes.

## 5. Modelo relacional

```mermaid
erDiagram
    VEHICULOS ||--o{ ESTADIAS : registra
    VEHICULOS ||--o{ SUSCRIPCIONES : contrata
    ESTADIAS o|--o| PAGOS : origina
    SUSCRIPCIONES o|--o| PAGOS : origina

    VEHICULOS {
        string patente PK
        string responsable
        string contacto
    }

    ESTADIAS {
        integer id PK
        string patente FK
        datetime ingreso
        datetime salida
        string modalidad
    }

    SUSCRIPCIONES {
        integer id PK
        string patente FK
        datetime inicio
        datetime termino
    }

    PAGOS {
        integer id PK
        integer estadia_id FK
        integer suscripcion_id FK
        datetime fecha
        integer monto
    }
```

Cada pago debe pertenecer exclusivamente a una estadia
o a una suscripcion.

Las dos claves foraneas del pago son individualmente
opcionales, pero una restriccion CHECK exige que
exactamente una de ellas tenga un valor.

## 6. Diagrama de clases de persistencia

```mermaid
classDiagram
    class Base

    class Vehiculo {
        +str patente
        +str responsable
        +str contacto
    }

    class Estadia {
        +int id
        +str patente
        +datetime ingreso
        +datetime salida
        +str modalidad
    }

    class Suscripcion {
        +int id
        +str patente
        +datetime inicio
        +datetime termino
    }

    class Pago {
        +int id
        +int estadia_id
        +int suscripcion_id
        +datetime fecha
        +int monto
    }

    class RepositorioEstacionamiento {
        <<interface>>
    }

    class RepositorioSQLite {
        -motor
        -fabrica_sesiones
        +guardar_vehiculo()
        +buscar_vehiculo()
        +actualizar_vehiculo(patente_original, vehiculo)
        +eliminar_vehiculo(patente)
        +listar_vehiculos()
        +buscar_estadia_activa()
        +abrir_estadia()
        +cerrar_estadia()
        +listar_suscripciones()
        +guardar_contratacion()
        +listar_presentes()
        +listar_estadias()
        +listar_estadias_cerradas()
        +listar_pagos()
        +cerrar()
    }

    Base <|-- Vehiculo
    Base <|-- Estadia
    Base <|-- Suscripcion
    Base <|-- Pago

    Vehiculo "1" -- "0..*" Estadia
    Vehiculo "1" -- "0..*" Suscripcion
    Estadia "0..1" -- "0..1" Pago
    Suscripcion "0..1" -- "0..1" Pago

    RepositorioEstacionamiento <|.. RepositorioSQLite

    RepositorioSQLite ..> Vehiculo
    RepositorioSQLite ..> Estadia
    RepositorioSQLite ..> Suscripcion
    RepositorioSQLite ..> Pago

    note for Pago "Origen exclusivo: estadia XOR suscripcion"
```

Las cuatro clases representan modelos ORM de persistencia,
no las entidades de dominio del mismo nombre.

RepositorioSQLite satisface estructuralmente el protocolo
RepositorioEstacionamiento sin requerir herencia explicita.

## 7. Restricciones de integridad

### Vehiculos

- Patente como clave primaria.
- Patente no vacia.
- Patente normalizada.
- CHECK `ck_vehiculo_patente_formato_chileno` en tablas nuevas: dos letras y cuatro dígitos, cuatro letras y dos dígitos, dos letras y tres dígitos o tres letras y dos dígitos.
- Responsable y contacto obligatorios.

### Estadias

- Clave primaria autoincremental.
- Clave foranea hacia vehiculos.
- Modalidad limitada a minuto, diaria o mensual.
- Fecha de salida no anterior al ingreso.
- Una sola estadia activa por vehiculo mediante
  un indice unico parcial.

### Suscripciones

- Clave primaria autoincremental.
- Clave foranea hacia vehiculos.
- Termino posterior al inicio.
- Combinacion de patente e inicio unica.
- Prevencion de superposiciones mediante el repositorio.
- Vigencia de 30 dias definida por el dominio.

### Pagos

- Clave primaria autoincremental.
- Monto positivo.
- Origen exclusivo entre estadia y suscripcion.
- Un maximo de un pago por cada origen.
- Claves foraneas habilitadas en cada conexion.

## 8. Transacciones

Las operaciones de cierre de estadia y contratacion
de suscripcion se realizan atomicamente.

El repositorio utiliza sesiones SQLAlchemy y
BEGIN IMMEDIATE para adquirir el bloqueo de escritura
antes de comprobar las restricciones de negocio.

Si una operacion falla, la transaccion se revierte.

```mermaid
flowchart TD
    A[Iniciar transaccion]
    B[Guardar estadia o suscripcion]
    C[Guardar pago cuando corresponda]
    D{Operacion exitosa}
    E[Commit]
    F[Rollback]

    A --> B
    B --> C
    C --> D
    D -->|Si| E
    D -->|No| F
```

Las pruebas de rollback utilizan triggers en archivos
SQLite temporales para provocar fallos reales durante
la insercion de pagos.

## 9. Instalacion

Desde la raiz del proyecto:

```bash
python3 -m venv .venv
```

Activar el entorno virtual en macOS o Linux:

```bash
source .venv/bin/activate
```

En Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Instalar las dependencias:

```bash
python -m pip install -r requirements.txt
```

## 10. Uso del repositorio

```python
from persistencia.repositorio import RepositorioSQLite

repositorio = RepositorioSQLite()

try:
    vehiculos = repositorio.listar_vehiculos()
    presentes = repositorio.listar_presentes()
    pagos = repositorio.listar_pagos()

    for vehiculo in vehiculos:
        print(
            vehiculo.patente,
            vehiculo.responsable,
            vehiculo.contacto,
        )

    print(presentes)
    print(pagos)

finally:
    repositorio.cerrar()
```

Por defecto se utiliza el archivo estacionamiento.db
en la raiz del proyecto.

Las tablas se crean automaticamente cuando no existen.

Tambien es posible utilizar una ruta personalizada:

```python
repositorio = RepositorioSQLite("otra_base.db")
```

Para pruebas temporales:

```python
repositorio = RepositorioSQLite(":memory:")
```

## 11. Integracion con el servicio

```python
from persistencia.repositorio import RepositorioSQLite
from servicios.estacionamiento import ServicioEstacionamiento

repositorio = RepositorioSQLite()

servicio = ServicioEstacionamiento(
    repositorio,
    50,
    4000,
    35000,
)
```

Las tarifas anteriores corresponden a los valores
definitivos acordados por el equipo:

- Minuto iniciado: $50 CLP.
- Bloque iniciado de 24 horas: $4.000 CLP.
- Suscripcion de 30 dias: $35.000 CLP.

Estos valores coinciden con el generador de datos
de demostracion y deben mantenerse sincronizados
con la configuracion general del proyecto.

## 12. Consultas

El repositorio permite consultar:

- Vehiculos mediante patente normalizada.
- Todos los vehiculos registrados, ordenados por patente.
- Estadias activas.
- Historial de estadias.
- Estadias cerradas.
- Suscripciones por vehiculo.
- Pagos y recaudacion.

El metodo listar_vehiculos() devuelve una lista de
entidades Vehiculo del dominio, ordenadas de forma
ascendente por patente.

Si no existen vehiculos registrados, devuelve una
lista vacia. Las entidades recuperadas son independientes
de la sesion ORM y sus modificaciones no alteran
automaticamente los registros almacenados.

Esta consulta permite alimentar la tabla de vehiculos
registrados de la interfaz Tkinter sin exponer
directamente los modelos SQLAlchemy.

Los filtros de estadias utilizan la fecha de ingreso.
Los filtros de pagos utilizan la fecha del pago.

Los periodos tienen inicio inclusivo y termino exclusivo.

```python
from datetime import datetime

pagos = repositorio.listar_pagos(
    desde=datetime(2026, 11, 1),
    hasta=datetime(2026, 12, 1),
    modalidad="minuto",
)
```

## 13. Datos de demostracion

Ejecutar:

```bash
python -B -m scripts.generar_datos
```

El comando genera estacionamiento_demo.db con datos
ficticios y fechas reproducibles.

Para generar una base en otra ubicacion:

```bash
python -B -m scripts.generar_datos --ruta otra_demo.db
```

El generador no sobrescribe archivos existentes.

Resultados esperados:

| Informacion | Cantidad |
| --- | ---: |
| Vehiculos | 6 |
| Estadias | 7 |
| Estadias cerradas | 4 |
| Estadias activas | 3 |
| Suscripciones | 2 |
| Pagos | 4 |
| Recaudacion | $77.000 |

Distribucion de recaudacion:

| Modalidad | Pagos | Monto |
| --- | ---: | ---: |
| Minuto | 1 | $3.000 |
| Diaria | 1 | $4.000 |
| Mensual | 2 | $70.000 |
| Total | 4 | $77.000 |

Las bases de datos generadas se excluyen de Git.

## 14. Pruebas automatizadas

Pruebas de modelos:

```bash
python -B -m unittest tests.test_modelos -v
```

Pruebas del repositorio:

```bash
python -B -m unittest tests.test_persistencia -v
```

Suite completa:

```bash
python -B -m unittest discover -s tests -v
```

Pruebas independientes de reportes:

```bash
python -B -m tests.test_reportes
```

Resultados historicos del entorno temporal de integracion de la
persistencia. Las cifras de la entrega integrada se registran en la
[evidencia de ejecucion](EVIDENCIA.md).

| Categoria | Resultado |
| --- | --- |
| Modelos ORM | 18 de 18 |
| Repositorio SQLite | 26 de 26 |
| Servicio de estacionamiento | 11 de 11 |
| Suite completa unittest | 55 de 55 |
| Escenarios de reportes | 3 de 3 |

La suite completa finalizo correctamente en 0.162
segundos, sin fallos ni errores.

Las cuatro pruebas especificas de listar_vehiculos()
finalizaron correctamente en 0.023 segundos.

Adicionalmente se ejecutaron las 11 pruebas existentes
del servicio sustituyendo temporalmente el repositorio
en memoria por RepositorioSQLite, con resultado exitoso.

## 15. Evidencias de integridad

Las pruebas verifican:

- Creacion automatica de tablas.
- Integridad de claves primarias y foraneas.
- Prevencion de patentes duplicadas.
- Prevencion de estadias activas duplicadas.
- Prevencion de suscripciones superpuestas.
- Origen exclusivo de pagos.
- Independencia de las entidades recuperadas.
- Listado de vehiculos en una base de datos vacia.
- Recuperacion de todos los vehiculos registrados.
- Ordenamiento ascendente por patente.
- Conservacion de los atributos de los vehiculos.
- Atomicidad de operaciones compuestas.
- Rollback ante fallos reales de escritura.
- Persistencia al cerrar y reabrir SQLite.
- Consultas mediante filtros combinados.

## 16. Consideraciones y limites

- La prevencion de suscripciones superpuestas se realiza
  mediante el repositorio, no mediante un trigger permanente.
- La creacion automatica de tablas no constituye un
  mecanismo de migracion de esquemas existentes.
- Las fechas de demostracion son fijas.
- Las tarifas de demostracion coinciden con las
  tarifas definitivas acordadas por el equipo.
- Las consultas devuelven entidades de dominio.
- El adaptador Tkinter consulta las estadias junto con su pago asociado
  mediante `listar_estadias_con_monto()`. Los pagos se consultan por
  separado para el reporte de recaudacion.

## 17. Actualización y eliminación de vehículos

`actualizar_vehiculo(patente_original, vehiculo)` y `eliminar_vehiculo(patente)` usan el contexto de transacción existente con `BEGIN IMMEDIATE`. Se comprueba si hay estadías o suscripciones antes de cambiar la clave primaria o eliminar el vehículo. Los pagos tienen uno de esos dos orígenes, por lo que quedan protegidos. Se permite actualizar responsable y contacto aun con historial. Se rechazan patentes duplicadas y registros inexistentes.

La validación estructural no acredita una inscripción oficial. `create_all()` no incorpora el nuevo CHECK a tablas existentes. Para demostraciones se recomienda una base nueva, sin sobrescribir la anterior; una base con datos reales requiere respaldo y migración explícita.

La verificación posterior añade 19 pruebas de patentes y 29 de CRUD. La suite integrada actual aprobó 110 pruebas en macOS; véase [evidencia](EVIDENCIA.md).
