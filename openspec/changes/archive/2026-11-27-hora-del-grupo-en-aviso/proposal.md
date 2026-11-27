# Proposal

## Why

La web muestra para cada prueba la hora a la que empieza el grupo o la serie de los atletas del club, que es la hora a la que compiten de verdad. El correo y el PDF del aviso, en cambio, destacan la hora de comienzo de la prueba y ordenan por ella. Si el club no corre en las primeras series, el aviso da una hora anterior a la real y puede ordenar las pruebas de otra forma que la web. Además, en el PDF las pruebas solo están separadas por un hueco pequeño y no queda claro a qué prueba pertenece cada tabla de atletas.

## What Changes

- En el PDF y en el cuerpo del correo (texto plano y HTML), la hora destacada de cada prueba pasa a ser la hora del grupo del club, como en la web. Si el grupo no tiene hora, se usa la de la prueba.
- Se mantiene la línea con la hora de comienzo de la prueba cuando difiere de la del grupo, pero su texto pasa de «Inicio prueba: X» a «Inicio prueba general: X» en el aviso y en la web, para que no se confunda con la hora a la que compite el club.
- Las pruebas del aviso se ordenan siempre por la fecha y la hora del grupo, como en la web, y luego por la hora de la prueba y la descripción.
- El PDF separa cada prueba de la anterior con una línea horizontal y más espacio, sin que eso haga que una prueba se parta entre dos páginas.
- No se reenvía de forma automática ningún aviso ya enviado solo por este cambio de formato. Si un club recibe sus pruebas en otro orden, su huella cambia y el aviso se reenvía en la siguiente pasada, como cualquier cambio de contenido. Si hace falta reenviar a todos, se hace a mano.

Fuera de alcance: la web, que ya destaca y ordena así (solo cambia el texto «Inicio prueba general»); cambios en los horarios de calentamiento, cámara y pista; el diseño del correo HTML, salvo la hora destacada.

## Capabilities

### New Capabilities
<!-- Ninguna. -->

### Modified Capabilities
- `aviso-por-email`: cambian los requisitos «Contenido del PDF» (hora destacada del grupo, orden por fecha y hora del grupo, separación visible entre pruebas), «Resumen en el cuerpo del correo» (la misma hora destacada y el mismo orden en texto y HTML) y «Texto del inicio de la prueba en el aviso» («Inicio prueba general: X»).
- `consulta-jornada`: cambia el requisito «Texto del inicio de la prueba» («Inicio prueba general: X» en la vista por hora).

## Impact

- `fam/avisos.py`: `contenido_aviso` ordena por la fecha y la hora del grupo, sin añadir claves al contenido, para que la huella solo cambie cuando cambia el orden. `cuerpo_texto` y `cuerpo_html` destacan la hora del grupo.
- `fam/aviso_pdf.py`: la hora destacada es la del grupo, hay una línea separadora entre pruebas y `_alto_bloque` la tiene en cuenta.
- `web/app.js`: el texto de la nota pasa a «Inicio prueba general: X». Las descargas HTML ya publicadas llevan el texto anterior hasta que se regeneren.
- Tests de avisos y del PDF que comprueban la hora destacada y el orden.
- Avisos ya enviados: solo se reenvían los de clubes cuyas pruebas cambian de orden. Los demás se quedan como se enviaron.
