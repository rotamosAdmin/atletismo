# Proposal

## Why

La convocatoria («Reglamento y horario») es la que vale, y las páginas de la jornada pueden contradecirla:
la jornada 14268 figura el 02/12/2026 cuando su convocatoria dice 28/11/2026, y en tres de sus ocho
pruebas la hora publicada como inicio es la de acceso. La web y el aviso muestran hoy esos datos
equivocados, y la fecha errónea afecta además a qué jornadas se retiran.

## What Changes

- La fecha de la jornada, de sus pruebas y de sus grupos se toma de la línea «DÍA:» de la primera página de
  la convocatoria. La ejecución avisa cuando no coincide con la de las páginas de la FAM.
- Si en una ejecución la convocatoria no se puede leer, se conserva la fecha leída de ella anteriormente;
  si nunca se leyó, vale la de las páginas de la FAM.
- Las convocatorias con una tabla de solo «Acceso» e «Inicio» (hoy tratadas como ilegibles) pasan a
  leerse: cada grupo identificado muestra esas dos horas y su hora de inicio es la de la convocatoria.
  La hora de la prueba se ajusta en consecuencia.
- Las convocatorias con cuatro columnas de hora se comportan como hasta ahora: si el inicio no coincide con
  el de la FAM, el grupo se queda sin horarios.
- La ejecución informa de cada hora de inicio sustituida, destacando las de grupos del club propio.

## Capabilities

### New Capabilities

Ninguna.

### Modified Capabilities

- `extraccion-jornada-fam`: de dónde salen la fecha y, en las tablas de «Acceso» e «Inicio», las horas.
- `consulta-jornada`: la tira de horarios de un grupo puede tener solo acceso e inicio.
- `aviso-por-email`: lo mismo en el PDF y el correo, y un cambio de fecha o de hora de acceso reenvía el
  aviso.

## Impact

- Código: `fam/horarios.py`, `fam/lector.py`, `fam/__main__.py`, `fam/salida.py`, `fam/avisos.py`,
  `web/app.js`, tests y `README.md`. Sin dependencias nuevas ni peticiones adicionales a la FAM.
- Datos: el JSON de la jornada indica cuándo su fecha procede de la convocatoria; los horarios de un grupo
  pueden llevar `acceso`.
- Operación: relanzar la 14268 reenvía su aviso con la fecha y las horas corregidas. La retención (sin
  cambios en su regla) pasa a usar la fecha de la convocatoria.
- Orden de aplicación: primero; le siguen `hora-datos-e-inicio-prueba`, `aviso-copia-oculta` y
  `descubrimiento-automatico-jornadas`.
