# Diagrama de clases del estacionamiento

## Dominio y servicio

```mermaid
classDiagram
    class ModalidadCobro {
        <<abstract>>
        -__tarifa: int
        +tarifa: int
        +calcular_importe(duracion) int
    }
    class CobroPorMinuto
    class CobroDiario
    class CobroMensual {
        +importe_contratacion() int
    }
    ModalidadCobro <|-- CobroPorMinuto
    ModalidadCobro <|-- CobroDiario
    ModalidadCobro <|-- CobroMensual
    class Vehiculo {
        -__patente: str
        -__responsable: str
        -__contacto: str
    }
    class Estadia {
        -__patente: str
        -__ingreso: datetime
        -__modalidad: Modalidad
        -__salida: datetime opcional
    }
    class Suscripcion {
        -__patente: str
        -__inicio: datetime
        -__termino: datetime
        +vigente_en(fecha) bool
        +se_superpone(otra) bool
    }
    class Pago {
        -__origen: Estadia o Suscripcion
        -__fecha: datetime
        -__monto: int
    }
    class Modalidad {
        <<enumeration>>
        MINUTO
        DIARIA
        MENSUAL
    }
    class ResultadoSalida {
        +duracion: timedelta
        +modalidad: Modalidad
        +monto: int
    }
    class ServicioEstacionamiento {
        -__repositorio: RepositorioEstacionamiento
        -__mensual: CobroMensual
        -__cobros: dict
        +registrar_vehiculo(patente, responsable, contacto) Vehiculo
        +consultar_vehiculo(patente) Vehiculo
        +actualizar_vehiculo(patente_original, patente, responsable, contacto) Vehiculo
        +eliminar_vehiculo(patente)
        +registrar_ingreso(patente, fecha_ingreso, modalidad) Estadia
        +registrar_salida(patente, fecha_salida) ResultadoSalida
        +contratar_suscripcion(patente, inicio, fecha_pago) Suscripcion
    }
    class RepositorioEstacionamiento {
        <<interface>>
        +guardar_vehiculo(vehiculo)
        +buscar_vehiculo(patente) Vehiculo
        +actualizar_vehiculo(patente_original, vehiculo)
        +eliminar_vehiculo(patente)
        +buscar_estadia_activa(patente) Estadia
        +listar_suscripciones(patente) list
        +abrir_estadia(estadia)
        +cerrar_estadia(estadia, pago)
        +guardar_contratacion(suscripcion, pago)
    }
    class RepositorioEnMemoria {
        +actualizar_vehiculo(patente_original, vehiculo)
        +eliminar_vehiculo(patente)
    }
    class RepositorioSQLite {
        -__motor: Engine
        -__fabrica_sesiones: sessionmaker
        +actualizar_vehiculo(patente_original, vehiculo)
        +eliminar_vehiculo(patente)
        +listar_vehiculos() list
        +listar_presentes() list
        +listar_estadias(patente, desde, hasta, modalidad) list
        +listar_estadias_cerradas() list
        +listar_estadias_con_monto() list
        +listar_pagos(patente, desde, hasta, modalidad) list
        +cerrar()
    }
    Vehiculo "1" -- "0..*" Estadia : por patente
    Vehiculo "1" -- "0..*" Suscripcion : por patente
    Pago --> "0..1" Estadia : origen alternativo
    Pago --> "0..1" Suscripcion : origen alternativo
    Estadia --> Modalidad
    ResultadoSalida --> Modalidad
    ServicioEstacionamiento --> ModalidadCobro : calcula cobro
    ServicioEstacionamiento --> RepositorioEstacionamiento
    ServicioEstacionamiento ..> ResultadoSalida
    RepositorioEstacionamiento <|.. RepositorioEnMemoria
    RepositorioEstacionamiento <|.. RepositorioSQLite
```

Cada pago tiene exactamente un origen. Las relaciones del vehículo se representan mediante la patente en las entidades del dominio. El servicio utiliza el protocolo `RepositorioEstacionamiento` y recibe el repositorio SQLite al ejecutar la aplicación. El repositorio en memoria se usa en las pruebas del servicio.

## Persistencia

