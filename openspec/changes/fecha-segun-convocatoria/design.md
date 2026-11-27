# Design

## Context

Ver `proposal.md` (Why) y las specs del cambio. Lo que condiciona el diseño:

- El PDF de la convocatoria ya se descarga en cada extracción para leer los horarios (`fam/lector.py`,
  `fam/horarios.py`). Hoy solo se admite la tabla de cuatro horas; la de «Acceso» e «Inicio» lanza
  `PlantillaDesconocida`.
- Las cuatro convocatorias reales revisadas (14037, 14038, 14042 y 14268) llevan en la primera página
  `DÍA: dd/mm/aaaa` o `DIA: dd/mm/aaaa`.
- Prueba hecha sobre la 14268 el 27/11: la lectura por geometría actual, pidiendo las columnas `acceso` e
  `inicio`, obtiene las diez filas de su tabla con una hora por celda. Las ocho horas que la FAM publica en
  el índice coinciden con el inicio (cinco) o con el acceso (tres) del PDF.
- Cada extracción parte de cero; la única memoria entre ejecuciones es lo guardado en `web/`.
- `contenido_aviso` ya incluye la fecha y las horas, así que corregirlas reenvía el aviso sin más.

## Goals / Non-Goals

**Goals:**
- Que la fecha y las horas corregidas se apliquen en un único punto, sobre la jornada completa y antes de
  que la usen la web, el fichero compartible, los avisos y la retención.
- Que un fallo pasajero del PDF no devuelva una jornada a una fecha equivocada.

**Non-Goals:**
- Jornadas de varios días: no se ha visto ninguna convocatoria así, y se dejan con las fechas de la FAM.
- Sacar la fecha de otra parte del PDF (cabecera de las páginas de horario) o del nombre del fichero.
- Cambiar las reglas de la tabla de cuatro horas, la regla de retención o el aviso al servicio técnico.
- Conservar entre ejecuciones las horas leídas de la convocatoria.

## Decisions

### 1. La fecha se lee aparte de la tabla
Una función pura nueva en `fam/horarios.py`, `leer_fecha(bytes) -> "dd/mm/aaaa" | None`, busca en el texto
de la primera página la línea `DÍA:`/`DIA:` y devuelve la fecha solo si hay exactamente una y es válida.
Se llama con los mismos bytes que `leer_pdf` y su resultado no depende de que la tabla se entienda, ni al
revés. Alternativa descartada: que `leer_pdf` devuelva también la fecha; la perdería en las plantillas
desconocidas.

### 2. Aplicación en `extraer_jornada`
Con fecha de la convocatoria, se escribe en `jornada["fecha"]` y en la `fecha` de todas las pruebas y
grupos, y la jornada se marca con `fecha_convocatoria`. Si difiere de la del índice, se avisa con las dos.
Aplicar a todos también corrige una prueba suelta con la fecha mal puesta.

### 3. La memoria es el JSON publicado
`datos_publicos` escribe `"fecha_convocatoria": true` cuando la fecha procede de la convocatoria. La línea
de órdenes lee `web/jornadas/<id>.json` antes de extraer y, si lleva esa marca, pasa su fecha como
`fecha_conocida`, que se usa cuando `leer_fecha` no devuelve nada (PDF sin enlace, descarga fallida o sin
línea del día). En el portátil ese fichero llega de `main`, así que la memoria sobrevive a la actualización
del clon. Una jornada sin ningún atleta del club no se guarda y por tanto no recuerda nada, lo que es
indiferente. Alternativa descartada: un registro local aparte, que sería otro estado que sincronizar.

### 4. Tipo de tabla detectado por sus columnas
En `leer_pdf`, cada tabla es de cuatro horas (como hoy) o, si tiene `acceso` e `inicio` y ninguna de
`calentamiento`, `camara` o `pista`, de dos. Sus filas llevan solo sus campos de hora. Cualquier otra
combinación sigue lanzando `PlantillaDesconocida`; una tabla de cuatro a la que le falta una columna no
debe degradarse a dos.

### 5. En las tablas de dos horas manda la convocatoria
`asignar` empareja por la misma clave (prueba, grupo) y acepta la fila si cada hora tiene un solo valor y
`acceso ≤ inicio`; no compara con la FAM. Entonces `grupo["horario"] = {"acceso": …}` y `grupo["hora"]`
pasa a ser el inicio del PDF. La hora de la prueba pasa a ser el menor inicio válido de sus filas del PDF
(de cualquier club); si no tiene filas, no se toca. El informe añade los cambios (`antes`, `despues`,
`propio`).

*Alternativa descartada:* exigir que la hora de la FAM coincida con el acceso o el inicio. Protegería de
errores de lectura, pero impediría que una convocatoria corregida prevalezca, que es lo pedido.

### 6. Un horario tiene dos formas
`horario` es `{calentamiento, camara, pista}` o `{acceso}`. `horario_publico`, `contenido_aviso`,
`horas_horario` (correo y PDF) y `horasDe` (web) distinguen la forma por sus claves y muestran siempre el
inicio al final. El contenido de las jornadas de cuatro horas no cambia, así que no provoca reenvíos.

## Risks / Trade-offs

- **Un error de lectura en una tabla de dos horas sustituye una hora correcta** → solo se aceptan celdas con
  un valor y en orden, y cada sustitución sale en la ejecución, destacada si es del club propio.
- **Una fecha mal escrita en la convocatoria se propaga**, incluida la retención, que podría retirar
  jornadas pendientes → la ejecución avisa de toda discrepancia con las páginas de la FAM.
- **Si el PDF falla tras haber corregido horas**, la fecha se conserva pero las horas vuelven a las de la
  FAM, con el aviso «Error conectando con la Federación…» y reenvío del correo → es el comportamiento
  actual ante un PDF ilegible y el aviso ya pide verificación manual.
- **Variantes no vistas de la línea del día** (varios días, fecha en letra) → no se usa nada y quedan las
  fechas de la FAM, como hoy.

## Migration Plan

1. Implementar, pasar los tests y subir a `main`; el clon del portátil lo recoge en el siguiente
   lanzamiento.
2. Lanzar la 14268 con «Simular avisos» y revisar la salida (fecha 28/11 y horas sustituidas). Ya publica
   la web.
3. Volver a lanzarla sin casillas para enviar el aviso corregido.

*Reversión:* revertir el commit y relanzar la jornada. La marca `fecha_convocatoria` que quede en un JSON
se ignora con el código anterior.
