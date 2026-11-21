# Design

## Context

Proyecto nuevo, sin código. Ver proposal.md para la motivación y las specs para los requisitos.

Restricciones que condicionan el diseño:

- **La web de la FAM no envía cabeceras CORS.** Un navegador no puede leerla desde otra web, así que la lectura debe hacerse fuera del navegador.
- **Las páginas comparten una plantilla HTML** (`<!-- fam-template-version: 2 -->`). El índice tiene una tabla `#eventsTable` (Inicio | Prueba | Estado) que enlaza a `eventNN.html`. Cada prueba tiene una fila de cabecera por grupo ("Grupo A" + "dd/mm/aaaa - hh:mm") seguida de una tabla con las columnas Calle | Orden | Dorsal | Atleta (+ licencia en `<small>`) | Categoría (+ fecha de nacimiento en `<small>`) | Club | MI | Resultado | Puesto | intentos. La lista de salida y los resultados usan **la misma plantilla**: al terminar, se rellenan Resultado, Puesto e intentos, y el estado pasa a "Finalizado".
- **Bloqueos de IP en España durante los partidos de LaLiga.** Afectan a Cloudflare, y de forma intermitente también a otros CDN, y suelen coincidir con fines de semana, igual que las jornadas. La propia web de la FAM está detrás de Cloudflare.
- **Coste cero y la arquitectura más simple posible.** No hay servidor ni base de datos.
- **Datos de menores:** solo se publica lo que la FAM ya publica por jornada.

## Goals / Non-Goals

**Goals:**
- Una sola herramienta de lectura que sirva tanto para la lista de salida como para los resultados.
- Publicar sin intervención manual tras lanzar la extracción.
- Que la web sea consultable el día de la jornada aunque haya bloqueos de red.

**Non-Goals:**
- Extracción automática programada o seguimiento en directo durante la jornada: se lanza a mano.
- Control de acceso a la web: es pública con una URL no anunciada.
- Interfaz web para el historial: se consulta en el repo o en Excel.
- Pruebas combinadas y relevos con detalle por relevista: se leen si encajan en la plantilla general y, si no, se omiten y se informa de ello.

## Decisions

### 1. Arquitectura: script + ficheros en git + web estática

```
 PC con conexión normal: python -m fam <url> --publicar
   -> extrae, comprueba privacidad de web/, commit único -> push
            |
            v
 GitHub (repo privado)        Actions "Tests" en cada push
 +-------------------------------------------------------------+
 | fam/          lector + generador (Python)                    |
 | web/          <- carpeta publicada por Netlify               |
 |   index.html, app.js, style.css, sw.js, manifest.json        |
 |   jornadas/index.json        (lista de jornadas)             |
 |   jornadas/<id>.json         (datos públicos de la jornada)  |
 |   descargas/<id>.html        (fichero único compartible)     |
 | historial/resultados.csv     <- NO publicado                 |
 | club.json                    (nombres del club propio)       |
 +-------------------------------------------------------------+
            | push
            v
 Netlify: repo conectado, sin comando de build, publish dir = web/
```

- **Alternativas descartadas:**
  - Una web que lea la FAM directamente: no es posible por CORS.
  - Un servidor o función con proxy: añade una pieza que mantener y queda expuesta a los mismos bloqueos.
  - Cloudflare Pages + Access: sufre los bloqueos de LaLiga.
  - GitHub Pages: obliga a que el repo sea público, y el historial debe ser privado.
- **Git como almacén:** los datos son pequeños (decenas de KB por jornada), quedan versionados y son gratis. Para publicar basta un comando en el ordenador de casa.
- **La privacidad del historial depende de una sola regla:** Netlify publica únicamente `web/` y el historial vive fuera de esa carpeta.

### 2. Lector en Python con requests + BeautifulSoup

