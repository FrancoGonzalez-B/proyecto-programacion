# Contrato entre módulos

`main.py` configura las tarifas y enlaza Tkinter, `AdaptadorServicioEstacionamiento`, `ServicioEstacionamiento` y `RepositorioSQLite`. El servicio aplica las reglas de negocio. El repositorio guarda entidades y ofrece consultas. El adaptador transforma los resultados para las tablas de la aplicación. [Instalación y tarifas](README.md) · [Diagrama de clases](UML.md)

## Operaciones de negocio

| Operación en `ServicioEstacionamiento` | Resultado |
| --- | --- |
| `registrar_vehiculo(patente, responsable, contacto)` | `Vehiculo` con la patente normalizada y los datos del responsable |
| `consultar_vehiculo(patente)` | `Vehiculo` de la patente indicada |
| `registrar_ingreso(patente, fecha_ingreso, modalidad=None)` | `Estadia` con la modalidad asignada al ingresar |
| `registrar_salida(patente, fecha_salida)` | `ResultadoSalida` con duración (`timedelta`), modalidad y monto en pesos enteros |
| `contratar_suscripcion(patente, inicio, fecha_pago)` | `Suscripcion` con el inicio y el término de su vigencia |

Las fechas de negocio son `datetime` locales sin zona horaria. La patente se recorta y se convierte a mayúsculas. Las modalidades son `minuto`, `diaria` y `mensual`. Para ingresar sin una suscripción vigente se debe elegir `minuto` o `diaria`. Si hay una suscripción vigente, la estadía queda en modalidad mensual aunque el plan venza antes de la salida. El plan cubre desde el inicio inclusive hasta el término exclusivo. Tkinter provee la fecha de inicio y el adaptador registra la hora efectiva del pago al contratar.

El adaptador recibe el teléfono y el correo en campos separados y los presenta en las columnas que corresponden. Las operaciones de negocio usan un solo campo de contacto. Los errores de negocio se comunican mediante `ValueError`. Tkinter captura estos errores para mostrarlos en la ventana.

## Operaciones y consultas del repositorio

`RepositorioEstacionamiento` declara las escrituras y búsquedas que necesita el servicio. Las búsquedas individuales del repositorio devuelven `None` cuando no encuentran coincidencias. Las entidades devueltas se pueden consultar fuera de la sesión de SQLAlchemy.

- `guardar_vehiculo` y `abrir_estadia` rechazan, respectivamente, una patente duplicada y una segunda estadía activa.
- `cerrar_estadia(estadia, pago)` persiste la salida y su pago en la misma transacción. `pago` es `None` si la estadía está cubierta por una suscripción.
- `guardar_contratacion(suscripcion, pago)` guarda ambos registros en una transacción y rechaza vigencias superpuestas para una misma patente. Los períodos contiguos son válidos.

| Consulta de `RepositorioSQLite` | Resultado |
| --- | --- |
| `listar_vehiculos()` | Vehículos ordenados por patente |
| `listar_presentes()` | Estadías activas |
| `listar_estadias(patente=None, desde=None, hasta=None, modalidad=None)` | Estadías con filtros opcionales por patente exacta, fecha de ingreso y modalidad |
| `listar_estadias_con_monto()` | Pares de estadía y su monto registrado, con cero cuando no hay pago asociado |
| `listar_estadias_cerradas()` | Estadías finalizadas |
| `listar_suscripciones(patente)` | Suscripciones de la patente indicada |
| `listar_pagos(patente=None, desde=None, hasta=None, modalidad=None)` | Pagos con filtros opcionales por patente exacta, fecha de pago y modalidad |

El inicio de un filtro se incluye y su término se excluye. En Tkinter, el campo de patente permite una coincidencia parcial. La interfaz usa la fecha de ingreso para filtrar estadías y la fecha del pago para filtrar pagos. El reporte de recaudación se calcula a partir de los pagos registrados.
