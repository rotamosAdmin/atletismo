# Design

## Context

El aviso de un club sale de una única fuente, `contenido_aviso()` en `fam/avisos.py`. De ella salen el PDF (`fam/aviso_pdf.py`), el cuerpo en texto y en HTML y la huella `resumen()` que evita los reenvíos. Los datos que faltan ya están en el JSON de la jornada: cada atleta trae `mi`, `calle` y `orden` (la web los usa en `htmlResultado` y `etiquetaPosicion`). Ver proposal.md - Why.

El PDF usa fpdf2 con la fuente base Helvetica (Latin-1), sin compresión para poder comprobar su texto en los tests, y una prueba nunca se parte entre dos páginas (`will_page_break`).

## Goals / Non-Goals

**Goals:**
- Que el aviso muestre de cada atleta lo mismo que la web en la vista por hora, salvo los resultados.
- Que PDF, texto, HTML y huella sigan saliendo de la misma fuente y no puedan contradecirse.
- Pie y cabecera de página sin cambiar la regla de que una prueba no se parte.

**Non-Goals:**
- Cambiar la web o el formato de los datos extraídos.
- Mostrar resultados, puestos o "Mejora MI": el aviso solo sale en lista de salida.

## Decisions

**1. Se amplía `contenido_aviso()`, no se añaden fuentes paralelas.**
Cada atleta del contenido pasa a llevar `mi`, `calle` y `orden`, copiados campo a campo como hasta ahora. La huella se calcula sobre ese contenido, así que un cambio de MI, calle u orden la cambia sola y el aviso se reenvía, sin tocar `resumen()` ni el registro.
*Alternativa descartada:* dejar fuera MI y calle de la huella para no reenviar por cambios menores. Las calles se suelen asignar tarde y el club prefiere recibir la versión actualizada.

**2. La hora de la prueba se añade al contenido de cada entrada.**
Ya está en `hora` (prueba) y `hora_grupo`. La nota "la prueba empieza a las X" se pinta solo si difieren, en el PDF y en el correo, como hace la web. No hace falta un campo nuevo.

**3. Posición y orden de los atletas igual que la web.**
Se muestra "Calle N" si hay calle distinta de "0" y, si no, "Orden N", y vacío si no hay ninguna. Se ordena por ese número. Los que no tienen ninguno van al final, por dorsal, que es el criterio de hoy. La web los pone primero porque su número vale 0, pero en el correo tiene más sentido dejar al final los que no tienen datos.
*Alternativa descartada:* seguir ordenando por dorsal. No coincide con la web y rompe la lectura de una serie por calles.

**4. "Sin MI" se escribe en el contenido, no en cada salida.**
`contenido_aviso()` guarda `mi` tal cual viene de la FAM (vacío si no hay) y un único auxiliar convierte vacío en "Sin MI" y "MI 8.86" en el texto que ven PDF, texto y HTML. Así el rótulo no se repite en tres sitios.

**5. PDF: subclase de `FPDF` con `header()` y `footer()`.**
- Pie en todas las páginas: "Página {page_no} de {nb}", con `alias_nb_pages()` para que fpdf2 sustituya el total al terminar. Eso permite escribir "Página 1 de 1" en un PDF corto sin una segunda pasada.
- Cabecera solo si `page_no() > 1`, con "<jornada> <fecha> Club: <club>". El título completo de la primera página ya incluye esos datos.
- La cabecera ocupa altura en las páginas 2 en adelante. Como fpdf2 mueve la posición de escritura tras `header()`, `will_page_break()` ya la tiene en cuenta; basta con no fijar alturas a mano.
- El pie vive dentro del margen inferior de 15 mm que ya reserva el salto automático.

**6. Columnas del PDF.**
Dorsal, Atleta, Cat., Calle/Orden y MI, repartidas en los 180 mm útiles (por ejemplo 16, 72, 18, 38, 36). El nombre se acorta algo; con `latin1()` y una celda de ancho fijo, un nombre muy largo se recorta en la celda y no desborda la fila. En el cuerpo HTML el ancho máximo del correo es 560 px y la tabla admite las columnas nuevas.

## Risks / Trade-offs

- [El PDF crece y puede pasar a más páginas] → Es el caso para el que se pide la paginación; la prueba "no se parte" se mantiene.
- [Reenvío tras cualquier cambio de calle u orden, incluidos reajustes repetidos de la FAM] → Aceptado: es contenido real del aviso. Si resulta molesto, la huella puede excluir `orden` sin tocar el resto.
- [Los avisos ya enviados con el formato antiguo se reenvían al relanzar la jornada] → Solo ocurre si la jornada sigue en lista de salida; una jornada en curso o finalizada no envía nada.
- [Un nombre largo se recorta en la columna de Atleta] → Se comprueba con un nombre largo en los tests del PDF.

## Migration Plan

Sin migración de datos: `.avisos/enviados.json` guarda huellas y el cambio de formato las invalida por sí mismo. Despliegue normal con `git push`; el runner actualiza su clon en cada ejecución. Para volver atrás basta revertir el commit.
