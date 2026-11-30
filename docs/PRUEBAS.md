# Casos de verificación

Para la prueba final, usar una base de demostración y anotar el resultado observado y la evidencia, por ejemplo una captura o la salida de un comando. La evidencia parcial proviene de pruebas de servicio o reportes. La última columna queda para la aplicación integrada.

| Nº | Prueba | Resultado esperado | Evidencia disponible | Resultado final y evidencia |
| --- | --- | --- | --- | --- |
| 1 | Registrar un vehículo, ingresarlo y registrar su salida | Aparece en presentes al ingresar y sale de la lista al cerrar la estadía. Quedan la estadía y el pago si corresponde. | El servicio abrió y cerró una estadía y se comprobó el pago. | Pendiente |
| 2 | Dejar un vehículo 1 minuto y 10 segundos en modalidad por minuto | Cobra dos minutos, $100. | Prueba de servicio aprobada. | Pendiente |
| 3 | Probar estadías diarias de 24 horas y de 24 horas y 1 minuto | Cobra $4.000 y $8.000 respectivamente. | Dos pruebas de servicio aprobadas. | Pendiente |
| 4 | Ingresar con suscripción vigente y salir después de su vencimiento | El cobro de la estadía es $0 y se conserva solo el pago de contratación. | Prueba de servicio aprobada. | Pendiente |
| 5 | Intentar iniciar una estadía mensual justo cuando vence la suscripción | Se debe elegir modalidad por minuto o diaria. | Prueba de servicio aprobada. | Pendiente |
| 6 | Registrar dos ingresos para la misma patente sin registrar salida | Se rechaza el segundo ingreso y queda una estadía activa. | Prueba de servicio aprobada. | Pendiente |
| 7 | Cerrar y volver a abrir la aplicación con la misma base | Se conservan vehículos, estadías, suscripciones y pagos. | El PR de persistencia reporta una prueba de reapertura de SQLite. | Pendiente |
| 8 | Contratar un plan y completar dos estadías cubiertas dentro del período consultado | El reporte cuenta un pago mensual de $35.000 con las tarifas acordadas. | Escenario simulado aprobado con la tarifa de su fixture. | Pendiente |
| 9 | Enviar una patente vacía o una fecha de salida anterior al ingreso | Aparece un mensaje comprensible y la ventana permite corregir el dato y seguir. | Validaciones aprobadas en las pruebas de servicio. Falta observar la ventana. | Pendiente |
