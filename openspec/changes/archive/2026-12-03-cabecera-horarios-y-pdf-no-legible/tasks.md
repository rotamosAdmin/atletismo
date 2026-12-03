# Tasks

## 1. Cabecera de la tabla en varias líneas

- [x] 1.1 Añadir la convocatoria de 14058 como `tests/fixtures/horarios_14058.pdf` (descargada del enlace de la jornada; solo trae horarios) y un test que, con el lector actual, falle con `PlantillaDesconocida`; verificar que el test falla antes del arreglo.
- [x] 1.2 En `fam/horarios.py`, cambiar `_cabeceras` para que ancle en «Prueba» con «Serie» o «Grupo» en la misma línea a su derecha, sin exigir ahí «Inicio», y actualizar el docstring del módulo; verificar con el test de 1.1 que salen las 44 filas con las horas esperadas (por ejemplo, «200m Sub 8 Femenino - Serie 1»: 10:00, 10:20, 10:25, 10:30, y «Altura Sub 12 Masculino - Grupo C»: 11:50, 12:10, 12:15, 12:30).
- [x] 1.3 Añadir a `tests/pdfs_sinteticos.py` y `tests/test_horarios.py` los casos de la spec: cabecera en dos líneas con «Inicio» más arriba que «Prueba», varias tablas en dos líneas en la misma página y cabecera con «Prueba» y «Serie» pero sin «Inicio» (`PlantillaDesconocida`); verificar con `python -m pytest tests/test_horarios.py` que pasan también los de 14038 y 14042.

## 2. Motivo del error en la extracción y en lo publicado

- [x] 2.1 En `fam/lector.py`, devolver el tipo de error `formato` cuando lo descargado no empiece por `%PDF-` en sus primeros 1024 bytes, con un detalle que diga qué parece (página HTML u otro); verificar con tests en `tests/test_lector.py` que una página HTML (como un `.php`) da `formato`, un PDF dañado da `pdf`, y un 404 o un 403 siguen dando `descarga`.
- [x] 2.2 En `fam/salida.py`, publicar `horarios_error` (`pdf_no_accesible`, `documento_no_reconocido` o `pdf_no_reconocido`) junto a `horarios: "error"`, desde el mismo sitio que decide `horarios` y según la tabla del diseño; verificar con tests que cada tipo (sin enlace, enlace, descarga, formato, pdf, plantilla) publica su caso, que con `ok` no se publica y que los datos no llevan ni el tipo ni el mensaje.

## 3. Texto del aviso según el motivo

- [x] 3.1 En `fam/avisos.py`, sustituir `AVISO_ERROR_HORARIOS` por los tres textos y una función que elija según el caso; usarla en el contenido del aviso y en `cuerpo_soporte`; verificar con tests en `tests/test_avisos.py` los escenarios de la spec: primer aviso en cada uno de los tres casos, cambio de caso (reenvía), del enlace roto a sin enlace (no reenvía), error de formato avisado con «PDF no accesible» (reenvía con «formato del PDF no reconocido»), recuperación del PDF y correo técnico citando el texto de su caso.
- [x] 3.2 Comprobar que la marca de error del PDF del aviso (`fam/aviso_pdf.py`) cabe con los tres textos; verificar con el test de márgenes existente ampliado a los textos nuevos.
- [x] 3.3 En `web/app.js`, mostrar el texto según `horarios_error`, con «PDF no accesible» si falta; verificar con `tests/web.test.js` que las tres frases coinciden con las de Python y que sin `horarios_error` se muestra «PDF no accesible», y abriendo en local una jornada con cada caso.

## 4. Documentación y comprobación con la jornada real

- [x] 4.1 Actualizar la tabla de horarios de `README.md` con los tres mensajes y cuándo sale cada uno; verificar buscando «PDF no accesible» en `README.md`, `fam/`, `web/app.js` y `tests/`, y que todas las apariciones correspondan a ese caso.
- [x] 4.2 Ejecutar `python -m pytest` y los tests de la web, y extraer la jornada 14058 en simulación (sin enviar avisos); verificar que el informe de horarios da todos sus grupos identificados, o que los que no lo estén tienen un motivo que no es de lectura del PDF.

## Workflow follow-up

- Subir a `main` y actualizar el publicador local (`C:\publicador`); la siguiente pasada publica 14058 con horarios y reenvía el aviso completo a los clubes.
- Comprobar en la web y en un correo real de 14058 que salen los horarios.
- Archivar el cambio después.
