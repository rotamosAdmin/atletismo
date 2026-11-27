# Tasks

## 1. Fecha de la convocatoria

- [x] 1.1 Añadir `leer_fecha` en `fam/horarios.py` (línea `DÍA:`/`DIA:` de la primera página, una sola fecha válida); verificar con tests: los PDF de ejemplo 14038 (29/11/2026) y 14042 (28/11/2026), y PDF sintéticos con tilde, sin línea, con dos fechas y con un fichero que no es un PDF.
- [x] 1.2 En `extraer_jornada`, aplicar esa fecha a la jornada, sus pruebas y grupos, aceptar `fecha_conocida` como respaldo, marcar `fecha_convocatoria` y avisar de la discrepancia o del uso de la fecha anterior; verificar con tests de `lector` para: discrepancia, coincidencia, tabla desconocida con día legible, descarga fallida con y sin fecha anterior, y cambio de fecha en una versión nueva.
- [x] 1.3 Publicar la marca en `datos_publicos` y que `fam/__main__.py` lea la fecha anterior de `web/jornadas/<id>.json`; verificar con un test de línea de órdenes que dos extracciones seguidas, la segunda con el PDF dando 404, conservan la fecha, y con un test de publicación que la retención usa la fecha de la convocatoria.

## 2. Tablas de «Acceso» e «Inicio»

- [x] 2.1 Hacer que `leer_pdf` reconozca la tabla de dos horas; verificar con PDF sintéticos que se leen sus filas, que la de cuatro horas no cambia y que una con solo «Inicio», o de cuatro a la que le falta una columna, sigue siendo plantilla desconocida (actualizar el test actual de dos columnas).
- [x] 2.2 En `asignar`, aceptar las filas de dos horas, sustituir la hora del grupo y ajustar la de la prueba, e incluir los cambios en el informe; verificar con tests cada escenario de «Horarios de convocatorias con acceso e inicio», incluidas las filas dudosas.
- [x] 2.3 Mostrar en la ejecución las horas sustituidas, destacando las del club propio; verificar con un test de salida de la línea de órdenes.

## 3. Presentación

- [x] 3.1 Admitir el horario `{acceso}` en `horario_publico`, `contenido_aviso` y `horas_horario`; verificar con tests que el texto, el HTML y el PDF muestran «Acceso» e «Inicio» con la hora corregida, que un cambio de fecha o de acceso cambia la huella y que la huella de una jornada de cuatro horas no cambia.
- [x] 3.2 Admitirlo en `horasDe` de `web/app.js` y ajustar el estilo si dos columnas lo piden; verificar con `tests/web.test.js` y abriendo en local, a 360 px de ancho, la web y el fichero compartible de una jornada con acceso e inicio.
- [x] 3.3 Actualizar el `README.md` (origen de la fecha, las dos tablas de horarios y la línea de la tabla que da por ilegible la de organizadores externos); verificar que no quedan afirmaciones contradictorias buscando «inicio» y «plantilla».

## 4. Comprobación de conjunto

- [x] 4.1 Ejecutar `python -m pytest` y una extracción local de la 14268 con `--simular-avisos`, sin publicar; verificar fecha 28/11/2026, «Jabalina (600g) Sub 16 Masculino» con acceso 09:30 e inicio 10:00, y descartar después los cambios en `web/`.

## Workflow follow-up

- Subir a `main`, lanzar la 14268 con «Simular avisos», revisar la salida y volver a lanzarla sin casillas para enviar el aviso corregido.
- Archivar el cambio cuando la web y el correo muestren los datos corregidos.
