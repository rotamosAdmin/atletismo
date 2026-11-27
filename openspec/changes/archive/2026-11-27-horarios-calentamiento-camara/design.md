# Design

## Context

Ver `proposal.md` (Why) y las specs del cambio. Lo que condiciona el diseño:

- El modelo ya es `jornada → pruebas → grupos[nombre, fecha, hora, atletas]`. Los horarios son **por
  grupo**, no por atleta: la web, el correo y el PDF los muestran junto a cada atleta del grupo.
- Todo sale de una única jornada en memoria: `datos_publicos` (web y fichero compartible) y
  `contenido_aviso` (PDF, correo HTML y texto, y huella anti-reenvío). Si el horario entra en esa
  jornada, llega a los cuatro sitios sin duplicar lógica.
- La FAM da 403 a los runners de GitHub: la extracción, también la del PDF, corre en el portátil.
  El PDF está en el mismo servidor, así que no cambia el modelo de ejecución.
- Medido sobre cuatro jornadas reales (14042, 14038, 14043 y 14268): la plantilla de cuatro columnas
  casa con la FAM en 33/33, ~113/115 y ~63/64 grupos con un prototipo sencillo, y hay tres trampas:
  celdas combinadas (una fila de horas sirve a varias pruebas), tablas que continúan en la página
  siguiente sin repetir cabecera, y celdas con valores contradictorios. La plantilla de Matinot
  (14268) tiene otras columnas y, además, su «Acceso» es la hora que la FAM publica como inicio.
- Ni `consulta-jornada` ni `aviso-por-email` pueden mostrar un dato dudoso: una cámara de llamadas
  equivocada puede costar una descalificación.

## Goals / Non-Goals

**Goals:**
- Asignar a cada grupo sus horarios solo cuando se pueda garantizar que son suyos.
- Que un fallo o una rareza del PDF nunca impida publicar ni enviar el aviso, y que siempre se note.
- Un único punto donde se decide qué horarios tiene cada grupo.

**Non-Goals:**
- Interpretar otras plantillas de PDF (Matinot) ni las notas, fosos o zonas de la tabla.
- Guardar el PDF o los horarios entre ejecuciones: el enlace persiste en el índice, incluso en
  jornadas finalizadas, y cada ejecución vuelve a leerlo.
- Reconstruir el PDF dudoso «lo más probable»: sin horarios es mejor que adivinar.
- Avisar al servicio técnico por grupos sueltos sin identificar (una celda ambigua, un inicio que no
  coincide): suele ser un error del organizador, no un cambio de la integración, y ya queda a la vista
  en la salida de la ejecución y en las marcas. El aviso técnico es solo para el PDF ilegible entero.

## Decisions

### 1. Lectura por geometría con `pdfplumber` (frente a texto plano o `pdftotext -layout`)
La tabla es una rejilla dibujada con líneas. Las columnas de hora y de serie llevan una línea por
**celda combinada**; la columna de prueba, una por prueba. Así, cada juego de horas se asocia a las
pruebas cuya celda cae dentro de su tramo vertical. El texto plano falla de verdad: en el peso de la
jornada 14042 el reparto por proximidad empata (una prueba equidista de dos juegos de horas).
`pdfplumber` ya expone líneas y palabras con coordenadas; no hace falta OCR ni modelos.
Alternativas descartadas: `pypdf` (sin geometría de líneas) y copiar a mano los horarios.

- Las columnas se identifican por el texto de su cabecera («Zona de Calentamiento», «Cámara de
  Llamadas», «Acceso a Pista», «Inicio», «Prueba», «Serie»), no por posición fija.
- En una página sin cabecera se heredan las columnas de la última cabecera vista.
- No se busca por número de página: el reglamento puede ocupar una o más páginas.

### 2. Un módulo nuevo `fam/horarios.py`, dos funciones puras
- `leer_pdf(bytes) -> filas`: cada fila `{prueba, grupo, calentamiento, camara, pista, inicio}` con
  las horas como listas (para detectar celdas con más de un valor). Lanza `PlantillaDesconocida` si
  no hay las cuatro columnas de hora.
- `asignar(jornada, filas) -> informe`: cruza con los grupos de la jornada y escribe
  `grupo["horario"] = {calentamiento, camara, pista}` solo en los aceptados.

Puras y sin red, para probarlas con PDFs de ejemplo. `lector.extraer_jornada` las orquesta y no sabe
nada de coordenadas.

### 3. Clave de unión y reglas de aceptación
Clave: `(descripción normalizada, nombre del grupo normalizado)`, sin acentos ni mayúsculas ni
espacios repetidos. Se acepta una fila si: (a) cada celda de hora tiene **exactamente un** valor, (b)
`inicio` es igual a la hora del grupo y (c) calentamiento ≤ cámara ≤ pista ≤ inicio. Si falla algo,
el grupo queda sin `horario` y se anota el motivo.
La hora de inicio **no se copia**: sigue siendo `grupo.hora`, la de la FAM.
Con la plantilla de Matinot, la comprobación (b) falla sola para los grupos cuyo «Acceso» no
coincide, pero además se rechaza antes por plantilla (no hay cuatro columnas de hora).

