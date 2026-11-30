# Borrador UML de dominio y servicios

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
        +registrar_vehiculo(patente, responsable, contacto) Vehiculo
        +consultar_vehiculo(patente) Vehiculo
        +registrar_ingreso(patente, fecha_ingreso, modalidad) Estadia
        +registrar_salida(patente, fecha_salida) ResultadoSalida
        +contratar_suscripcion(patente, inicio, fecha_pago) Suscripcion
    }
    class RepositorioEstacionamiento {
        <<interface>>
        +abrir_estadia(estadia)
        +cerrar_estadia(estadia, pago)
        +guardar_contratacion(suscripcion, pago)
    }
    class RepositorioEnMemoria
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
```

Cada pago tiene exactamente un origen. Las relaciones del vehículo se representan mediante la patente en las entidades del dominio.
