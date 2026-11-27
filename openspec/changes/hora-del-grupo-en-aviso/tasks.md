# Tasks

## 1. Contenido del aviso

- [x] 1.1 Añadir en `fam/avisos.py` el auxiliar de la hora destacada (`hora_grupo` y, si falta, `hora`) y verificarlo con tests unitarios de grupo con hora distinta, igual y sin hora
- [x] 1.2 Ordenar las entradas de `contenido_aviso()` por fecha del grupo (o de la prueba, o de la jornada), luego hora destacada, hora de la prueba y descripción, igual que la web con fechas y horas que faltan, sin añadir claves nuevas a las entradas. Verificarlo con tests de una serie tardía de una prueba temprana que pasa detrás de otra prueba, de dos grupos en fechas distintas y de una entrada sin hora
- [x] 1.3 Verificar con un test que la huella (`resumen`) de un contenido cuyo orden no cambia es la misma de antes del cambio, y que cambia cuando el orden de las pruebas cambia

## 2. Cuerpo del correo

- [x] 2.1 Destacar la hora del grupo en `cuerpo_texto()` y `cuerpo_html()` usando el auxiliar de la tarea 1.1, manteniendo «grupo - hora del grupo» y «Inicio prueba general: X». Verificarlo con tests de un grupo a las 16:25 en una prueba de las 16:05: la línea de prueba empieza por 16:25 y aparece «Inicio prueba general: 16:05»
- [x] 2.2 Actualizar los tests de cuerpo que esperan la hora de la prueba al principio de cada prueba y verificar que el texto y el HTML siguen llevando las mismas pruebas en el mismo orden

## 3. PDF

- [x] 3.1 Destacar la hora del grupo en el título de cada prueba de `fam/aviso_pdf.py` con el auxiliar de la tarea 1.1 y verificarlo con un test que busca «16:25  <descripción>» en el texto del PDF
- [x] 3.2 Añadir la línea separadora gris a todo el ancho, con hueco por encima y por debajo, antes de cada prueba que no sea la primera de su página, y sumar su alto en `_alto_bloque()`. Verificarlo con un test que cuenta las líneas dibujadas en el contenido del PDF (sin compresión) de un aviso de una página con varias pruebas, y con el test de varias páginas de que ninguna prueba se parte y de que la primera prueba de cada página no lleva línea
- [x] 3.3 Reducir la letra y el alto de fila del PDF (prueba 11, grupo 9,5 y tabla 9 puntos; filas de 5,5 mm; huecos de 3 mm) para compensar el separador: el aviso de Moralzarzal de la jornada 14038 pasa de 4 a 3 páginas

## 4. Texto de la hora de la prueba

- [x] 4.0 Cambiar «Inicio prueba» por «Inicio prueba general» en `nota_hora_prueba()` y en `web/app.js`, con sus tests, el README y los requisitos de texto de `aviso-por-email` y `consulta-jornada`

## 5. Integración

- [x] 5.1 Generar el aviso de una jornada real con `--simular-avisos`, sin enviar nada, y revisar a mano que las horas destacadas y el orden del PDF y del correo coinciden con la web, y que las pruebas del PDF se distinguen bien
- [x] 5.2 Ejecutar la batería completa (`python -m pytest`) y verificar que pasa entera
