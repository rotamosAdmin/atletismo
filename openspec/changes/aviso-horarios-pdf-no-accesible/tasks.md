# Tasks

## 1. Estado de los horarios publicados

- [x] 1.1 En `fam/lector.py`, dar un estado propio a «hay enlace pero no se puede bajar el PDF» y dejar `no_publicado` solo para la jornada sin enlace; verificar con tests de los dos casos.
- [x] 1.2 Publicar `no_publicado` como `error` desde un único sitio de `fam/salida.py`, usado también por el contenido del aviso; verificar con tests que el JSON y el aviso lo llevan sin enlace, no llevan nada en «sin leer» y que sin enlace no se avisa al servicio técnico.

## 2. Mensaje nuevo en el correo, el PDF y la web

- [x] 2.1 En `fam/avisos.py`, cambiar el texto e incluirlo en el contenido del aviso cuando hay error, y tomarlo de ahí en el texto, el HTML y el PDF; verificar con tests los escenarios de reenvío: registro con el texto anterior, registro sin mensaje por no haber enlace, enlace roto que pasa a sin enlace, y aviso con horarios que no se reenvía.
- [x] 2.2 En `fam/aviso_pdf.py`, ajustar la marca a varias líneas; verificar con un test que el mensaje está completo y que cada línea cabe en los márgenes, y mirando el PDF generado.
- [x] 2.3 En `web/app.js`, cambiar el texto del aviso; verificar con un test que coincide con el de Python y abriendo en local una jornada con error.

## 3. Documentación

- [x] 3.1 Actualizar `README.md` (tabla de horarios, jornada sin PDF y reenvío); verificar con `python -m pytest` y buscando «Error conectando» en `fam/`, `web/app.js`, `tests/` y `README.md`, donde solo puede quedar en los tests de reenvío desde el texto anterior.

## Workflow follow-up

- Subir a `main` y volver a publicar las jornadas vigentes; las que estén sin horarios reenvían su aviso.
- Archivar el cambio cuando la web y un correo real muestren el mensaje nuevo.
