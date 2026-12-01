# Informe técnico del estacionamiento

La aplicación registra vehículos, entradas, salidas y suscripciones. También permite consultar los vehículos presentes, revisar el historial y ver la recaudación. `main.py` inicia las pantallas de Tkinter con un repositorio SQLite. El [UML](../UML.md) muestra las clases y sus relaciones.

## Programación orientada a objetos y reglas de cobro

En `dominio/cobros.py`, `ModalidadCobro` define el método abstracto `calcular_importe`. Las subclases `CobroPorMinuto`, `CobroDiario` y `CobroMensual` implementan la misma operación. `ServicioEstacionamiento` selecciona la estrategia según la modalidad de la estadía y la invoca de forma polimórfica. El setter de `tarifa` valida el valor del atributo privado. Las entidades de `dominio/entidades.py` encapsulan sus datos con atributos privados y propiedades. Por ejemplo, `Estadia.salida` valida que el vehículo no salga antes del ingreso.

El servicio asigna la modalidad mensual si la suscripción está vigente al ingresar. La cobertura se conserva aunque el plan venza antes de la salida. El pago mensual se registra al contratar y una estadía cubierta termina con cobro de $0. Para las otras estadías se cobran los minutos o bloques de 24 horas iniciados a las [tarifas del proyecto](../README.md#tarifas-acordadas).

## Procesamiento funcional e interfaz

En `reportes/procesador_reportes.py`, `filter` y expresiones `lambda` seleccionan registros, `map` prepara las filas y `reduce` suma los importes. `filtrar_pagos` y `resumir_recaudacion` operan sobre los argumentos que reciben sin modificar los registros de entrada. Los reportes agrupan pagos por modalidad y usan la fecha en que se registró el pago.

`interfaz/app_tkinter.py` reúne los formularios de operación, la consulta de vehículos, las suscripciones, el historial y el reporte. `AdaptadorServicioEstacionamiento` traduce las entidades a filas para Tkinter. Las pantallas delegan las reglas de cobro al servicio y muestran mensajes cuando los datos son inválidos. Los filtros de fecha incluyen el inicio y excluyen el término.

## Persistencia y transacciones

`persistencia/modelos.py` define los modelos de vehículos, estadías, suscripciones y pagos de SQLAlchemy. SQLite conserva los registros entre ejecuciones y las claves foráneas vinculan el pago con un solo origen. El repositorio devuelve el importe del pago asociado a cada estadía para consultar el historial. Su contexto de transacción confirma una salida o contratación junto con su pago, y revierte el conjunto si falla una escritura. Las pruebas de persistencia provocan fallos reales de inserción para comprobar esa reversión. [Detalle del repositorio](PERSISTENCIA.md)

## Verificación y alcance

La [matriz de verificación](PRUEBAS.md) registra el resultado de cada caso del enunciado. La [evidencia de ejecución](EVIDENCIA.md) recoge la suite automatizada, los resultados de los formularios con una base SQLite temporal y la apertura de la base de demostración. El script de Tkinter intercepta los cuadros de diálogo para comprobar sus mensajes en una sesión gráfica. La documentación de persistencia conserva por separado las pruebas de su etapa de integración.

## Ampliación posterior: validación y CRUD de vehículos

Se incorporó validación estructural de patentes en el dominio y una restricción CHECK en las tablas nuevas de SQLite. La interfaz permite seleccionar, editar y eliminar vehículos con confirmación de eliminación. El servicio construye una entidad validada y delega la escritura al repositorio. La comprobación de historial y la escritura se realizan en la misma transacción; el repositorio en memoria mantiene el mismo comportamiento bajo su bloqueo. No se permite cambiar la patente ni eliminar vehículos con estadías o suscripciones, pero sí actualizar responsable y contacto. Así se conservan los pagos y sus referencias.

La ampliación añade 19 pruebas de patentes y 29 de CRUD a las 62 originales. En macOS se aprobaron las 110 pruebas y se repitieron los nueve casos gráficos originales. La validación no consulta registros oficiales y no se implementó una migración automática de bases existentes.