```mermaid
classDiagram
    class Base {
        <<SQLAlchemy>>
    }
    class Vehiculo {
        +patente: str
        +responsable: str
        +contacto: str
    }
    class Estadia {
        +id: int
        +patente: str
        +ingreso: datetime
        +salida: datetime opcional
        +modalidad: str
    }
    class Suscripcion {
        +id: int
        +patente: str
        +inicio: datetime
        +termino: datetime
    }
    class Pago {
        +id: int
        +fecha: datetime
        +monto: int
        +estadia_id: int opcional
        +suscripcion_id: int opcional
    }
    Base <|-- Vehiculo
    Base <|-- Estadia
    Base <|-- Suscripcion
    Base <|-- Pago
    Vehiculo "1" -- "0..*" Estadia : registra
    Vehiculo "1" -- "0..*" Suscripcion : contrata
    Estadia "0..1" -- "0..1" Pago : origina
    Suscripcion "0..1" -- "0..1" Pago : origina
    RepositorioSQLite ..> Vehiculo
    RepositorioSQLite ..> Estadia
    RepositorioSQLite ..> Suscripcion
    RepositorioSQLite ..> Pago
```

En esta vista las clases `Vehiculo`, `Estadia`, `Suscripcion` y `Pago` son las de `persistencia/modelos.py`. El repositorio traduce sus registros a entidades de `dominio/`. Cada `Pago` referencia una estadía o una suscripción. Cada estadía y cada suscripción admite, como máximo, un pago asociado. El [modelo relacional](docs/PERSISTENCIA.md#5-modelo-relacional) detalla las claves y restricciones de SQLite.

## Interfaz e integración

```mermaid
classDiagram
    direction LR
    class Tk
    class AplicacionEstacionamiento {
        +servicio
        +refrescar_todo()
        -_vehiculo_seleccionado()
        -_accion_editar_vehiculo()
        -_accion_eliminar_vehiculo()
        -_accion_registrar_ingreso()
        -_accion_registrar_salida()
        -_refrescar_historiales()
        -_generar_reporte()
    }
    class AdaptadorServicioEstacionamiento {
        -_servicio: ServicioEstacionamiento
        -_repositorio: RepositorioSQLite
        +registrar_vehiculo(patente, nombre_responsable, telefono, correo) dict
        +actualizar_vehiculo(patente_original, patente, nombre_responsable, telefono, correo) dict
        +eliminar_vehiculo(patente)
        +consultar_vehiculos(filtro_patente, fecha_referencia) list
        +registrar_ingreso(patente, modalidad_solicitada, fecha_ingreso) dict
        +registrar_salida(patente, fecha_salida) dict
        +contratar_suscripcion(patente, fecha_inicio, fecha_pago) dict
        +obtener_vehiculos_presentes() list
        +obtener_historial_estadias() list
        +obtener_pagos() list
    }
    class ServicioEstacionamiento
    class RepositorioEstacionamiento {
        <<interface>>
    }
    class RepositorioSQLite {
        +listar_vehiculos() list
        +listar_presentes() list
        +listar_estadias_con_monto() list
        +listar_pagos(patente, desde, hasta, modalidad) list
    }
    Tk <|-- AplicacionEstacionamiento
    AplicacionEstacionamiento --> AdaptadorServicioEstacionamiento : usa
    AdaptadorServicioEstacionamiento --> ServicioEstacionamiento : envía operaciones
    AdaptadorServicioEstacionamiento --> RepositorioSQLite : consulta datos
    ServicioEstacionamiento --> RepositorioEstacionamiento : persiste cambios
    RepositorioEstacionamiento <|.. RepositorioSQLite
```

`main.py` conecta Tkinter con el adaptador, el servicio y el repositorio. Las operaciones de registro pasan al servicio. Para el historial, `listar_estadias_con_monto()` entrega pares de estadía y monto registrado. El adaptador transforma las entidades en datos para las tablas, y Tkinter aplica los filtros y las funciones de `reportes/procesador_reportes.py` para preparar el reporte de recaudación.

La ampliación del CRUD no modifica las relaciones del modelo relacional: la patente continúa siendo la clave primaria. Las operaciones de edición y eliminación respetan las referencias históricas.
