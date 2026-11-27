# Tasks

## 1. Correo y avisos

- [x] 1.1 `pruebas` en `correo.json` (validación y `correo.ejemplo.json`) y `correo.a_pruebas`; verificar con tests: sustituye «Para», quita «Bcc», marca el asunto con la etiqueta y el número de destinatarios reales, y rechaza un `pruebas` mal formado.
- [x] 1.2 Los cuatro envíos aceptan `pruebas`, usan el registro aparte y no envían nada sin cuenta de pruebas; verificar con tests de cada envío: ninguna dirección real entre los destinatarios, registro real sin cambios, reenvío solo tras borrar el registro de pruebas y sin valores de `correo.json` en la salida.

## 2. Opciones

- [x] 2.1 `--avisos-a-pruebas` en `python -m fam` (URL, `--descubrir` e `--informar-fallo`), excluyente y válido sin `--publicar`; verificar con tests de la CLI y de la pasada.
- [x] 2.2 `-AvisosAPruebas` en `scripts/publicador.ps1` y el desplegable «Avisos» en `publicar.yml`; verificar con `tests/test_workflows.py` y con el script en una copia temporal.
- [x] 2.3 Documentar en `README.md` la cuenta de pruebas, la opción y el desplegable; verificar que los comandos se pueden ejecutar tal cual.

## 3. Puesta en marcha

- [x] 3.1 Añadir `pruebas` al `correo.json` de esta copia, restaurar `avisos.json` a `main` y enviar a pruebas el aviso de una jornada; verificar que llega a la cuenta de pruebas y que `.avisos/enviados.json` no cambia.
