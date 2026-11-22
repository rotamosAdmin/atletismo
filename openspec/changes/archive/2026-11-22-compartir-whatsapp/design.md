# Design

## Context

El bloque del botón está en `web/index.html` (`<a class="btn" id="dl" download>Descargar para
WhatsApp</a>` con un párrafo de apoyo) y `web/app.js` solo le asigna `href = descargas/<id>.html` o
lo oculta cuando `INCRUSTADA` (fichero recibido). El botón usa `var(--accent)` con texto blanco
(`.share .btn` en `style.css`); los colores están definidos como variables en `:root`, con
versiones para modo oscuro. `web/descargas/<id>.html` lo genera `fam/descarga.py` incrustando
`style.css` y `app.js`, así que cualquier cambio de la web llega al fichero compartido al volver a
extraer la jornada. `sw.js` sirve `descargas/` con red primero y caché de reserva.
Motivación y requisitos: `proposal.md` y `specs/`.

Restricciones del navegador: la API Web Share con ficheros (`navigator.share({ files })`,
comprobada con `navigator.canShare({ files })`) abre la hoja de compartir del sistema con el fichero
adjunto; funciona en Chrome de Android y en Safari de iPhone/iPad, requiere HTTPS y un gesto de la
persona, y no permite elegir WhatsApp como destino por código. En Safari el gesto se pierde si entre el
toque y la llamada a `share` hay una espera (por ejemplo, descargar el fichero en ese momento).

## Goals / Non-Goals

**Goals:**
- Un toque para enviar el fichero por WhatsApp desde el móvil, y una descarga clara en ordenador.
- Que el botón de compartir se reconozca por su color y su icono.
- Lógica de «qué modo toca» pura y probada con Node, sin depender del navegador.

**Non-Goals:**
- Abrir WhatsApp directamente o elegir el chat (no es posible desde una web) ni abrir WhatsApp Web
  en ordenador.
- Compartir un enlace en vez del fichero, o compartir por otras vías específicas (correo, Telegram):
  la hoja del sistema ya las ofrece.
- Cambiar el contenido del fichero de la jornada.

## Decisions

**1. El modo se decide por capacidad y por puntero táctil, no por el agente de usuario.**
Se usa el modo «compartir» solo si `navigator.canShare({ files: [fichero] })` es verdadero **y** el
dispositivo es táctil (`matchMedia('(pointer: coarse)')`). Así un ordenador cuyo navegador también
permite compartir ficheros (por ejemplo Chrome o Safari de escritorio) sigue mostrando «Descargar», como
se ha pedido, y un móvil sin la API también. La decisión vive en una función pura
`modoBoton(puedeCompartir, tactil)` exportada en `logica` y probada en `tests/web.test.js`.
Alternativa descartada: detectar «móvil» por el agente de usuario, que es frágil (iPadOS se identifica
como Mac) y no garantiza que se pueda compartir.

**2. El fichero se precarga al abrir la jornada.**
`canShare` necesita un objeto `File`, y en Safari `share` debe llamarse sin esperas desde el toque. Al
abrir una jornada se hace `fetch('descargas/<id>.html')`, se crea
`new File([blob], 'jornada-<id>.html', { type: 'text/html' })` y se guarda en memoria. Hasta que está
listo, y si la precarga falla (sin conexión y sin caché), el botón es «Descargar» y funciona como
enlace normal. El `sw.js` ya sirve `descargas/` con caché de reserva, por lo que la precarga también
sirve la copia guardada. Se descarta precargar en segundo plano de todas las jornadas.

**3. Un único botón con dos aspectos.**
Se mantiene el elemento `<a class="btn" id="dl" download>` con `href` a la descarga, y en modo
compartir su manejador hace `preventDefault()` y llama a `navigator.share({ files: [fichero], title })`.
Contiene los dos iconos SVG en línea, de los que se muestra uno según el modo, más el texto. El
nombre de descarga (`download="jornada-<id>.html"`) y el del `File` coinciden. Si `share` falla con un
error distinto de `AbortError` (cancelar la hoja), se hace la descarga con el propio enlace y se muestra
en el párrafo de apoyo que se ha descargado para enviarlo a mano. Con `AbortError` no se hace nada.
Alternativa descartada: dos botones distintos; confunde y ocupa más.

**4. Iconos en línea, sin recursos externos.**
El icono de descarga se dibuja como un SVG sencillo propio (flecha hacia una bandeja). El logotipo de
WhatsApp se incrusta como SVG en línea tomado de Simple Icons (CC0), sin cargarlo de ninguna URL, para
que siga funcionando sin conexión y dentro del fichero compartido, que ya incrusta todo. Los SVG llevan
`aria-hidden="true"`; el texto del botón es el nombre accesible.

**5. Colores.**
Descargar mantiene el rojo actual (`var(--accent)`, texto blanco). Compartir usa el verde de marca de
WhatsApp (`#25D366`) con texto oscuro (`#0B2E13`) en vez de blanco, porque el blanco sobre ese verde
no alcanza el contraste mínimo de legibilidad (en torno a 2:1), mientras que el texto oscuro sí.
Se definen como variables nuevas (`--wa`, `--on-wa`) junto a las demás, con el mismo valor en modo
claro y oscuro: el verde de marca es reconocible en ambos y tiene contraste suficiente sobre el fondo.

**6. Un único texto de apoyo, centrado.**
Debajo del botón, en los dos modos, se ve el mismo texto: «Un único fichero con toda la jornada que
funciona sin conexión.», centrado. No hay una explicación distinta para compartir. Solo si compartir
falla lo sustituye el aviso de que se ha descargado el fichero. En el fichero recibido el bloque entero
sigue oculto (`INCRUSTADA`).

## Risks / Trade-offs

- [El navegador acepta `canShare` pero WhatsApp no admite un `.html` adjunto, o Chrome de Android
  rechaza el tipo `text/html`] → es lo primero que se comprueba, en un Android y un iPhone reales,
  antes de maquetar; si `canShare` da falso, el botón queda en «Descargar» sin romper nada. Si WhatsApp
  rechazara el `.html`, se vuelve a plantear el cambio (por ejemplo, compartir un enlace) antes de
  seguir.
- [Safari pierde el gesto si el fichero no está precargado] → se precarga al abrir la jornada; sin
  fichero listo, se descarga.
- [El verde y el logotipo de WhatsApp son marca de un tercero] → se usan solo para indicar que el
  destino es WhatsApp, sin presentarse como una aplicación suya; se mantiene el aviso de «web no
  oficial».
- [Los ficheros ya generados en `web/descargas/` llevan el `app.js` antiguo] → se regeneran al
  extraer cada jornada de nuevo (cada `--publicar`).
- [La hoja de compartir lista más aplicaciones que WhatsApp] → es lo esperado: el botón promete WhatsApp
  por intención, y la hoja del sistema lo ofrece entre los destinos.

## Migration Plan

Solo cambian ficheros estáticos de `web/`; el commit toca `web/` y Vercel despliega. `sw.js` sirve
`app.js` con caché primero y actualización en segundo plano, así que quien ya tenía la web recibe el
cambio en la siguiente visita. Reversión: revertir el commit; no hay datos que migrar.

## Resultado de la comprobación en dispositivos reales

22-nov-2026: la persona responsable del proyecto probó el botón en móviles reales sobre `https://atletismofam.vercel.app` y confirmó que funciona (hoja de compartir con el fichero adjunto, envío por WhatsApp y apertura por quien lo recibe). Se anota solo esa confirmación; no se registraron modelos ni versiones de los dispositivos.
