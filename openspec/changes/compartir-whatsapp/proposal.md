# Proposal

## Why

El botón «Descargar para WhatsApp» solo baja el fichero de la jornada: quien lo usa tiene que abrir
después WhatsApp, buscar el chat y adjuntar el fichero a mano. En el móvil, que es donde se comparte
de verdad, el navegador puede abrir directamente la hoja de compartir del sistema con el fichero ya
adjunto, desde la que se elige WhatsApp. En ordenador no se puede adjuntar nada a WhatsApp desde una
web, así que ahí el botón debe limitarse a descargar y decirlo con claridad.

## What Changes

- En un dispositivo móvil que permite compartir ficheros desde el navegador, el botón pasa a decir
  **«Compartir por WhatsApp»**, con el icono de WhatsApp y en **verde WhatsApp** para que se
  identifique a primera vista, y al pulsarlo abre la hoja de compartir del
  dispositivo con el fichero de la jornada adjunto, para elegir WhatsApp (u otra aplicación).
- En ordenador, y en cualquier dispositivo que no permita compartir ficheros, el botón dice
  **«Descargar»**, con un icono de descarga y en el rojo actual de la web, y baja el fichero como
  hasta ahora.
- Si compartir falla, la web descarga el fichero y lo indica; si la persona cancela la hoja de
  compartir, no pasa nada.
- Debajo del botón, en ambos casos, el mismo texto centrado «Un único fichero con toda la jornada que
  funciona sin conexión.» (sustituido por un aviso si compartir falla), y el fichero tiene un
  nombre claro (`jornada-<id>.html`) al compartirse o descargarse.
- El fichero compartido no cambia de contenido; en él (el recibido por WhatsApp) el botón sigue
  oculto, como ahora.

## Capabilities

### New Capabilities
<!-- Ninguna -->

### Modified Capabilities
- `consulta-jornada`: nuevos requisitos sobre cómo se ofrece el fichero de la jornada («Botón de
  compartir o descargar según el dispositivo» y «Compartir el fichero desde el móvil»). El requisito
  «Fichero único compartible por jornada» no cambia.

## Impact

- **Código**: `web/index.html` (botón con sus dos iconos en línea), `web/style.css` (icono y estados) y
  `web/app.js` (detección de compartir ficheros, precarga del fichero, compartir y alternativa de
  descarga); tests de la lógica pura en `tests/web.test.js`.
- **Los ficheros ya generados** en `web/descargas/` incluyen el `app.js` antiguo; se regeneran al
  volver a extraer cada jornada (ocurre en cada `--publicar`).
- **Sin impacto**: extracción, retención de datos, alcance por club, `sw.js`, `manifest.json`, hosting
  y avisos por correo. El contenido del fichero compartido depende de los cambios
  `alcance-club-configurable` y `retencion-datos-semanales`, no de este.
- **Límites del navegador**: la web no puede abrir WhatsApp directamente con un adjunto; abre la hoja
  de compartir del sistema, donde WhatsApp aparece como destino. Que WhatsApp acepte un fichero `.html`
  adjunto hay que comprobarlo en un Android y un iPhone reales.
