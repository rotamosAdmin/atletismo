# Tasks

Requisito: `fecha-segun-convocatoria` ya implementado.

## 1. Conservar la hora si nada cambia

- [x] 1.1 En la escritura de la jornada, reutilizar `extraido_en` cuando los datos públicos no cambian y anotar esa hora en la jornada; verificar con tests: sin cambios (JSON, índice y fichero compartible idénticos), con cambios y primera publicación.
- [x] 1.2 Verificar con un test de publicación sobre un repo temporal que relanzar sin cambios no crea commit y muestra «Publicar: sin cambios», y que un cambio solo en `web/app.js` actualiza el fichero compartible conservando la hora.
- [x] 1.3 Actualizar en `README.md` lo que da por hecho que cada publicación genera commit; verificar buscando «sin cambios» y «commit».

## 2. Hora de los datos en la web, el correo y el PDF

- [x] 2.1 Añadir `tzdata` a `requirements.txt` y la función que compone «Datos del …» en hora de Madrid; verificar con tests de verano, invierno, septiembre y cambio de día respecto a UTC.
- [x] 2.2 Incluirla en `contenido_aviso`, excluirla de `resumen` y mostrarla en el texto, el HTML y la primera página del PDF; verificar con tests los escenarios de las specs, incluido que la huella de un contenido sin hora no cambia y el caso de un club cuyos atletas no se publican.
- [x] 2.3 En `web/app.js`, mostrar «Datos del …» en hora de Madrid desde una función de la lógica pura; verificar con `tests/web.test.js` que coincide con la salida de Python para los doce meses.

## 3. Inicio prueba

- [x] 3.1 Cambiar la nota a «Inicio prueba: X» en `fam/avisos.py` y `web/app.js` y actualizar los tests que esperan la frase anterior; verificar con `python -m pytest` y buscando «la prueba empieza» en `fam/`, `web/app.js`, `tests/` y `README.md`.
- [x] 3.2 Subir la versión de caché de `web/sw.js` y documentar en `README.md` la hora de los datos y el nuevo texto; verificar abriendo la web en local dos veces que muestra ambos textos y que el PDF de un aviso de prueba los lleva.

## Workflow follow-up

- Subir a `main` y volver a publicar las jornadas vigentes para regenerar sus ficheros compartibles.
- Archivar el cambio cuando la web y un correo real muestren los textos nuevos.
