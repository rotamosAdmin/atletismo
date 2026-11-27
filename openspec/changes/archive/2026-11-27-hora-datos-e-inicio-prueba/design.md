# Design

## Context

Ver `proposal.md` (Why) y las specs del cambio. Lo que condiciona el diseño:

- `jornada["extraido_en"]` es la hora de la extracción en UTC y se reescribe siempre, así que hoy relanzar
  una jornada nunca es «sin cambios».
- La web la muestra convertida a la zona del dispositivo (`web/app.js`). El correo y el PDF no la llevan.
- `contenido_aviso` es la única fuente del PDF, el correo y la huella que evita reenvíos (`resumen`), que
  hoy incluye todo el contenido.
- Comprobado el 27/11: en este Windows `zoneinfo.ZoneInfo("Europe/Madrid")` falla sin el paquete `tzdata`.
  En `es-ES`, el navegador abrevia septiembre como «sept».
- La web sirve `app.js` desde la caché del *service worker* (`web/sw.js`).

## Goals / Non-Goals

**Goals:**
- El mismo texto de hora en la web, el PDF y el correo, sin que provoque reenvíos.

**Non-Goals:**
- Repetir la hora en la cabecera o el pie de las demás páginas del PDF.
- Añadir «Inicio prueba» a la vista por atleta, que hoy no muestra esa nota.
- Cambiar la hora «Extraído en» del correo al servicio técnico.

## Decisions

### 1. Formato propio en Python, `Intl` en la web
Una función pura en Python convierte `extraido_en` a `Europe/Madrid` y compone «Datos del 26 nov, 16:45»
con una tabla de meses (`ene feb mar abr may jun jul ago sept oct nov dic`), sin depender de la
configuración regional del sistema. Se añade `tzdata` a `requirements.txt`. En la web, la misma salida con
`toLocaleString('es-ES', …, timeZone: 'Europe/Madrid')` en una función de la lógica pura, probada con Node.

### 2. La hora va en el contenido del aviso y se excluye de la huella
`contenido_aviso` añade la clave `datos`; `resumen` la quita antes de calcular. Las huellas ya registradas
siguen valiendo. Alternativa descartada: pasarla aparte a cada generador, que rompería la fuente única.

### 3. Conservar la hora comparando datos publicados
Al escribir la jornada, si los datos públicos nuevos, sin `extraido_en`, son iguales a los de
`web/jornadas/<id>.json`, se reutiliza la hora guardada. JSON, índice y fichero compartible salen idénticos
y `publicar` no encuentra cambios, sin lógica especial en la parte de git. La hora conservada se anota en la
jornada para los avisos; `contenido_aviso` la usa cuando los atletas de ese club están entre los publicados
y, si no (otro club con alcance «club»), usa la de la extracción.

*Alternativa descartada:* actualizar la hora en cada comprobación; el correo ya enviado dejaría de
coincidir con la web y cada ejecución generaría un despliegue.

### 4. «Inicio prueba» en un solo sitio por lenguaje
Cambia `nota_hora_prueba` (correo y PDF) y la vista por hora de `web/app.js`. La condición no cambia. El
«Inicio» de la tira de horarios sigue siendo el del grupo.

### 5. Caché de la web
Se sube la versión de `web/sw.js` para que los móviles reciban el `app.js` nuevo.

## Risks / Trade-offs

- **Una hora antigua puede parecer un dato sin revisar** → es la elegida: indica desde cuándo son así los
  datos y coincide con el último aviso enviado.
- **Un motivo de prueba omitida que varíe entre ejecuciones cuenta como cambio** → solo actualiza la hora;
  no reenvía avisos.
- **La hora del correo puede ser anterior a la de la web** si la web cambia en algo que el aviso no lleva
  (p. ej. resultados) → esperado.
