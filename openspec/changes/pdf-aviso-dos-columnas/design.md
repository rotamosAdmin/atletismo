# Design

## Context

`fam/aviso_pdf.py` genera hoy un A4 vertical con fpdf2: cada prueba se pinta con celdas de ancho 0 (hasta el margen derecho), `_alto_bloque` calcula su alto y, si no cabe, `add_page`. El salto automático de página está activo con margen de 15 mm. La cabecera (desde la página 2) y el pie «Página X de N» salen de `header()` y `footer()`. El recuadro de «Horarios específicos no disponibles» (`_marca`) usa todo el ancho útil (`pdf.epw`). Con el cambio `hora-del-grupo-en-aviso` ya hay separador entre pruebas y letra reducida (prueba 11, grupo 9,5, tabla 9; filas de 5,5 mm).

Un prototipo con la jornada 14038 confirmó el formato: dos columnas de unos 129,5 mm con 8 mm de hueco, 2 páginas.

## Goals / Non-Goals

**Goals:**
- A4 apaisado a dos columnas, con el orden de lectura columna izquierda, columna derecha, página siguiente.
- Ninguna prueba partida, con la misma exactitud de alto que hoy.
- Mismo contenido que ahora, legible impreso en blanco y negro.

**Non-Goals:**
- Cambiar el correo, el contenido del aviso o su huella.
- Elegir formato por club o por número de pruebas: siempre dos columnas.
- Reducir más la letra.

## Decisions

**Colocación manual de columnas, sin salto automático.** Se desactiva `set_auto_page_break` y el generador lleva la columna actual (0 o 1), su `x` y el `y` donde empiezan las columnas de la página (debajo del título en la primera página y debajo de la cabecera en las demás). Antes de cada prueba se calcula su alto con `_alto_bloque` (incluido el separador si no es la primera de la columna): si no cabe hasta el límite inferior (alto de la página menos el margen y el pie), pasa a la columna derecha o, si ya está en ella, a una página nueva. Se descarta el modo de columnas de texto de fpdf2 (`text_columns`) porque está pensado para párrafos y no para tablas que no deben partirse.

**Todo con ancho explícito de columna.** Las celdas de título, grupo y horarios usan el ancho de la columna (no 0) y se colocan con `set_x` en la `x` de la columna. Los anchos de la tabla son 12, 67,5, 10, 20 y 20 mm (dorsal, atleta, categoría, calle u orden y MI) sobre una columna de 129,5 mm. Con los atletas de las fixtures y de las jornadas publicadas, MI y calle u orden miden como mucho 15 mm, y el 99 % de los nombres hasta 63 mm. Un nombre que aun así no cabe se escribe con letra más pequeña, hasta 7 puntos, antes de recortarlo, para no perder datos. Los textos de título y grupo también se recortan con `_ajustar` para que una descripción larga no invada la otra columna. `_marca` recibe el ancho y la `x` donde pintar: el aviso general usa el ancho completo y la marca de grupo el de la columna.

**Grupo y nota en una línea.** «Grupo B - 11:00 - Inicio prueba general: 10:00». `_alto_bloque` deja de sumar la línea de la nota. Si en una columna no cabe, se recorta como cualquier otra celda; en el prototipo cabe con holgura.

**Separador por columna.** La línea gris va del borde izquierdo al derecho de la columna y solo cuando la prueba no es la primera de su columna.

## Risks / Trade-offs

- [Nombres o descripciones largos tienen menos sitio que en vertical] → La columna de atleta pasa de 72 a 67,5 mm y los nombres más largos reducen la letra; solo se recorta un nombre que no cabe ni a 7 puntos. Las descripciones y líneas de grupo demasiado largas se recortan al ancho de la columna, sin invadir la otra.
- [Hueco al pie de una columna cuando la siguiente prueba no cabe] → Es el precio de no partir pruebas, igual que hoy entre páginas.
- [Una prueba más alta que una columna entera (muchísimos atletas)] → Hoy pasa lo mismo con una página: se pinta igualmente desde arriba de una columna nueva. Se mantiene ese comportamiento y no se considera un caso real de un solo club.
- [Impresión] → Las impresoras imprimen A4 apaisado sin configuración especial; el PDF declara la orientación.
