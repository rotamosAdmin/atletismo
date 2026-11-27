# Proposal

## Why

Una convocatoria puede no traer todas las horas, o traer alguna celda dudosa, y hoy eso deja al grupo (o a
la jornada entera) sin ningún horario aunque las demás sean claras. Además, la columna «Acceso» de las
convocatorias con solo «Acceso» e «Inicio» es la hora de cámara de llamadas y se muestra con otro nombre.

## What Changes

- Cada grupo muestra las horas que su convocatoria dé con claridad; las que falten o tengan varios valores
  se omiten, sin elegir entre valores dudosos.
- Se leen las tablas a las que les falten columnas de hora, siempre que tengan «Inicio», «Prueba» y la de
  grupo o serie.
- La columna «Acceso» de las tablas de «Acceso» e «Inicio» pasa a mostrarse como «Cámara».
- Se mantienen las protecciones: las horas mostradas deben ir en orden y, salvo en las tablas de «Acceso» e
  «Inicio» (donde manda la convocatoria), el inicio de la convocatoria debe coincidir con el de la FAM.
- «Horarios específicos no disponibles» solo cuando no haya ninguna hora fiable.
- La ejecución informa de los grupos con horas incompletas y de las columnas que falten en la tabla.
- La web usa siempre la versión publicada y lo guardado en el dispositivo solo sin conexión o con una red
  que no responde (ya desplegado, commit `435689f`).

## Capabilities

### New Capabilities

Ninguna.

### Modified Capabilities

- `extraccion-jornada-fam`: qué horas se aceptan de la convocatoria, qué tablas se leen y qué se informa.
- `consulta-jornada`: horas mostradas por grupo, cuándo sale la marca y versión de la web que se usa.
- `aviso-por-email`: horas mostradas en el PDF y el correo, y cuándo sale la marca.

## Impact

- Código: `fam/horarios.py`, `fam/salida.py`, `fam/avisos.py`, `fam/aviso_pdf.py`, `fam/__main__.py`,
  `web/app.js`, `web/style.css`, tests y `README.md`. Sin dependencias nuevas.
- Datos: el horario de un grupo puede llevar solo algunas horas y deja de llevar `acceso`.
- Operación: relanzar la 14268 reenvía su aviso con «Cámara». Una jornada con las cuatro horas completas no
  provoca reenvíos.
- Orden de aplicación: después de `fecha-segun-convocatoria`, que hay que archivar antes que este (las specs
  de este cambio parten de las suyas), y antes del resto de cambios pendientes. La subida de la versión de
  caché prevista en `hora-datos-e-inicio-prueba` deja de ser necesaria para que se vean sus textos.
