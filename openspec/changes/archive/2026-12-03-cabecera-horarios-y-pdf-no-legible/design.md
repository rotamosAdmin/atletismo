# Design

## Context

Ver `proposal.md` (Why) y las specs del cambio. Lo que condiciona el diseño:

- La tabla del PDF se lee por geometría. Primero se buscan las cabeceras: cada palabra «Prueba» con un
  «Inicio» a menos de 3 pt de altura. Después, en la franja de la cabecera (de 27 pt por encima a 14 pt por
  debajo de «Prueba»), se asigna un rol a cada columna por su etiqueta.
- Las celdas de la cabecera centran su texto en vertical. Una etiqueta de una palabra («Prueba», «Serie»)
  queda siempre en el centro; una de dos líneas («Inicio / prueba») sube media línea. En las convocatorias de
  14038, 14042 y 14058, «Serie» está siempre en la misma línea que «Prueba».
- Con el ancla relajada (prueba en memoria), el resto del lector ya entiende la convocatoria de 14058: las
  etiquetas nuevas reciben los roles correctos y salen sus 44 filas.
- La extracción distingue los tipos de error `enlace`, `descarga`, `pdf` y `plantilla`, además de
  `no_publicado` (sin enlace). Hoy, un enlace que responde 200 con algo que no es un PDF acaba como `pdf`. A la web y a los avisos solo llega `error` (u `ok`), un único sitio en
  `fam/salida.py` decide lo publicado, y la retención de lecturas dudosas compara ese `error`.
- El texto del aviso va dentro del contenido del aviso, así que cambiar el texto cambia la huella y reenvía
  solo los avisos afectados. La misma frase está en `fam/avisos.py` y `web/app.js`, y `tests/web.test.js`
  comprueba que coincidan.

## Goals / Non-Goals

**Goals:**
- Reconocer la cabecera de una tabla sin depender del número de líneas de sus etiquetas.
- Que el mensaje distinga los tres casos (PDF no accesible, formato de documento no reconocido, formato del
  PDF no reconocido) en la web, el correo, el PDF del aviso y el correo técnico, con una sola regla de
  clasificación.

**Non-Goals:**
- Adivinar columnas nuevas o renombradas más allá de los roles que ya se reconocen.
- Publicar el tipo o el detalle técnico del error.
- Cambiar la marca por grupo «Horarios específicos no disponibles».

## Decisions

### 1. La cabecera se ancla en «Prueba» y «Serie» o «Grupo»
Una cabecera es una palabra «Prueba» con «Serie» o «Grupo» en la misma línea (menos de 3 pt de diferencia) a
su derecha. «Inicio» deja de buscarse ahí y se sigue exigiendo como columna después, como ya ocurre con las
de prueba y serie, así que una tabla sin «Inicio» sigue siendo una plantilla no reconocida.

*Alternativa descartada:* buscar «Inicio» en toda la franja de la cabecera (−27/+14 pt). Arregla 14058, pero
sigue dependiendo de una etiqueta que puede ocupar varias líneas o cambiar de redacción («Hora inicio»).

*Por qué es seguro:* las palabras se comparan en mayúscula inicial y exactas, así que el «prueba» de «Inicio
prueba» no cuenta como cabecera. Una fila de datos podría llevar ambas palabras sueltas (una prueba llamada
«Prueba …» en un «Grupo Z»), así que una línea con alguna hora nunca es cabecera: las filas de datos llevan
sus horas a la altura del grupo y las cabeceras no tienen ninguna.

### 2. Un tipo de error nuevo para lo que no es un PDF
Tras una descarga correcta (respuesta 2xx), si lo descargado no empieza por `%PDF-` en sus primeros 1024
bytes (lo que permite el formato), la extracción devuelve el tipo `formato`, con un detalle para el
servicio técnico que dice qué parece (por ejemplo, «la respuesta no es un PDF: parece una página HTML»).
Un fichero que empieza como PDF pero no se abre sigue siendo `pdf`.

Los errores HTTP (404, 403 de bloqueo, 5xx), los tiempos agotados y el exceso de tamaño siguen siendo
`descarga`: el enlace no da el documento, sea cual sea el motivo.

### 3. Lo publicado indica el caso, no el tipo
Junto a `horarios: "error"` se publica `horarios_error`, calculado en el mismo sitio que `horarios`:

```
 sin enlace / enlace / descarga  --> pdf_no_accesible
 formato                         --> documento_no_reconocido
 pdf / plantilla                 --> pdf_no_reconocido
```

Se mantiene `horarios: "error"` para que la retención de lecturas dudosas y la lógica de la web no cambien.

*Alternativa descartada:* estados publicados nuevos en `horarios`. Habría que enseñarlos a la retención, a
la web y a los datos ya guardados, y no aportan nada frente al campo adicional.

### 4. Un texto por caso, decidido en un único sitio por lenguaje
En Python, el texto del aviso sale de una función que recibe el caso publicado. Se usa en el contenido
del aviso (y de ahí en el correo y en el PDF) y en el correo técnico. En la web, las tres frases y la
misma regla; si los datos no traen `horarios_error` (publicados antes del cambio o en caché), se muestra
«PDF no accesible», que es lo que decían hasta ahora. El test de la web comprueba que las tres frases
coinciden con las de Python.

### 5. Reenvío solo donde cambia el texto
No hace falta nada específico: el texto forma parte del contenido del aviso. Las jornadas con error de
descarga o sin enlace mantienen el texto y no reenvían; las que tengan un error de formato reciben un
aviso nuevo con su texto.

## Risks / Trade-offs

- **[Una convocatoria con la columna de grupo con otro título («Grupo/Serie», «Turno»)]** → no se reconocería
  ninguna cabecera, el aviso diría «formato del PDF no reconocido» y el servicio técnico recibiría el correo,
  como ahora.
- **[Un bloqueo de la FAM servido como página HTML con respuesta 200, o un enlace muerto que redirige a la
  portada]** → diría «formato de documento no reconocido» en lugar de «no accesible». Las familias verifican
  a mano igual, y el correo técnico lleva el detalle de lo recibido para distinguirlo. Hasta ahora la FAM
  bloquea con 403.
- **[Los mensajes nuevos son más largos que «PDF no accesible»]** → la marca del PDF ya admite varias líneas;
  se comprueba con el test de márgenes.
- **[Ficheros compartibles ya generados con el texto anterior]** → se regeneran al volver a publicar.

## Migration Plan

1. Subir a `main` y actualizar el publicador local; la siguiente pasada vuelve a leer 14058 con horarios y los
   clubes reciben el aviso completo (escenario «El PDF se recupera tras un error»).
2. Comprobar en la web y en un correo real de 14058 que salen los horarios.
3. Vuelta atrás: revertir el commit. Los datos con `horarios_error` siguen siendo válidos para la web
   anterior, que lo ignora.
