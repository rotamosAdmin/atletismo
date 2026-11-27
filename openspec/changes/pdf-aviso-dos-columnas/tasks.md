# Tasks

## 1. Maquetación a dos columnas

- [x] 1.1 Generar el PDF en A4 apaisado sin salto automático de página y colocar cada prueba en su columna (izquierda, derecha, página siguiente) según `_alto_bloque`, con el título de la jornada y el aviso general a todo el ancho encima de las columnas. Verificarlo con tests de orientación apaisada, de que una prueba que no cabe en la columna izquierda empieza en la derecha y de que ninguna prueba se parte entre columnas ni páginas
- [x] 1.2 Pintar título, grupo, horarios, marca de «no disponibles» y tabla con el ancho y la `x` de la columna, con los anchos de la tabla proporcionales a la columna y recorte dentro de cada celda. Verificarlo con un test de nombre y descripción largos que no invaden la otra columna
- [x] 1.3 Poner el grupo y la nota «Inicio prueba general» en una sola línea y quitar esa línea de `_alto_bloque`. Verificarlo con un test que busca «Grupo A - 16:25 - Inicio prueba general: 16:05» en el texto del PDF
- [x] 1.4 Pintar el separador al ancho de la columna solo cuando la prueba no es la primera de su columna. Verificarlo con un test que cuenta las líneas de cada página frente a las pruebas y columnas usadas

## 2. Tests existentes

- [x] 2.1 Adaptar los tests de varias páginas (pie, cabecera desde la segunda, pruebas no partidas, horarios) al nuevo número de pruebas por página, manteniendo lo que comprueban
- [x] 2.2 Verificar que el mensaje de horarios no legibles se lee entero dentro de los márgenes de la primera página

## 3. Integración

- [x] 3.1 Generar el PDF de Moralzarzal de la jornada 14038 y comprobar que ocupa 2 páginas; revisarlo a mano frente al prototipo
- [x] 3.2 Ejecutar la batería completa (`python -m pytest`) y verificar que pasa entera
