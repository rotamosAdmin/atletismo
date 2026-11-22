# Proposal

## Why

La web ya es instalable como aplicación (PWA: `manifest.json` y `sw.js`), pero nada se lo dice a quien
entra: hay que saber que el navegador ofrece «Instalar» o «Añadir a pantalla de inicio». Instalada,
la web se abre desde el icono como una app, en su propia ventana y con el mismo funcionamiento sin
conexión, que es justo lo que se necesita el día de la competición. Hay que invitar a instalarla sin
que sea una molestia.

## What Changes

- La primera vez que alguien abre la web (en un navegador, no instalada) se le ofrece instalarla como
  aplicación, con un aviso discreto dentro de la página (no una ventana que bloquee) y dos opciones:
  *Instalar* y *Ahora no*.
- Si elige *Ahora no*, o cierra el diálogo de instalación del navegador, no se vuelve a preguntar hasta
  que pasen **10 días**; entonces se le ofrece de nuevo.
- Si instala la app, no se le vuelve a preguntar nunca.
- En navegadores que permiten instalar desde la web (Chrome, Edge y similares en Android y escritorio)
  *Instalar* abre el diálogo de instalación del navegador. En Safari de iPhone/iPad, que no lo permite,
  el aviso explica los pasos: *Compartir → Añadir a pantalla de inicio*.
- No se ofrece en la web ya instalada, ni en el fichero único compartible por WhatsApp, ni cuando el
  navegador no permite instalar.
- La decisión y la fecha se guardan solo en el navegador de cada persona (`localStorage`); no se
  recogen datos ni cambia nada en el servidor.

## Capabilities

### New Capabilities
<!-- Ninguna -->

### Modified Capabilities
- `consulta-jornada`: nuevo requisito «Invitación a instalar la web como aplicación». Los requisitos
  existentes (sin conexión, móvil, fichero compartible, datos publicados) no cambian.

## Impact

- **Código**: `web/app.js` (lógica del aviso y del aplazamiento), `web/index.html` y `web/style.css`
  (aviso), tests en `tests/web.test.js` para la lógica pura de «¿toca preguntar?».
- **Sin impacto**: `sw.js`, `manifest.json`, extracción FAM, historial, avisos por correo, hosting
  (Vercel) y `vercel.json`. `web/app.js` cambia, así que el cambio se despliega en producción al
  publicarlo; los usuarios con la web abierta reciben la versión nueva porque `sw.js` sirve `app.js`
  con actualización en segundo plano (la siguiente visita).
- **Límites del navegador**: Safari en iPhone no permite abrir el diálogo de instalación desde la web,
  solo se pueden dar instrucciones; Firefox de escritorio no instala PWA, así que allí no se ofrece.
