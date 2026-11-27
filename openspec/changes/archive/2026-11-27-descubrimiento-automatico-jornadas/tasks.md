# Tasks

Requisitos: `fecha-segun-convocatoria`, `hora-datos-e-inicio-prueba` y `aviso-copia-oculta` ya implementados.

## 1. Descubrimiento y decisiones

- [x] 1.1 Leer la sección «Result. en Directo» de la portada (id, URL, fecha con año deducido); verificar con tests sobre HTML sintético: jornadas válidas, otros enlaces, sección vacía, sección ausente y cambio de año.
- [x] 1.2 Funciones puras de seguimiento, horario programado y frecuencia, con el reloj inyectado; verificar con tests cada escenario de «Jornadas en seguimiento», «Horario de las pasadas programadas» y «Frecuencia de lectura», incluidos el cambio de hora de verano y las 22:59.
- [x] 1.3 Función pura del horizonte de publicación; verificar con tests los escenarios de «Sin retirar jornadas en seguimiento» y que dos pasadas seguidas sobre las mismas jornadas no retiran ni reponen ninguna.
- [x] 1.4 Función pura de lectura dudosa y contador de retenciones; verificar con tests los tres casos del diseño, los escenarios de «Fallos pasajeros» y la publicación a la tercera.

## 2. La pasada

- [x] 2.1 Separar en `fam/__main__.py` la extracción y escritura de una jornada de la publicación y los avisos, sin cambiar el modo con URL; verificar que los tests actuales pasan sin modificar sus expectativas.
- [x] 2.2 Añadir `--descubrir` y `--programado`: leer, decidir, escribir, publicar una vez y avisar; verificar con tests sobre un repo temporal: varias jornadas en un commit, pasada sin cambios, fallo de una jornada, push fallido sin avisos y simulación sin efectos.
- [x] 2.3 Estado en `.automatico/estado.json`, actualizado solo tras publicar bien, y `.automatico/` en `.gitignore`; verificar con tests de fichero ausente, corrupto y push fallido.
- [x] 2.4 Aviso técnico de fallos y `--informar-fallo`; verificar con tests cada causa, el envío único mientras persiste, el reenvío tras recuperarse, la falta de `soporte` y que no lleva datos de atletas ni valores de `correo.json`.

- [x] 2.5 Eventos con formato especial en la pasada: leer de la portada nombre, lugar y fecha de los enlaces a otra página de la carpeta del evento y guardarlos en el índice con `especial` y `fuente`, con el mismo seguimiento y horizonte; verificar con tests: se escriben sin descargarlos, pasada sin cambios sin commit, retención y aplazamiento.
- [x] 2.6 Web: el evento especial aparece en el selector y, al elegirlo, muestra el aviso y el enlace a la FAM en lugar del planning; verificar con `tests/web.test.js` y `tests/test_web.py`.
- [x] 2.7 Correo a todos los clubes suscritos (visibles y copia oculta), una vez por evento y club y solo tras publicar bien; verificar con tests: envío, sin reenvío, push fallido, simulación, `--sin-avisos` y que no lleva datos de atletas.

## 3. Portátil: script y workflow

- [x] 3.1 Crear `scripts/publicador.ps1` (mutex, actualización del clon, dependencias, ejecución, registro con 14 días); verificar en una copia temporal del repo con dos ejecuciones simultáneas (la programada se omite, la manual espera), un proceso matado a medias y un fallo de actualización.
- [x] 3.2 Hacer que `publicar.yml` use el script conservando las validaciones y las entradas por `env:`; verificar con `tests/test_workflows.py`, añadiendo la comprobación de que el job `publicar` llama al script.
- [x] 3.3 Documentar en `README.md` el modo automático, la tarea programada con comandos reproducibles, el registro, cómo pausarlo y sus límites (domingo tarde, lunes a miércoles, portátil apagado); verificar que cada comando se puede ejecutar tal cual.

## 4. Puesta en marcha

- [ ] 4.1 En el portátil, ejecutar `python -m fam --descubrir --simular-avisos` como `publicador` y lanzar una jornada desde el móvil; verificar que la lista coincide con la portada y que el lanzamiento termina bien con el script nuevo.
- [ ] 4.2 Crear la tarea programada y ejecutarla a mano en horario; verificar el registro, el commit si hay cambios y que `Get-ScheduledTaskInfo` muestra la próxima ejecución.
- [ ] 4.3 Revisar el registro de un fin de semana de jueves a domingo; verificar que hubo pasadas de 08:00 a 22:00, que ninguna coincidió con otra publicación y que no se reenviaron avisos sin cambios.

## Workflow follow-up

- Archivar el cambio cuando la tarea 4.3 esté verificada.
