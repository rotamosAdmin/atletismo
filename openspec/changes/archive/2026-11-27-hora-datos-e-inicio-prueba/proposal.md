# Proposal

## Why

La FAM puede cambiar una convocatoria o una lista después de enviado el aviso. La web muestra cuándo se
cargaron los datos, pero el correo y el PDF no, así que no se sabe a qué momento corresponde lo recibido.
Además, la frase «la prueba empieza a las X» se quiere sustituir por «Inicio prueba: X».

## What Changes

- La web muestra «Datos del 26 nov, 16:45» (hoy «datos del …»), en hora de Madrid.
- El correo (texto y HTML) y la primera página del PDF muestran la misma línea.
- Un cambio solo de esa hora no reenvía ningún aviso.
- La hora es la de la última extracción que cambió los datos publicados: relanzar una jornada sin cambios la
  conserva y no genera commit.
- «la prueba empieza a las X» pasa a ser «Inicio prueba: X» en la web, el correo y el PDF, en los mismos
  casos que hoy (grupo que empieza a una hora distinta de la de la prueba).

## Capabilities

### New Capabilities

Ninguna.

### Modified Capabilities

- `extraccion-jornada-fam`: qué hora de datos se publica cuando nada cambia.
- `consulta-jornada`: texto de la hora de los datos y del inicio de la prueba.
- `aviso-por-email`: la hora de los datos y el texto del inicio de la prueba en el PDF y el correo.

## Impact

- Código: `fam/salida.py`, `fam/avisos.py`, `fam/aviso_pdf.py`, `fam/__main__.py`, `web/app.js`,
  `web/sw.js`, tests y `README.md`.
- Dependencia nueva: `tzdata` (en Windows, Python no tiene la base de zonas horarias).
- Los ficheros compartibles ya generados mantienen los textos antiguos hasta que se vuelva a publicar su
  jornada.
- Orden de aplicación: segundo, después de `fecha-segun-convocatoria`. `descubrimiento-automatico-jornadas`
  depende de que relanzar sin cambios no genere commit.
