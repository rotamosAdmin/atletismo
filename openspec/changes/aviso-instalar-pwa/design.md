# Design

## Context

La web ya cumple los requisitos técnicos de PWA: `manifest.json` (con `display: standalone`) y `sw.js`
(registrado desde `web/app.js` solo fuera del fichero compartible, cuando `INCRUSTADA` es nulo).
`web/app.js` separa la lógica pura (exportada a los tests con Node, `tests/web.test.js`, lanzada
desde `pytest`) de la interfaz, que solo se ejecuta si hay `document`. Ya hay helpers
`guardar`/`recuperar` sobre `localStorage` que no fallan si el almacenamiento no está disponible.
Motivación y comportamiento exigido: ver `proposal.md` y `specs/consulta-jornada/spec.md`.

Restricciones de los navegadores:
- Chrome, Edge y derivados lanzan `beforeinstallprompt` cuando la web es instalable y aún no está
  instalada; guardando el evento se puede abrir el diálogo nativo con `prompt()`, y `userChoice` dice
  si se aceptó. Tras instalar lanzan `appinstalled`.
- Safari de iPhone/iPad no tiene ese evento ni API para instalar: solo *Compartir → Añadir a pantalla
  de inicio*. Se reconoce porque el agente es iOS/iPadOS y no hay `beforeinstallprompt`.
- Firefox de escritorio no instala PWA: no hay evento, así que no hay aviso.
- La web instalada se abre con `display-mode: standalone` (o `navigator.standalone` en iOS).

## Goals / Non-Goals

**Goals:**
- Aviso discreto, sin ventanas modales, que no tape la consulta de la jornada.
- Decidir «¿toca preguntar?» con una función pura y probada con Node, sin depender del navegador.
- Sin dependencias nuevas, sin cambios en `sw.js`, `manifest.json` ni en el servidor.

**Non-Goals:**
- Cambiar el icono, el nombre o el manifiesto de la app.
- Notificaciones push, sincronización en segundo plano o cualquier otra capacidad de PWA.
- Detectar instalaciones previas hechas en otro navegador del mismo dispositivo.
- Medir cuánta gente instala (no se envía nada a ningún sitio).

## Decisions

**1. Aviso propio dentro de la página, no el mini-aviso del navegador.**
Se llama a `preventDefault()` en `beforeinstallprompt`, se guarda el evento y se enseña una franja en
la página con «Instalar» y «Ahora no». Así se controla cuándo y con qué frecuencia aparece (10 días),
cosa que el aviso por defecto de Chrome no permite. Alternativa descartada: dejar el aviso nativo,
que no admite el plazo de 10 días ni dice nada en iOS.

**2. Estado en `localStorage`, con una sola clave.**
Clave `instalar` con la fecha (milisegundos) del último aplazamiento, o el valor `instalada`. Se reutiliza
`guardar`/`recuperar` (ya tolerantes a fallos). Sin cookies ni red, cumpliendo «La decisión se guarda
solo en el dispositivo». Alternativa descartada: guardar contador de rechazos o varias claves; la
especificación solo pide recordar un rechazo y su fecha.

**3. Función pura `tocaPreguntar(guardado, ahora)`.**
Devuelve `false` si el valor es `instalada` o si la fecha guardada es menor de 10 días (`10 * 24 h` en
ms) respecto a `ahora`; `true` si no hay valor, no es interpretable o ya pasó el plazo (un valor
corrupto no debe bloquear el aviso para siempre; una fecha futura —reloj cambiado— se trata como
corrupta). Se exporta en `logica` y se prueba en `tests/web.test.js` con casos de 0, 3, 9, 10 y 11
días, `instalada`, vacío y basura. Alternativa descartada: calcular el plazo dentro del manejador del
evento, no testeable sin navegador.

**4. Cuándo se muestra.**
Todas estas condiciones a la vez: no es `INCRUSTADA`; no está ya en modo app (`matchMedia
('(display-mode: standalone)')` o `navigator.standalone`); el almacenamiento funciona (se comprueba
escribiendo y leyendo una clave, porque `recuperar` devuelve `null` también cuando falla, y entonces
se preguntaría en cada visita); `tocaPreguntar` es verdadero; y hay forma de instalar:
`beforeinstallprompt` recibido, o iOS/iPadOS en Safari. En iOS el aviso es solo informativo
(«Compartir → Añadir a pantalla de inicio») y su botón es «Entendido», que cuenta como aplazamiento
(10 días); iOS no avisa cuando se instala, así que si se instala la web abierta como app ya no se
muestra por el modo standalone.

**5. Qué cuenta como rechazo y como instalación.**
«Ahora no», «Entendido» (iOS) y `userChoice.outcome === 'dismissed'` guardan la fecha actual. `appinstalled`
o `userChoice.outcome === 'accepted'` guardan `instalada`. El aviso se oculta al pulsar cualquiera de
los botones.

**6. Aviso accesible y discreto.**
Una franja con `role="region"` y `aria-label` al final de la cabecera/contenido, no fija sobre el
contenido, con los colores y el modo oscuro ya definidos en `style.css`, sin animaciones. Se mantiene
legible a 360 px, sin desplazamiento horizontal (requisito «Uso desde el móvil»). El texto menciona
que es una web no oficial del club solo si hace falta; no se añaden logotipos.

## Risks / Trade-offs

- [Un navegador no lanza `beforeinstallprompt` aunque se pudiera instalar (criterios de Chrome, p. ej.
  usuario con poca interacción)] → el aviso no sale; es seguro porque el comportamiento por defecto es
  no molestar. Se verifica a mano en Chrome de escritorio y Android.
- [La detección de iOS por agente de usuario es frágil (iPadOS se identifica como Mac)] → comprobar
  `navigator.platform`/`maxTouchPoints` además del agente; si falla, el efecto es no mostrar el aviso
  en iOS, no romper nada.
- [`localStorage` borrado por el usuario o el navegador] → se vuelve a preguntar una vez; aceptable.
- [Quien instala la app desde el menú del navegador sin usar el aviso, en Chrome] → se recibe
  `appinstalled` y se guarda `instalada`; si ocurriera en otra pestaña, el aviso de esa pestaña quedará
  visible hasta cerrarlo, y la web instalada no lo mostrará.
- [El aviso molesta a quien consulta la jornada con prisa el día de la competición] → es una franja
  discreta, cerrable con un toque, y el plazo de 10 días evita repeticiones.

## Migration Plan

Solo cambian ficheros estáticos de `web/`: al publicarlos, Vercel despliega (el commit toca `web/`).
`sw.js` sirve `app.js` con caché primero y actualización en segundo plano, así que quien ya tenía la
web abierta recibe la versión nueva en la visita siguiente (sin necesidad de subir `VERSION` en `sw.js`).
Reversión: revertir el commit; no hay datos que migrar (la clave `instalar` en `localStorage` queda
inofensiva).
