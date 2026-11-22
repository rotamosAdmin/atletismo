# Proposal

## Why

La web, el fichero compartible y el repo contienen hoy a **todos los atletas de todos los clubes** de
cada jornada, aunque el club solo necesita a los suyos. Eso publica y guarda datos de menores de
otros clubes sin ninguna utilidad para quien administra la web. Hace falta poder decidir, con un
fichero de configuración, si se publican solo los atletas del club propio o los de todos los clubes.

## What Changes

- La configuración del club (`club.json`) incorpora un **alcance**: «solo mi club» o «todos los
  clubes». Si no se indica, se mantiene el comportamiento actual (todos).
- Con alcance «solo mi club», la extracción **no publica ni guarda** a los atletas de otros clubes:
  desaparecen del JSON de la jornada, del fichero compartible y del repo. También desaparecen las
  pruebas y grupos en los que no queda ningún atleta del club.
- El estado de la jornada («Lista de salida», «En curso», «Finalizada») sigue calculándose con todas
  las pruebas de la jornada, no solo con las del club.
- Con alcance «solo mi club» y ninguna participación del club en la jornada, no se publica esa
  jornada y se avisa en la ejecución.
- Una configuración incorrecta (alcance desconocido, o «solo mi club» sin nombres de club) detiene la
  extracción con un error claro, sin modificar datos.
- En la web, una jornada que contiene un único club lo muestra directamente, sin tener que elegirlo
  en el selector.
- No cambia el aviso por correo: sigue usando todos los clubes de la jornada extraída, porque se
  calcula en el ordenador del administrador y no se publica.

## Capabilities

### New Capabilities
<!-- Ninguna -->

### Modified Capabilities
- `extraccion-jornada-fam`: nuevo requisito «Alcance de los datos publicados» (y su validación).
- `consulta-jornada`: «Filtrado por club» muestra directamente el club cuando la jornada solo
  contiene uno.

## Impact

- **Código**: `fam/club.py` (lectura y validación del alcance), `fam/salida.py` (filtrado de atletas,
  grupos y pruebas al preparar los datos públicos), `fam/__main__.py` (aviso si el club no participa y
  resumen), `web/app.js` (selección automática del único club) y sus tests (`tests/test_salida.py`,
  `tests/web.test.js`).
- **Configuración**: `club.json` del repo pasa a `"alcance": "club"`; se documenta en el README.
- **Datos ya publicados**: las jornadas actuales contienen todos los clubes; hay que volver a
  extraerlas para filtrarlas, y sus versiones completas siguen en el historial de git. La purga inicial
  del cambio `retencion-datos-semanales` debe ejecutarse **después** de este cambio e incluir esas
  versiones (ver su tarea 5.1).
- **Sin impacto**: lectura de la FAM, avisos por correo, PWA, hosting y despliegue.
- **Fuera de alcance**: compartir por WhatsApp y la retención por semanas (cambios aparte).
