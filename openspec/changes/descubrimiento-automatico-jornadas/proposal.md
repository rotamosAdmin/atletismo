# Proposal

## Why

Hoy cada jornada se lanza a mano, indicando su id, y hay que estar pendiente de cuándo la publica la FAM y de
cuándo la cambia. La portada de la FAM lista las jornadas en «Result. en Directo», así que la aplicación
puede encontrarlas y actualizarlas sola.

## What Changes

- Modo automático que lee la lista de la portada y publica las jornadas desde la de ayer en adelante.
- Lo ejecuta el Programador de tareas de Windows en el portátil, de jueves a domingo, cada hora de 08:00 a
  22:00. Las jornadas posteriores a mañana, y las finalizadas, se leen unas 3 veces al día.
- Una sola publicación por pasada, solo si algo ha cambiado, y un aviso por cada cambio.
- No publica todavía una jornada cuya publicación retiraría otra en seguimiento. La regla de retención no
  cambia.
- Ante un fallo pasajero de la FAM no publica ni avisa de esa jornada hasta que se repite 3 pasadas.
- Correo al servicio técnico si el automático falla.
- Los eventos de la lista con un formato especial (no un `index.html` de resultados en directo) no se leen:
  la web los muestra con un aviso y el enlace a la FAM, y los clubes suscritos reciben un correo con ese aviso.
- El lanzamiento manual (móvil u ordenador) sigue disponible y no puede coincidir con una pasada.

## Capabilities

### New Capabilities

- `publicacion-automatica`: descubrimiento, programación y publicación desatendida de las jornadas.

### Modified Capabilities

- `extraccion-jornada-fam`: la URL deja de ser la única forma de lanzar una extracción.

## Impact

- Código: módulo nuevo de descubrimiento y pasada en `fam/`, `fam/__main__.py`, `fam/avisos.py` (aviso
  técnico y de eventos especiales), `fam/salida.py` y `web/app.js` (eventos especiales), un script de PowerShell compartido con `.github/workflows/publicar.yml`, `.gitignore`, tests y
  `README.md`.
- Portátil: tarea programada nueva para el usuario del publicador. Debe estar encendido (tarea 1.6 de
  `publicar-desde-movil`, pendiente).
- FAM: unas 18 peticiones por jornada y lectura, espaciadas 1 s.
- Orden de aplicación: cuarto y último. Requiere `fecha-segun-convocatoria` (fecha fiable para el
  seguimiento y la retención) y `hora-datos-e-inicio-prueba` (sin cambios, sin commit).