- Se identifican las columnas **por el texto de la cabecera** y no por su posición. Así una misma lógica cubre "Calle" y "Orden", y aguanta columnas añadidas o quitadas.
- Nombre y licencia, y categoría y fecha de nacimiento, se separan usando el `<small>` de cada celda.
- Si `fam-template-version` es distinta de 2, se emite un aviso visible en la salida del comando, pero se intenta leer igualmente.
- Los caracteres rotos se reparan al leer, antes de normalizar o guardar nada, para que la web, el buscador y el `id_atleta` del historial usen el nombre ya corregido. La única regla es `��` entre dos vocales → "ñ" (p. ej. "Carre��o", "Mu��oz", "Pe��a"). No se adivina más, porque una vocal acentuada rota ("Mar��a" → "María") no se puede distinguir con seguridad de otros caracteres.
- Las peticiones van una a una, con una pequeña pausa y un User-Agent genérico, para no saturar la web de la FAM.
- Cada prueba se procesa por separado. Un fallo en una se registra y no detiene las demás (spec: tolerancia a pruebas no reconocidas).
- *Alternativa:* solo la biblioteca estándar (`html.parser`). Se descarta porque da un código más frágil y menos legible a cambio de ahorrar dos dependencias.

### 3. Modelo de datos público (`jornadas/<id>.json`)

```
{ id, nombre, lugar, fecha, extraido_en,
  pruebas: [ { evento, descripcion, hora, estado,
               grupos: [ { nombre, fecha, hora,
                           atletas: [ { orden, calle, dorsal, nombre, categoria,
                                        nacimiento, club, mi, resultado, puesto,
                                        intentos[] } ] } ] } ],
  omitidas: [ { evento, motivo } ] }
```

- La licencia se descarta al leer y no se escribe en ningún fichero publicado.
- La búsqueda y el filtrado por club se hacen en el navegador, porque una jornada tiene a lo sumo unos pocos cientos de atletas.

### 4. Web: HTML + JavaScript sin framework ni compilación

- Una sola página con un selector de jornada, un selector de club, un buscador y dos vistas (por hora y por atleta). Para comparar nombres se quitan acentos y mayúsculas (`normalize('NFD')` y eliminación de diacríticos).
- **Tema visual:** tonos rojos tomados de la web de la FAM (rojo `#F52F39` en la cabecera, `#DB202A` como acento y grises neutros), con modo oscuro, tipografía condensada para horas y dorsales, y el dorsal dibujado como un dorsal de competición. No se usa el logotipo de la FAM y un pie indica que es una web no oficial. El prototipo publicado sirve de referencia visual.
- **Sin club preseleccionado:** la web la puede usar más de un club, así que no trae ninguno por defecto. El club se resuelve en este orden: el indicado en el enlace (`#club=...`), el último elegido en ese dispositivo (`localStorage`) y, si ninguno participa en la jornada abierta, ninguno. Entonces el selector muestra "Elige un club…" y la lista, un mensaje que invita a elegir club o buscar. Se elimina la `<meta name="club">` de `index.html` y el recurso de elegir el primer club alfabético. Los ficheros de `descargas/` incrustan la misma página, así que se regeneran. `club.json` solo lo usa el historial y no interviene en la web.
- **"Mejora MI":** la comparación entre resultado y MI convierte los tiempos `m:ss.cc` a segundos. Una prueba es carrera si su descripción empieza por una distancia en metros (`500m …`) o es de vallas o marcha; en ese caso es mejor el valor menor, y en los concursos el mayor.
- **Sin conexión:** un service worker usa la caché como prioridad para la estructura de la web (HTML/JS/CSS) y la red como prioridad, con la caché de respaldo, para los JSON de jornadas. Si hay red, se muestran datos frescos; si no, los últimos guardados. Un `manifest.json` permite "añadir a pantalla de inicio".
- **Fichero único** (`descargas/<id>.html`): lo genera Python incrustando `style.css`, `app.js` y el JSON de la jornada en un solo HTML. Es **el mismo código** que la web, así que no hay dos interfaces que mantener. En modo fichero, `app.js` detecta los datos incrustados y no intenta descargar nada. La web enlaza a este fichero desde cada jornada.

### 5. Historial: un único CSV

