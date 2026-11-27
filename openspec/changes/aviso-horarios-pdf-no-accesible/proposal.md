# Proposal

## Why

Cuando no se puede acceder al PDF «Reglamento y horario» (p. ej. el enlace de la FAM responde 404, como en
las jornadas 14042 y 14043), la web y los avisos dicen «Error conectando con la Federación, recomendada
verificación manual», que no explica qué falta. Y si la jornada no enlaza ningún PDF no se dice nada,
aunque tampoco se han podido verificar los horarios.

## What Changes

- El mensaje pasa a ser «Error verificando horarios de cámara de llamada (PDF no accesible), recomendada
  verificación manual posterior» en la web, el fichero compartible, el correo (texto y HTML) y el PDF.
- Es el único mensaje para cualquier fallo del PDF: enlace no válido, descarga fallida, PDF ilegible o
  tabla no reconocida.
- Sale también cuando la jornada no enlaza ningún PDF (hoy no sale nada).
- Los clubes que ya recibieron el aviso con el texto anterior, o sin mensaje por no haber enlace, lo reciben
  de nuevo al volver a publicar la jornada en lista de salida. Los avisos con horarios leídos no se reenvían.
- El aviso al servicio técnico no cambia: se envía solo cuando hay un PDF enlazado que no se puede leer, no
  cuando falta el enlace.

## Capabilities

### New Capabilities

Ninguna.

### Modified Capabilities

- `extraccion-jornada-fam`: una jornada sin PDF enlazado deja constancia de que no se han podido verificar
  los horarios.
- `consulta-jornada`: texto del mensaje y casos en que se muestra.
- `aviso-por-email`: texto del mensaje, casos en que se muestra y reenvío.

## Impact

- Código: `fam/lector.py`, `fam/salida.py`, `fam/avisos.py`, `fam/aviso_pdf.py`, `web/app.js`, tests y
  `README.md`.
- La web publicada muestra el texto nuevo en cuanto se sube el código; los ficheros compartibles y los
  correos, al volver a publicar cada jornada.
- Las jornadas guardadas sin PDF enlazado cambian sus datos en la siguiente publicación, y con ellos su hora
  de los datos.
- `hora-datos-e-inicio-prueba` está implementado y sin archivar; no modifica los mismos requisitos.
