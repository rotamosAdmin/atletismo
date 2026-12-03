# Proposal

## Why

La FAM ha cambiado la cabecera de la tabla de horarios en la convocatoria de la jornada 14058: las etiquetas
ocupan ahora dos líneas («Inicio / prueba», «Cámara / Llamadas», «Acceso / pista») y «Inicio» ya no queda a
la altura de «Prueba». El lector solo reconoce una tabla si ve las dos palabras en la misma línea, así que no
encuentra ninguna y los clubes han recibido el aviso sin horarios. Además, ese aviso dice «PDF no accesible»
aunque el PDF se ha descargado bien: el PDF se lee perfectamente a simple vista, lo que no se reconoce es
su formato al leerlo de forma automática, y el mensaje confunde a quien tiene que verificarlo.

## What Changes

- La cabecera de una tabla de horarios se reconoce por «Prueba» y la columna de grupo o serie («Serie» o
  «Grupo») en la misma línea. «Inicio» deja de ser la ancla y se sigue exigiendo como columna de la tabla.
  Las etiquetas pueden ocupar una o varias líneas dentro de su celda.
- La convocatoria de la jornada 14058 pasa a ser un caso de prueba real, junto a las de 14038 y 14042.
- El aviso de error de horarios distingue tres casos:
  - **PDF no accesible** (no hay enlace, el enlace no es válido o la descarga falla: 404, bloqueo de la FAM,
    tiempo agotado): se mantiene «Error verificando horarios de cámara de llamada (PDF no accesible),
    recomendada verificación manual posterior».
  - **Formato de documento no reconocido** (el enlace responde bien, pero con algo que no es un PDF, como una
    página web o un `.php`): «Error verificando horarios de cámara de llamada (formato de documento no
    reconocido), recomendada verificación manual posterior».
  - **Formato del PDF no reconocido** (se ha descargado un PDF, pero no se puede abrir o no tiene una tabla de
    horarios reconocible): «Error verificando horarios de cámara de llamada (formato del PDF no reconocido),
    recomendada verificación manual posterior».
- Los datos publicados de la jornada dicen cuál de los tres casos es, sin el detalle técnico del error.
  La web, el correo, el PDF del aviso y el correo al servicio técnico muestran el texto que corresponde.
- Los clubes cuyo aviso cambie de texto reciben un aviso nuevo (ya ocurre con cualquier cambio de texto).

## Capabilities

### New Capabilities

Ninguna.

### Modified Capabilities

- `extraccion-jornada-fam`: la tabla se reconoce aunque sus etiquetas ocupen varias líneas, y los datos
  de la jornada indican cuál de los tres casos ha impedido leer los horarios.
- `aviso-por-email`: el mensaje de error de horarios del correo y del PDF depende del caso.
- `consulta-jornada`: el mensaje de error de horarios de la web depende del caso.

## Impact

- `fam/horarios.py` (detección de cabeceras), `fam/lector.py` (comprobación de que lo descargado es un
  PDF y nuevo tipo de error para lo que no lo es), `fam/salida.py` (dato publicado), `fam/avisos.py` (texto del aviso y del
  correo técnico), `web/app.js` (texto de la web).
- Tests: `tests/test_horarios.py`, `tests/test_lector.py`, `tests/test_avisos.py`, `tests/web.test.js`;
  nueva fixture `tests/fixtures/horarios_14058.pdf`.
- `README.md` (tabla de horarios).
- Los ficheros compartibles de `web/descargas/` toman el texto nuevo al volver a publicar.