### 4. Estado del PDF: tres casos, no dos
`jornada["horarios"] = {"estado": "ok" | "error" | "no_publicado", ...}` más el informe (identificados,
total, `sin_identificar[]` con motivo y si es del club propio).
- `no_publicado`: el índice no enlaza ningún PDF. Sin marcas ni aviso: la FAM aún no lo ha subido.
- `error`: descarga fallida, formato ilegible o plantilla desconocida.
- `ok`: se ha leído; los grupos sin identificar llevan marca individual.

Al público solo sale lo necesario: `horarios: "ok" | "error"` en el JSON de la jornada (sin clave si no
hay PDF publicado) y, en cada grupo identificado, su `horario`; nunca el informe ni los motivos. La
clave `"ok"` hace falta con alcance «solo mi club»: si todos los grupos del club se quedan sin horarios,
la web no vería ningún `horario` y no podría saber que el PDF se leyó, y no mostraría la marca de
«no disponibles».
Se ha descartado tratar «sin enlace» como error: no hay nada que verificar y avisaría en falso.

### 4 bis. Descarga
`Descargador` gana una variante que devuelve bytes, con la misma pausa y el mismo User-Agent. La URL
se construye con `urljoin` y solo se acepta si es `http(s)` y del mismo sitio que el índice
(`atletismomadrid.com`); tamaño máximo de 10 MB. `extraer_jornada` recibe `obtener_bytes` como
segundo parámetro inyectable, para los tests.
Una excepción de la librería de PDF sobre un fichero corrupto cuenta como PDF ilegible (`error`); la
falta de la propia librería **no**, y se muestra tal cual para no culpar a la Federación de un problema
local.

### 5. El cruce ocurre antes de filtrar por club
`asignar` trabaja sobre la jornada completa. `filtrar_por_club` y `datos_publicos` solo copian el
campo `horario` de cada grupo que conservan (se añade a los campos públicos). Con alcance «solo mi
club» no aparece en los datos publicados ningún atleta de otro club; los nombres de prueba y grupo no
son datos personales. El informe de la ejecución sí destaca los grupos del club propio usando la
misma comprobación (`club.es_propio`) que ya existe.

### 6. Avisos a clubes: la huella decide, sin reglas especiales
`contenido_aviso` añade a cada entrada el `horario` del grupo y, a nivel de aviso, `horarios_error`.
Como `resumen()` ya es el hash de ese contenido, cualquier cambio de horarios, y también pasar a llevar
o a dejar de llevar el error, cambia la huella y el aviso se reenvía solo, sin lógica nueva ni cambios
en el registro. Se descartó la regla «no reenviar un aviso sin horarios si ya se envió con ellos»: un
club que dependía de los horarios debe saber que ya no son fiables, y el coste de un correo de más es
bajo frente al de un horario mal entendido.

### 6 bis. Aviso al servicio técnico
Cuando `jornada["horarios"]["estado"]` es `error`, tras publicar se envía **un correo a las
direcciones de `soporte` de `correo.json`**. Va en `correo.json` y no en `avisos.json` porque este se
versiona y aquel no (ya está en `.gitignore` y la comprobación de privacidad lo rechaza en `web/`).
`soporte` es opcional (lista de textos): `cargar_config` no lo exige para el resto del correo.
- **Contenido**: id y nombre de la jornada, URL del índice, URL del PDF, tipo y mensaje del error y la
  indicación de verificar si ha cambiado la integración con la FAM. Nunca datos de atletas ni clubes.
- **Una vez por jornada y error**: el registro guarda `"<jornada>|soporte": huella del error`
  (tipo y URL del PDF, no el mensaje con la hora). Se omite si coincide; si el error cambia, se envía.
- **Cuándo**: en cualquier estado de la jornada y aunque no haya clubes suscritos (el fallo importa
  también durante la competición, cuando la web se queda sin horarios). Con `--simular-avisos` o
  `--sin-avisos` no se envía y se muestra que se avisaría, igual que con los clubes.
- **Fallos**: si `soporte` falta o el envío falla, se informa y la publicación y los avisos a los
  clubes siguen; no se registra como enviado, para reintentarlo en la siguiente ejecución.
- **Orden**: va después de publicar y después de los avisos a los clubes, como el resto de correos.
Se descartó avisar por consola solamente: nadie mira la consola de una publicación lanzada desde el
móvil con el workflow.

