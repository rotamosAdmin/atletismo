# Design

## Context

Cada entrada de `contenido_aviso` ya lleva las dos horas: `hora` (comienzo de la prueba) y `hora_grupo` (comienzo del grupo o serie del club). El texto, el HTML y el PDF destacan `hora` y añaden `hora_grupo` en la línea del grupo. La web destaca `g.hora || p.hora` y ordena con la clave `claveHora(g.fecha || p.fecha, g.hora || p.hora)` (`web/app.js`). El lector guarda `fecha` en cada grupo y en cada prueba.

La huella del aviso (`resumen`) es el JSON del contenido sin `datos`. Cualquier clave nueva o cambio de orden en `pruebas` cambia la huella y provoca un reenvío.

## Goals / Non-Goals

**Goals:**
- Que la hora destacada y el orden del aviso sean los mismos que en la web.
- Que el PDF separe las pruebas de forma visible también impreso en blanco y negro.
- Que este cambio no reenvíe avisos a clubes cuyo contenido no cambia.

**Non-Goals:**
- Forzar el reenvío de los avisos de la semana en curso. Se hace a mano borrando el registro de envíos si se quiere.
- Cambiar la forma de los datos del contenido.

## Decisions

**Hora destacada = `hora_grupo or hora`, calculada al pintar.** Un auxiliar en `avisos.py` (por ejemplo `hora_destacada(entrada)`) lo usan `cuerpo_texto`, `cuerpo_html` y `aviso_pdf`, así los tres no pueden divergir. No se guarda como clave nueva en el contenido: cambiaría la huella de todos los avisos y se reenviarían todos, que es lo que la usuaria no quiere. La alternativa de intercambiar los valores de `hora` y `hora_grupo` en el contenido se descarta por el mismo motivo y porque confundiría el significado de las claves.

**Línea del grupo sin cambios de datos.** Se mantiene «grupo - hora_grupo» y la nota de la hora de la prueba (`nota_hora_prueba`) como en la web, aunque la hora del grupo se repita con la destacada. Su texto pasa de «Inicio prueba: X» a «Inicio prueba general: X» en el aviso y en la web: con la hora del grupo destacada, «Inicio prueba» podía leerse como la hora a la que compite el club. La nota se calcula al pintar y no está en el contenido, así que el cambio de texto no cambia la huella ni reenvía avisos.

**Orden por fecha y hora del grupo, con la fecha solo en la clave de orden.** `contenido_aviso` ordena por `(fecha del grupo o de la prueba o de la jornada como fecha, minutos de hora_grupo o hora, minutos de hora, descripción)`. La fecha `dd/mm/aaaa` se convierte a `(aaaa, mm, dd)`. Para que el orden coincida con la web, una fecha que falta o no es válida va al principio (la web usa `0000-00-00`) y una hora que falta va al final (la web usa `99:99`, y `_minutos` ya devuelve 24:00). La fecha no se añade a las entradas, así la huella solo cambia cuando cambia el orden resultante.

**Separador del PDF: línea fina gris a todo el ancho.** Antes de cada prueba que no sea la primera de la página: hueco de unos 3 mm, línea de 0,3 mm en gris medio y otro hueco de unos 3 mm. Se decide después del salto de página: si la prueba empieza página, no lleva línea. `_alto_bloque` suma el alto del separador para que la comprobación de «no partir una prueba» siga siendo exacta. Se descarta una franja de color de fondo para el título porque gasta tinta y en blanco y negro se distingue peor que una línea.

## Risks / Trade-offs

- [Los clubes cuyas pruebas cambian de orden reciben otra vez el aviso en la siguiente pasada] → Es el comportamiento normal ante un cambio de contenido y además corrige un orden que estaba mal. Los demás clubes no reciben nada. Si se quiere reenviar a todos, se borra a mano el registro de envíos del publicador.
- [Los avisos ya enviados esta semana siguen mostrando la hora de la prueba en grande] → Aceptado. La usuaria reenviará a mano si lo considera necesario.
- [El orden puede no coincidir con la web cuando falta la fecha o la hora] → Se replica el mismo criterio de la web para los valores que faltan y se prueba con un test.
