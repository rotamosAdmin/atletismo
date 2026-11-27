# Tasks

Requisito: `fecha-segun-convocatoria` implementado y archivado.

## 1. Lectura y asignación

- [x] 1.1 Hacer que `leer_pdf` admita cualquier subconjunto de columnas de hora con «Inicio», «Prueba» y grupo; verificar con PDF sintéticos (cada columna ausente, solo «Inicio», acceso e inicio, las cuatro) y que sin «Inicio» o sin grupo sigue siendo plantilla desconocida, actualizando los tests actuales.
- [x] 1.2 En `asignar`, aceptar por celda, aplicar orden y coincidencia, y escribir el horario como subconjunto de `{calentamiento, camara, pista}` con «Acceso» como cámara; verificar con tests cada escenario de «Horas omitidas por celda dudosa», «Horarios validados contra la FAM», «Horarios de convocatorias con acceso e inicio» y «Tabla con solo inicio», y que la 14038 pasa a 115 de 115.
- [x] 1.3 Añadir al informe `incompletos` y `columnas_ausentes` y mostrarlos en la ejecución, destacando el club propio; verificar con tests de salida de la línea de órdenes.

## 2. Presentación

- [x] 2.1 Mostrar las horas presentes en `fam/salida.py`, `fam/avisos.py` y `fam/aviso_pdf.py`, distinguiendo horario vacío de ausente; verificar con tests el texto, el HTML y el PDF (completo, incompleto, solo inicio, sin horario) y que la huella de una jornada de cuatro horas completas no cambia.
- [x] 2.2 Lo mismo en `horasDe` de `web/app.js` (leyendo `acceso` como cámara) y en `web/style.css`; verificar con `tests/web.test.js` y en Chrome a 360 px y 320 px con una, dos, tres y cuatro horas, en la web y en el fichero compartible.
- [x] 2.3 Actualizar `README.md`; verificar que no quedan afirmaciones contradictorias buscando «acceso», «plantilla» y «no disponibles».

## 3. Web al día

- [x] 3.1 Service worker con red primero, copia guardada sin conexión o sin respuesta y recarga al actualizarse; verificado en Chrome con la web anterior ya abierta, sin conexión, con red que no responde y en un dispositivo nuevo (commit `435689f`).

## 4. Comprobación de conjunto

- [x] 4.1 Ejecutar `python -m pytest` (con `git filter-repo` disponible) y extracciones locales simuladas de la 14268 y la 14038 sobre una copia temporal; verificar «Cámara 09:30 - Inicio 10:00» en «Jabalina (600g) Sub 16 Masculino» y el grupo F de Longitud Sub 12 sin calentamiento.

## Workflow follow-up

- Subir a `main`, relanzar la 14268 con «Simular avisos», revisar la salida y volver a lanzarla sin casillas.
- Archivar el cambio cuando la web y un correo real muestren los horarios.
