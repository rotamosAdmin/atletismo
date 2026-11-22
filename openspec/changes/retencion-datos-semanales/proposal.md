# Proposal

## Why

La web y el repo acumulan datos de atletas menores de edad: las jornadas de todas las semanas
(nombre, fecha de nacimiento, club, marcas) en `web/jornadas/` y `web/descargas/`, y un historial con
nombre, fecha de nacimiento y **licencia federativa** en `historial/resultados.csv`. Aunque la FAM
publique parte de esos datos, guardarlos de forma acumulativa en GitHub (y servirlos en la web
pública) va más allá de lo necesario: solo hacen falta los de la semana en curso. Hay que limitar lo
que se conserva y, como borrar ficheros no limpia el historial de git, purgar también lo ya subido.

## What Changes

- Al publicar una jornada (`--publicar`), se **conservan solo las jornadas de la última semana**:
  las de fecha dentro de los 7 días anteriores a la publicada (más las más recientes, nunca se
  borran) y se **borran del repo y de la web las demás**: su JSON, su fichero compartible y su
  entrada en el índice. Un fin de semana con jornada de sábado y de domingo se conserva entero.
- Tras borrarlas, `--publicar` **elimina también esas jornadas de todo el historial de git** y sube
  el resultado con un push forzado seguro, de forma que no quedan versiones antiguas en los commits.
- Se hace una **purga única** de lo ya subido: jornadas antiguas, descargas, `historial/` y los datos
  reales de atletas que aparecen en los ficheros de prueba y en los ejemplos de documentación, que se
  sustituyen por datos ficticios.
- **BREAKING**: se **elimina el historial de resultados** (`historial/resultados.csv` y todo lo que lo
  genera): ya no se acumulan resultados entre jornadas ni temporadas.
- `--publicar` hace commit solo de `web/` (ya no de `historial/`).
- Se documenta que Vercel conserva los despliegues anteriores con datos antiguos y se retiran.

## Capabilities

### New Capabilities
- `retencion-datos-jornada`: qué datos de jornadas se conservan en el repo y en la web (solo la
  semana en curso), cómo se retiran los antiguos (también del historial de git) y que los datos de
  ejemplo no contienen personas reales.

### Modified Capabilities
- `historial-resultados`: se eliminan todos sus requisitos (la capacidad desaparece).
- `extraccion-jornada-fam`: el escenario «Publicación» pasa a hacer commit solo de `web/`, retirar las
  jornadas antiguas y subir el repo sin esas versiones.
- `extraccion-jornada-fam` recibe además el requisito «Club propio configurable», trasladado sin
  cambios de comportamiento desde `historial-resultados`, porque `club.json` se sigue usando.
- `consulta-jornada`: «Datos publicados limitados» ya no menciona el historial. El selector de
  jornadas muestra solo las de la última semana, como consecuencia de la nueva capacidad.

## Impact

- **Código**: `fam/__main__.py` (publicación y retención), `fam/salida.py` (borrado de jornadas
  antiguas y del índice; comprobación de privacidad sin referencias al historial), eliminación de
  `fam/historial.py` y `tests/test_historial.py`; tests de la retención.
- **Repositorio**: reescritura del historial de git (`git filter-repo`, nueva dependencia de
  herramientas, no de ejecución) y push forzado; quien tenga otra copia del repo debe volver a
  clonar. Se retiran `historial/`, la mención del historial en `README.md`, `.github/workflows/tests.yml`
  y `.gitignore` si procede.
- **Vercel**: se borran los despliegues anteriores que contienen datos antiguos y se acorta su
  retención si el plan lo permite. Ninguna otra configuración cambia.
- **GitHub**: tras la purga, los commits reescritos pueden seguir accesibles por su identificador
  hasta que GitHub los recolecte; se solicita la recolección a su soporte.
- **Sin impacto**: extracción de la FAM, avisos por correo (`avisos.json`, lo que se envía no cambia),
  PWA, `sw.js` y lo que ve quien usa la web de la jornada en curso.
- **Fuera de alcance**: filtrar por club lo que se extrae (cambio aparte) y compartir por WhatsApp.
