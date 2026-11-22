# Tasks

## 1. Configuración del alcance

- [x] 1.1 Añadir a `Club` en `fam/club.py` la lectura de `alcance` (`club` o `todos`, por defecto `todos`) y la validación (alcance desconocido y `club` sin nombres lanzan un error claro); verificar con tests en `tests/test_club.py` (crearlo si no existe, o añadirlos si ya existe): sin clave vale `todos`, `club` y `todos` se cargan, y los dos errores.
- [x] 1.2 Hacer que `fam/__main__.py` cargue la configuración antes de leer la FAM y termine con código de error y mensaje claro, sin modificar datos, si la configuración no es válida; verificar con un test que lanza `main` con un `club.json` inválido en una carpeta temporal y comprueba el código de salida y que no se crea nada.

## 2. Filtrado al publicar

- [x] 2.1 Implementar en `fam/salida.py` el filtrado de la jornada al preparar los datos públicos (solo atletas con `Club.es_propio` cuando el alcance es `club`; sin grupos ni pruebas vacíos; estado calculado sobre la jornada completa) y usarlo en `datos_publicos`; verificar con tests en `tests/test_salida.py`: `club` deja solo el club propio, `todos` lo deja todo, pruebas y grupos sin atletas desaparecen, y el estado es «En curso» si las pruebas del club están finalizadas y otras no.
- [x] 2.2 Si tras filtrar no queda ninguna prueba, no escribir el JSON, el fichero compartible ni la entrada del índice, mostrar un `AVISO` y seguir con el resto del proceso con código de salida 0; mostrar en el resumen los atletas y pruebas publicados frente a los leídos; verificar con un test de `main` en carpeta temporal con un club que no participa (no hay ficheros de la jornada, el aviso aparece y el código es 0).
- [x] 2.3 Comprobar que el aviso por correo sigue recibiendo la jornada completa: verificar con un test en `tests/test_avisos.py` que con alcance `club` se genera el aviso de un club suscrito distinto del propio con sus atletas.

## 3. Web

- [x] 3.1 En `web/app.js`, cuando `clubesDe(filas)` devuelve un solo club, seleccionarlo si no hay club en el enlace ni recordado (con varios clubes no cambia nada); verificar con un test en `tests/web.test.js` de la lógica de selección (un club, varios clubes, club del enlace y club recordado) y abriendo la web en local con una jornada de un solo club.

## 4. Configuración, documentación y datos actuales

- [x] 4.1 Poner `"alcance": "club"` en `club.json` y documentar en el README la clave, sus dos valores, el valor por defecto, qué desaparece de la web con `club` y que hay que revisar el `AVISO` de nombres parecidos antes de publicar; verificar que el README coincide con el comportamiento de 1.1 y 2.1.
- [x] 4.2 Volver a extraer las jornadas de la semana (13471, 14035, 14036, 14041) con el alcance `club` y verificar que `web/jornadas/*.json` y `web/descargas/*.html` solo contienen atletas del club propio (por ejemplo, comprobando con un script que los clubes distintos del propio no aparecen) y que `python -m pytest` pasa.

## Workflow follow-up

- Aplicar este cambio antes que la purga inicial de `retencion-datos-semanales` (su tarea 5.1).
- Archivar el cambio cuando el filtrado funcione en producción.
