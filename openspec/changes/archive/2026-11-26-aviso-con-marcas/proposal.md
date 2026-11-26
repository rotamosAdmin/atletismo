# Proposal

## Why

El aviso por correo que reciben los clubes enseña menos que la web: no lleva la marca personal (MI) de cada atleta en cada prueba ni su calle u orden de salida, que es justo lo que el club consulta para preparar a sus atletas. Obliga a abrir la web para completarlo, que es lo que el aviso quería evitar. Además, un PDF con varias páginas no indica en qué página se está ni de qué competición es cada hoja, algo que se nota al imprimirlo y separar las hojas.

## What Changes

- El PDF y el cuerpo del correo (texto plano y HTML) muestran, por cada atleta, su **MI** (o "Sin MI" si no la tiene) y su **calle u orden** de salida, como la web.
- Cuando un grupo empieza a una hora distinta de la de la prueba, se indica "la prueba empieza a las X", como la web.
- Los atletas de cada prueba se ordenan por calle u orden, como la web, y no por dorsal.
- El aviso sigue sin incluir resultados, puestos ni licencias: solo se envía en lista de salida, cuando todavía no hay resultados.
- Un cambio de MI, de calle o de orden de un atleta del club cuenta como contenido cambiado, de modo que el aviso se reenvía con los datos actualizados.
- El PDF lleva en todas las páginas un pie con "Página X de N", incluso si solo tiene una.
- En las páginas del PDF a partir de la segunda, una cabecera indica la competición y el club, con el formato "Reunión FAM 4 Gallur 22/11/2026 Club: Atletismo Moralzarzal".

Fuera de alcance: resultados, puestos, "Mejora MI" y marcas DNS/DNF/DQ/NM en el aviso; fecha de nacimiento y licencias; el cambio de la vista de la web.

## Capabilities

### New Capabilities
<!-- Ninguna. -->

### Modified Capabilities
- `aviso-por-email`: cambian los requisitos "Contenido del PDF" (MI, calle/orden, nota de hora de la prueba y orden de los atletas), "Resumen en el cuerpo del correo" (los datos nuevos, también en texto y HTML) y "Un solo aviso por jornada y club" (el cambio de MI, calle u orden provoca el reenvío); y se añade el requisito "Paginación del PDF" (pie con página X de N y cabecera con la competición a partir de la segunda página).

## Impact

- `fam/avisos.py`: `contenido_aviso` añade `mi`, `calle` y `orden` a cada atleta y ordena como la web; `cuerpo_texto` y `cuerpo_html` los muestran. Como la huella del aviso se calcula sobre el contenido, cambia sola.
- `fam/aviso_pdf.py`: columnas nuevas (calle/orden y MI), nota de hora de la prueba, y cabecera y pie de página.
- Tests de avisos y del PDF, que hoy comprueban que MI no aparece.
- Los avisos ya enviados con el formato anterior se reenviarían si se relanza la jornada, porque la huella cambia. Solo afecta a jornadas aún en lista de salida.
- Datos personales: la MI de un atleta ya figura en la web pública y en el JSON de la jornada. Cada club sigue recibiendo solo a sus atletas.