- `historial/resultados.csv` lleva separador `;` y codificación UTF-8 con BOM para que Excel en español lo abra con acentos y columnas correctas.
- **Identificador del atleta:** `id_atleta` = nombre normalizado + `|` + fecha de nacimiento. La licencia y el dorsal se guardan como dato de cada fila, nunca como clave. El dorsal es fijo dentro de una temporada.
- **Clave de fila:** (jornada, evento, id_atleta). Al repetir una jornada, primero se eliminan sus filas y luego se escriben las nuevas.
- **Temporada:** se calcula a partir de la fecha de la jornada; la temporada coincide con el año natural (empieza el 1 de enero; p. ej. 22/11/2026 → temporada "2026").
- Solo se registran los atletas cuyo club coincide, tras normalizar, con alguno de los nombres de `club.json`, y solo las pruebas que tengan resultado.
- *Alternativa:* un JSON por atleta. Se descarta porque es más difícil de abrir en Excel y no aporta nada para el uso previsto.

### 6. Ejecución en local y publicación (revisado tras la primera prueba)

- **La extracción no puede correr en GitHub Actions:** la web de la FAM (detrás de Cloudflare) responde 403 a las peticiones desde los servidores de GitHub; desde una conexión doméstica funciona. No se intenta esquivar el bloqueo.
- Se lanza en local con `python -m fam <url> --publicar`. La URL se valida contra el patrón `resultadosDirecto/<id>/index.html`.
- Con `--publicar` se comprueba que `web/` no contiene licencias ni historial y se hace **un solo commit por ejecución**, con mensaje `Jornada <id>: <nombre> (<estado>)`, solo si hay cambios, y `git push`. Así hay un solo despliegue en Netlify por ejecución.
- GitHub Actions queda como workflow **Tests** en cada push (tests + comprobación de privacidad de `web/`), con permiso de solo lectura.
- *Alternativas para más adelante:* runner propio de GitHub en un equipo de casa (permite lanzar desde el móvil, pero ese equipo debe estar encendido) o Termux en Android.

### 7. Pruebas

- Se usa pytest con HTML de ejemplo guardado: el índice y una prueba con lista de salida de la jornada 14036, y el índice y una prueba finalizada de la 14035. Así se valida el lector sin depender de la red.

## Risks / Trade-offs

- **La FAM cambia la plantilla** → el lector falla. *Mitigación:* aviso por `fam-template-version`, detección de columnas por cabecera, pruebas con ejemplos reales y omisión controlada de pruebas.
- **Bloqueos de LaLiga en Netlify** → web inaccesible a ratos el día de la jornada. *Mitigación:* funcionamiento sin conexión y fichero único por WhatsApp. La extracción se lanza normalmente la víspera y al terminar, fuera de las horas de partido.
- **Límites del plan gratuito de Netlify** (con los planes por créditos, unos ~20 despliegues de producción al mes) → *Mitigación:* un solo commit por ejecución, normalmente dos ejecuciones por jornada. Si se quedara corto, se pueden desactivar los despliegues automáticos para los cambios que no toquen `web/`.
- **Web pública con datos de menores** → solo contiene lo que la FAM ya publica, sin licencias ni historial. *Contrapartida asumida:* cualquiera que tenga la URL puede verla.
- **Homónimos con la misma fecha de nacimiento en el historial** → es extremadamente improbable dentro de un mismo club, así que se acepta.
- **Variantes no previstas del nombre del club** → un atleta del club no entra en el historial. *Mitigación:* `club.json` admite varios nombres, y el log de la ejecución lista los clubes de la jornada que se parecen al configurado.

## Migration Plan

No aplica, porque es un proyecto nuevo. Puesta en marcha:
1. Crear el repo privado en GitHub y subir el código.
2. Conectar Netlify al repo con `web/` como carpeta publicada y sin comando de build.
3. Rellenar `club.json` con "Atletismo Moralzarzal" (nombre con el que figura en la FAM, comprobado en la jornada 14035).
4. Lanzar `python -m fam <url> --publicar` con una jornada real y comprobar la web.

