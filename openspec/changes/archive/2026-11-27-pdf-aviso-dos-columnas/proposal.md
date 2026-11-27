# Proposal

## Why

Con la línea separadora entre pruebas, el PDF del aviso de una jornada como la 14038 ocupa 3 o 4 páginas, casi todas con pruebas de un solo atleta. Reducir más la letra lo haría difícil de leer impreso. Un A4 apaisado a dos columnas aprovecha mejor la hoja sin reducir la letra: el prototipo de la jornada 14038 pasa de 3 páginas a 2.

## What Changes

- El PDF del aviso pasa de A4 vertical a A4 apaisado con dos columnas. Las pruebas van primero por la columna izquierda, luego por la derecha y después a la página siguiente. Ninguna prueba se parte entre columnas ni entre páginas.
- La línea separadora va entre pruebas de la misma columna. La primera prueba de cada columna no la lleva.
- El título de la jornada y el aviso general de horarios no legibles ocupan todo el ancho de la primera página, encima de las columnas. La cabecera desde la segunda página y el pie «Página X de N» se mantienen, a todo el ancho.
- La tabla de atletas ocupa el ancho de su columna, con las mismas columnas que ahora (dorsal, atleta, categoría, calle u orden y MI). Un nombre largo se escribe con letra más pequeña antes de recortarse; cualquier otro texto que no cabe se recorta dentro de su celda, como ahora.
- El grupo y la nota «Inicio prueba general» van en una sola línea, como en el texto del correo.
- El tamaño de letra es el reducido actual. El correo no cambia.

## Capabilities

### New Capabilities
<!-- Ninguna. -->

### Modified Capabilities
- `aviso-por-email`: se añade el requisito «Formato del PDF» (A4 apaisado a dos columnas, sin partir pruebas) y cambia «Contenido del PDF» en la separación entre pruebas (por columna, no por página).

## Impact

- `fam/aviso_pdf.py`: orientación apaisada, colocación de cada prueba en su columna, anchos de la tabla según la columna, recuadro de «Horarios específicos no disponibles» al ancho de la columna y línea del grupo con la nota.
- Tests del PDF que cuentan páginas, cabeceras, pies, separadores y pruebas partidas.
- Depende del cambio `hora-del-grupo-en-aviso` (hora destacada, separador, «Inicio prueba general» y letra reducida), que debe estar archivado antes de archivar este.
- No cambia el contenido del aviso ni su huella: no reenvía ningún aviso.