### 6 ter. Credenciales nunca visibles
Ningún camino de código imprime la configuración del correo. `cargar_config` solo nombra campos, no
valores, y los fallos de envío se muestran como `tipo de excepción: mensaje` sin volcar el diccionario
de configuración. El invariante se prueba con una contraseña centinela que no debe aparecer en la
salida capturada de ningún camino (configuración incompleta, JSON inválido, autenticación rechazada,
simulación y envío normal). Esto cubre al propio programa; quien trabaje en el repositorio (personas
o agentes) tampoco debe mostrar `correo.json`: se comprueba su estructura sin imprimir valores.

### 7. Presentación coherente en web, correo y PDF
Una sola idea visual: la **tira** de cuatro horas (Calentamiento, Cámara, Pista, Inicio) con el inicio
resaltado, y una **marca ámbar** para lo no disponible, con un círculo con «!» y el texto.
- **Web**: `.sched` (rejilla de cuatro columnas, 2×2 por debajo de 340 px), `.nodisp` y `.banner`,
  con las variables de color existentes (`--warn`, `--warn-soft`, `--accent`) y, por tanto, también
  en modo oscuro. En la vista por hora, bajo la cabecera del grupo; en la vista por atleta, bajo cada
  prueba. La lógica de «qué se muestra» es una función pura en `app.js`, probada con Node.
- **Correo HTML**: solo estilos en línea y sin imágenes (regla actual); el símbolo es texto.
  En texto plano, una línea `Calentamiento 15:24 - Cámara 15:54 - Pista 15:59 - Inicio 16:04`.
- **PDF (fpdf2)**: una línea bajo el grupo; las marcas, recuadro gris con borde y «(!)» en negrita
  para que se distingan impresas en blanco y negro. `_alto_bloque` cuenta la línea extra para que una
  prueba no se parta entre páginas. Los textos caben en Latin-1.
- Con `horarios_error` no se pone la marca en cada grupo, solo el aviso general.

### 8. Pruebas con PDFs reales y casos sintéticos
Fixtures: los PDFs reales de 14042 y 14038 (≈360 KB cada uno, sin datos personales), porque el
riesgo está en la geometría real, y PDFs sintéticos pequeños generados con `fpdf2` para los casos que
no cubren (plantilla de dos columnas, celda ambigua forzada, horas fuera de orden). Un fichero que no
es un PDF cubre el caso «ilegible».

## Risks / Trade-offs

- [La FAM cambia la plantilla del PDF] → cae en `error` y todo muestra el aviso de verificación manual,
  sin publicar horarios equivocados. El coste es que los horarios desaparecen hasta que se actualice el
  lector; se nota enseguida porque el aviso sale en la web y en el correo.
- [El aviso «Error conectando con la Federación» es inexacto cuando la causa es la plantilla] → es el
  texto elegido; se prefiere un aviso corto y accionable (verificar a mano) a uno técnico.
- [Una fila casa con el grupo equivocado] → la validación del inicio y del orden lo hace muy improbable;
  quedan fuera de control los casos en que dos pruebas distintas coinciden en descripción y grupo, que
  la FAM no permite.
- [Dependencia nueva `pdfplumber`] → la instalan ya `tests.yml` y `publicar.yml`
  (`pip install -r requirements.txt`). Añade peso al entorno; se importa solo al leer un PDF.
- [Un fallo puntual de red envía a los clubes un segundo aviso, sin horarios, tras el bueno] → es la
  decisión tomada: el aviso lo dice con claridad («verificación manual») y el servicio técnico recibe
  otro correo para comprobarlo. Si resultara molesto, se puede añadir después una regla de no
  degradar sin cambiar el resto.
- [Los avisos técnicos se multiplican] → una vez por jornada y error; un error distinto sí avisa.
- [`correo.json` sin `soporte`] → se informa en la ejecución y todo lo demás sigue; no hay aviso técnico
  hasta configurarlo.
- [Reenvío masivo al desplegar] → la huella cambia para jornadas ya avisadas cuyo PDF tenga horarios.
  Es el comportamiento deseado, pero un `--publicar` sobre una jornada antigua reenviaría el aviso.
  Se mitiga con `--sin-avisos`, ya existente.
- [Que la FAM cambie el PDF durante el día de la competición] → la web se actualiza con la siguiente
  publicación; el correo solo se envía en «Lista de salida», así que no hay reenvíos durante la jornada.

## Migration Plan

1. Añadir `pdfplumber` a `requirements.txt` (el publicador del portátil lo instala solo en la
   siguiente ejecución del workflow) y la clave `soporte` (lista de direcciones) a `correo.json` en
   el portátil; `correo.ejemplo.json` lleva un ejemplo con una dirección ficticia.
2. Desplegar el código. Los JSON ya publicados no llevan `horario`; `app.js` tolera que falte y una
   versión antigua de `app.js` ignora los campos nuevos, así que no hay un orden obligatorio.
3. Publicar una jornada con PDF para comprobar tira, marcas y aviso. Si se ha avisado antes, usar
   `--sin-avisos` o `--simular-avisos` primero.
4. Vuelta atrás: revertir el commit. Sin `horario` todo se ve como hoy.
