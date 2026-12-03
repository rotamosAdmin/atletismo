# Planning de jornada FAM

Web para ver, desde el móvil, en qué pruebas, grupos/series y a qué hora compiten
los atletas de un club en una jornada de la Federación de Atletismo de Madrid (FAM), con su marca de
partida (MI) y, cuando la jornada termina, su resultado y puesto.

```
Móvil ─ "Publicar jornada" ─▶ GitHub ─▶ Portátil de casa (runner)    GitHub (repo privado)         Vercel
                                          python -m fam <url> --publicar ─push─▶  Actions "Tests" ─▶  publica solo web/
  fam/        lector + generador (Python)
  web/        web estática publicada  ◀── jornadas/<id>.json, descargas/<id>.html
  club.json   nombres del club propio y alcance de lo que se publica
  avisos.json clubes que reciben el aviso por correo (privado, NO se publica)
```

La extracción se lanza desde un ordenador con conexión normal (p. ej. el de casa): la web de la FAM
rechaza (error 403) las peticiones que salen de los servidores de GitHub, así que no puede hacerse en
GitHub Actions. Para lanzarla sin estar delante del ordenador, ver
[Publicar desde el móvil](#publicar-desde-el-móvil).

## Extraer una jornada en local

Requisitos: Python 3.10 o superior.

```bash
pip install -r requirements.txt
python -m fam https://www.atletismomadrid.com/images/stories/ficheros/eventos/resultadosDirecto/14036/index.html
```

La URL es la del índice de la jornada en los resultados en directo de la FAM
(`…/resultadosDirecto/<id>/index.html`). El comando:

- descarga el índice y cada prueba, una a una y con una pausa de 1 s entre peticiones (`--pausa` para cambiarla);
- escribe `web/jornadas/<id>.json` (sin licencias) y actualiza `web/jornadas/index.json`;
- genera el fichero compartible `web/descargas/<id>.html`.

Para **publicar** en la web, añade `--publicar`:

```bash
python -m fam https://www.atletismomadrid.com/images/stories/ficheros/eventos/resultadosDirecto/14036/index.html --publicar
```

Tras extraer, comprueba que `web/` no contiene licencias, hace un único commit de `web/`
(`Jornada <id>: <nombre> (<estado>)`, solo si hay cambios) y `git push`, retirando antes las
jornadas de más de una semana (ver [Retención de datos](#retención-de-datos-solo-la-última-semana)). Vercel publica
la web en un par de minutos (solo despliega si el commit cambia `web/`).

Se puede lanzar las veces que haga falta: la víspera (lista de salida) y otra vez al terminar
(resultados). Cada ejecución sustituye los datos anteriores de esa jornada.

**Relanzar sin cambios** no genera commit: si los datos publicados son los mismos que los guardados, la
jornada conserva su [hora de los datos](#hora-de-los-datos), los ficheros salen idénticos y la salida indica
`Publicar: sin cambios, no se hace commit.` Si solo ha cambiado el código de la web, se actualiza el fichero
compartible y la hora se conserva.

Si existe `avisos.json`, después de publicar se envían los avisos por correo a los clubes suscritos
(ver [Aviso por correo a los clubes](#aviso-por-correo-a-los-clubes)). Opciones:

- `--simular-avisos`: muestra a qué clubes y direcciones se enviaría, sin enviar nada ni anotar nada.
  Funciona también sin `--publicar`.
- `--sin-avisos`: publica sin enviar avisos.
- `--avisos-a-pruebas`: envía cada aviso tal cual, pero solo a la cuenta de pruebas (ver
  [Avisos a la cuenta de pruebas](#avisos-a-la-cuenta-de-pruebas)). Funciona también sin `--publicar`.

El orden es siempre **publicar primero, avisar después**, y solo si la publicación ha ido bien
(también cuenta "sin cambios"): si falla `git push`, no se envía nada. Un fallo de correo no cambia el
código de salida del comando, porque la web ya está publicada.

Al terminar muestra un resumen. Conviene revisar:

- **Pruebas omitidas**: las que no se han podido leer (estructura desconocida, error de red…). El resto de la jornada se extrae igualmente.
- **Reparado: …**: nombres con la "ñ" rota en la FAM (`Carre��o` → `Carreño`). Solo se repara ese caso.
- **AVISO: el club … se parece al configurado**: posible variante del nombre del club que habría que añadir a `club.json`.
- **AVISO: la plantilla de la FAM es la versión …**: la FAM ha cambiado su web; revisar los datos.
- **AVISO: la convocatoria indica el … y las páginas de la FAM el …**: se usa la fecha de la convocatoria
  (ver [Fecha de la jornada](#fecha-de-la-jornada)); conviene comprobar que es la buena.
- **Hora de inicio sustituida por la de la convocatoria**: grupos cuya hora publicada por la FAM se ha
  cambiado; los del club propio salen como `AVISO`.
- **AVISO: la tabla de la convocatoria no tiene las columnas de hora: …** y **Horarios incompletos**: horas
  que no se van a mostrar (ver [Horarios](#horarios-de-calentamiento-cámara-y-pista)); comprobar en el PDF
  que de verdad faltan.

Para ver la web en local:

```bash
python -m http.server 8000 --directory web
# abrir http://localhost:8000
```

Tests: `python -m pytest` (incluye los tests de la lógica de la web si está instalado Node.js).

### Hora de los datos

Es la de la última extracción que cambió los datos publicados de la jornada (no la de la última
comprobación). Se guarda en `extraido_en` (en UTC), en el JSON de la jornada y en el índice.

Se muestra como **«Datos del 26 nov, 16:45»**, en hora de Madrid (sea cual sea la zona del dispositivo), en
la cabecera de la web y del fichero compartible, en el cuerpo del correo (texto y HTML) y en la primera
página del PDF. Un cambio solo de la hora no reenvía ningún aviso. A un club cuyos atletas no se publican
(otro club con `"alcance": "club"`) le llega la hora de la extracción de la que salen sus datos. La hora del
correo puede ser anterior a la de la web si después cambia algo que el aviso no lleva (p. ej. resultados).
Para componerla en Python se necesita `tzdata` (está en `requirements.txt`).

## Retención de datos: solo la última semana

La web y el repo solo conservan las jornadas de la última semana, para no acumular datos de atletas
(muchos, menores de edad). Al publicar con `--publicar` se retiran las jornadas guardadas cuya fecha
es **7 o más días anterior** a la de la jornada publicada (su JSON, su fichero compartible y su
entrada en el índice). Un fin de semana con jornada de sábado y de domingo se conserva entero; las
jornadas más recientes que la publicada nunca se retiran. Una extracción sin `--publicar` no borra nada.
La fecha que cuenta es la de la [convocatoria](#fecha-de-la-jornada), cuando se conoce.

Como borrar ficheros no limpia los commits anteriores, `--publicar` también elimina esas jornadas de
**todo el historial de git** (con `git filter-repo`, en un clon temporal) y sube el resultado con un
`git push --force-with-lease`. Solo si el push sale bien, el repo local descarta también el historial
antiguo. Consecuencias:

- **Requisito**: `pip install git-filter-repo`. Comprueba que `git filter-repo --version` funciona (la
  carpeta de scripts de Python debe estar en el `PATH`). Si falta, `--publicar` se detiene sin
  modificar nada cuando hay jornadas que retirar.
- `--publicar` se detiene sin modificar nada si hay **cambios sin guardar fuera de `web/`** o si el
  **remoto tiene commits** que este repo no tiene (trae primero los cambios con
  `git pull --rebase origin main`).
- Si falla algo al subir (por ejemplo el remoto cambia mientras tanto), el repo conserva su historial
  anterior con el commit normal añadido y no se pierde ningún dato nuevo. Vuelve a lanzar `--publicar`:
  la limpieza del historial pendiente se reintenta aunque las jornadas ya estén retiradas.
- **Otros ordenadores** con una copia del repo quedan con el historial antiguo y podrían volver a
  subirlo: tras cada reescritura hay que volver a clonar ahí (o `git fetch && git reset --hard origin/main`).
  Si se publica desde el móvil, la reescritura ocurre en el portátil dedicado, así que **la copia de
  trabajo** queda siempre desfasada: antes de subir nada desde ella, aliníala con el remoto (ver
  [Alinear la copia de trabajo](#alinear-la-copia-de-trabajo-tras-una-limpieza-del-historial)).
- **No mantengas otras ramas ni etiquetas con datos de jornadas**: solo se reescribe `main`.
- **Vercel** conserva los despliegues anteriores, con los datos ya retirados, accesibles por su URL
  propia: bórralos en el panel del proyecto (*Deployments*) cuando se retire una jornada.
- GitHub puede seguir mostrando commits antiguos por su identificador hasta que los recolecte.

## Uso de la web

1. **Jornada**: el desplegable muestra las jornadas extraídas, la más reciente primero.
2. **Club**: elige un club (por defecto el del club propio). Se listan, ordenadas por hora, las pruebas
   en las que participa, con su grupo o serie y la hora, y solo los atletas de ese club: dorsal,
   nombre, categoría, orden o calle y MI. Si el grupo empieza a una hora distinta de la de la prueba, se
   indica «Inicio prueba general: X». La cabecera muestra la [hora de los datos](#hora-de-los-datos).
3. **Buscar atleta**: escribe parte del nombre (da igual acentos y mayúsculas, p. ej. `tono pogaze`) o el
   dorsal exacto (`144`). Busca en todos los clubes publicados (con `"alcance": "club"`, solo el propio).
4. **Por hora / Por atleta**: la vista por atleta junta todas las pruebas de cada atleta, ordenadas por hora.
5. Bajo cada grupo (y bajo cada prueba en la vista por atleta) se ven los **horarios** que dé la
   convocatoria: calentamiento, cámara, pista e inicio (ver
   [Horarios de calentamiento, cámara y pista](#horarios-de-calentamiento-cámara-y-pista)).
6. Con la jornada terminada se ven el **resultado** y el **puesto** junto a la MI. DNS, DNF, DQ y NM se
   muestran tal cual. La etiqueta **Mejora MI** indica que el resultado supera la MI (tiempo menor en
   carreras, marca mayor en concursos).

La dirección guarda la jornada, el club y la búsqueda (`#j=14036&club=…`), así que se puede compartir
un enlace ya filtrado.

**Versión al día**: con conexión se usa siempre lo publicado (web y datos). Lo guardado en el móvil solo
sirve sin conexión o, para la web, si la red tarda más de unos segundos en responder.

**Sin conexión**: después de abrir la web con conexión, el móvil guarda la web y las jornadas abiertas.
Si el día de la jornada no hay acceso (p. ej. bloqueos durante los partidos de LaLiga), la web sigue
funcionando con los últimos datos descargados y lo indica en la cabecera. En Android/iPhone se puede
"Añadir a pantalla de inicio".

**Fichero para WhatsApp**: `descargas/<id>.html` es un único fichero (`jornada-<id>.html`) con toda la
jornada. En el móvil, si el navegador permite compartir ficheros, el botón verde *Compartir por
WhatsApp* abre la hoja de compartir del dispositivo con el fichero ya adjunto: se elige WhatsApp (u otra
aplicación) y se envía sin descargarlo antes. En ordenador, o en un móvil que no permite compartir
ficheros, el botón *Descargar* baja el fichero (si compartir falla, también se descarga y la web lo
indica). Quien lo recibe lo abre en el móvil (desde WhatsApp → abrir con el navegador) y puede filtrar
por club, buscar y cambiar de vista sin conexión; en ese fichero no aparece el botón.

La web solo muestra lo que la FAM ya publica por jornada; no muestra licencias.

## Fecha de la jornada

La convocatoria (el PDF «Reglamento y horario») es la que vale. Si su primera página indica un único día
(`DÍA: dd/mm/aaaa`), esa es la fecha de la jornada, de sus pruebas y de sus grupos, aunque las páginas de
la FAM publiquen otra (la ejecución avisa cuando no coinciden). Si no lo indica, o trae más de una fecha,
valen las de las páginas.

Cuando en una ejecución la convocatoria no se puede leer (PDF sin enlace, descarga fallida o sin la línea
del día), se **conserva la fecha leída de ella anteriormente**, guardada en `web/jornadas/<id>.json`
(marca `fecha_convocatoria`), y la ejecución lo indica. Si nunca se leyó, vale la de las páginas.

## Horarios de calentamiento, cámara y pista

La FAM publica, enlazado en el índice de cada jornada como «Reglamento y horario», un PDF con las horas de
cada serie o grupo. Al extraer una jornada se descarga (una petición más, con la misma pausa) y se leen
esas horas. **Se muestran las que la convocatoria dé con claridad**; las que falten se omiten.

| Columnas de hora de la convocatoria | Qué se muestra | Hora de inicio |
|---|---|---|
| **Acceso a la zona de calentamiento**, **cámara de llamadas**, **acceso a pista** e **inicio**, o solo algunas (siempre con «Inicio») | Las que haya | La que publica la FAM en la página de la prueba |
| Solo **acceso** e **inicio** (p. ej. algunos organizadores externos) | «Acceso» como **Cámara**, e inicio | La de la convocatoria, aunque la FAM publique otra |

Cada fila del PDF se asigna a un grupo por su descripción y su nombre (`800m Femenino` + `Serie 2`):

- Una celda **vacía o con dos horas** se omite (nunca se elige entre ellas) y las demás se muestran.
- Las horas mostradas deben ir **en orden** (calentamiento ≤ cámara ≤ pista ≤ inicio).
- Con calentamiento, cámara o pista (o solo «Inicio»), el inicio del PDF debe **coincidir con el de la
  FAM**. Si el PDF no lo trae, las demás horas no pueden ser posteriores al de la FAM.
- Con **acceso e inicio**, la hora del grupo pasa a ser el inicio del PDF y la de la prueba, el primero de
  sus inicios. Si el inicio está vacío o es doble, se conserva la hora de la FAM.

Un grupo se queda **sin ningún horario**, y con la hora de la FAM, si sus horas van fuera de orden, el
inicio no coincide, no tiene fila en el PDF, tiene filas distintas o ninguna celda es legible: es
preferible no mostrar nada que una hora equivocada.

| Qué ocurre | Web | Correo y PDF del aviso |
|---|---|---|
| Grupo con alguna hora | Tira con las horas que haya, con el inicio resaltado | La misma tira bajo cada grupo |
| Grupo sin ninguna hora | «Horarios específicos no disponibles» en ese grupo | La misma marca (recuadro con «(!)», visible también impreso en blanco y negro) |
| La jornada no enlaza ningún PDF, el enlace no es válido o la descarga falla (404, bloqueo de la FAM, tiempo agotado) | «Error verificando horarios de cámara de llamada (PDF no accesible), recomendada verificación manual posterior» al inicio | El mismo aviso al principio; el resto del aviso sale igual |
| El enlace responde, pero con algo que no es un PDF (una página web, un `.php`) | «Error verificando horarios de cámara de llamada (formato de documento no reconocido), recomendada verificación manual posterior» al inicio | Ídem |
| Se descarga un PDF, pero no se abre o no tiene una tabla de horarios reconocible | «Error verificando horarios de cámara de llamada (formato del PDF no reconocido), recomendada verificación manual posterior» al inicio | Ídem |

- La ejecución resume lo leído: `Horarios: 33 de 33 grupos identificados (PDF gallur_….pdf)` y, uno a uno, los
  grupos sin horarios o con horas incompletas, con el motivo. Los del **club propio** salen como `AVISO`.
- La ejecución lista además cada grupo cuya hora de inicio se ha sustituido (la anterior y la nueva) y las
  columnas de hora que no tenga la tabla. Si la FAM cambiara el título de una columna, esa hora dejaría de
  verse y solo lo delataría este aviso.
- Una tabla se reconoce por su cabecera: «Prueba» y «Serie» o «Grupo» en la misma línea; las demás
  etiquetas pueden ocupar una o varias líneas. Una tabla sin columna «Inicio» cuenta como PDF no reconocido.
- Si el PDF falla (enlace, descarga, formato o plantilla) o la FAM no lo enlaza, la jornada **se publica
  igualmente** sin horarios y con las horas de la FAM, también las que una ejecución anterior hubiera
  sustituido (la [fecha](#fecha-de-la-jornada), en cambio, se conserva). Los datos publicados dicen cuál
  de los tres casos ha sido (`horarios_error`), sin el detalle técnico.
- Si la FAM corrige el PDF, basta con volver a lanzar la jornada: la web se actualiza y, mientras la
  jornada esté en lista de salida, el aviso se **reenvía completo** a los clubes cuyo contenido haya cambiado
  (también cuando pasa a llevar, o a dejar de llevar, el aviso de error, o cuando cambia su texto).
- Se necesita `pdfplumber` (está en `requirements.txt`).

### Aviso al servicio técnico

Si **no se puede leer el PDF entero**, se envía además un correo a las direcciones de `soporte` de
`correo.json` para que se verifique si ha cambiado la integración con la Federación (si el PDF sigue
enlazado, si ha cambiado el formato o si la FAM rechaza las peticiones). Lleva la jornada, su enlace, el
enlace del PDF y el tipo de error, y **nunca datos de atletas**.

- Se envía una vez por jornada y error (si el error cambia, se envía otro) y se anota en
  `.avisos/enviados.json`. Va después de publicar y de los avisos a los clubes, en cualquier estado de la
  jornada y aunque no haya clubes suscritos.
- Con `--simular-avisos` o `--sin-avisos` no se envía y la salida indica que se habría avisado.
- Un grupo suelto sin identificar **no** lo dispara: es el caso normal de un error del organizador y queda a
  la vista en la salida y en las marcas.
- Una jornada **sin PDF enlazado tampoco**: la web y los avisos lo indican, pero no hay nada que revisar
  mientras la FAM no lo publique (la ejecución dice `Horarios: el índice no enlaza ningún PDF`).
- Si falta `soporte`, o el envío falla, se informa y todo lo demás continúa.
- Para probarlo sin esperar a un fallo real, fuerza un error de descarga (escribe en `web/` en local, no
  publica; con `--simular-avisos` no envía nada):

  ```bash
  python -c "from fam import lector, __main__ as c; lector.Descargador.bytes = lambda s, u: (_ for _ in ()).throw(OSError('404 simulado')); c.main(['<url>', '--simular-avisos'])"
  ```

## Configuración del club (`club.json`)

```json
{
  "nombres": [
    "Atletismo Moralzarzal"
  ],
  "alcance": "club"
}
```

**`nombres`**: lista de nombres con los que el club puede figurar en la FAM; sirve para reconocer a
los atletas del club y para avisar de nombres de club parecidos. Se comparan sin distinguir
mayúsculas, acentos ni puntuación (`ATLETISMO MORALZARZAL` coincide con `Atletismo Moralzarzal`), pero
una abreviatura distinta, como `At. Moralzarzal`, hay que añadirla como otro nombre. El nombre por
defecto del selector de club de la web está en `web/index.html` (`<meta name="club" …>`).

**`alcance`**: qué atletas se publican (web, fichero compartible y repo). Tiene dos valores:

- `"club"`: solo los atletas del club propio (los de `nombres`). Los atletas de otros clubes **no se
  publican ni se guardan**: no aparecen en `web/jornadas/<id>.json` ni en `web/descargas/<id>.html`, y
  desaparecen también las pruebas y grupos en los que no queda ningún atleta del club. En la web, el
  selector de club solo contiene el club propio (que se muestra directamente) y la búsqueda por nombre
  o dorsal solo encuentra a sus atletas. El estado de la jornada («Lista de salida», «En curso»,
  «Finalizada») se sigue calculando con todas las pruebas de la jornada. Si el club no participa en la
  jornada, no se publica nada de ella y se muestra un `AVISO`. Requiere al menos un nombre en `nombres`.
- `"todos"`: los atletas de todos los clubes de la jornada.

Si no se indica `alcance`, vale `"todos"` (el comportamiento de antes). Un valor desconocido, o `"club"`
sin nombres, detiene la extracción con un error antes de leer la FAM y sin modificar ningún dato. Pasar
de `"club"` a `"todos"` y volver a extraer publica de nuevo a todos los clubes.

El alcance no afecta al [aviso por correo](#aviso-por-correo-a-los-clubes) (usa siempre la jornada
completa, que no se publica).

**Antes de publicar con `"club"`, revisa los `AVISO: el club … se parece al configurado`**: si la FAM
escribe el club de otra forma (`At. Moralzarzal`), sus atletas no coinciden y desaparecerían de la web
hasta que añadas esa forma a `nombres`. El resumen indica cuántas pruebas y atletas se han publicado
frente a los leídos (`Publicado (alcance club): 8 de 18 pruebas, 25 de 181 atletas`).

## Aviso por correo a los clubes

Cada club suscrito recibe, **antes de que empiece la jornada**, un correo con un PDF con la hora de
las pruebas en que compiten sus atletas y quiénes son. Pensado para quien no quiere abrir la web: el
cuerpo del correo repite lo mismo en texto, así que se entiende desde el móvil sin abrir el adjunto.

### `avisos.json` (clubes y direcciones)

En la raíz del repo, junto a `club.json`. Va versionado en el repo **privado** (contiene direcciones de
terceros) y nunca debe estar en `web/`: si aparece allí, `--publicar` se detiene.
Hay un ejemplo en `avisos.ejemplo.json`:

```json
[
  {
    "nombres": ["Atletismo Moralzarzal", "At. Moralzarzal"],
    "emails": ["entrenadora@ejemplo.es"],
    "cco": ["familia1@ejemplo.es", "familia2@ejemplo.es"]
  }
]
```

- `nombres`: las formas con que el club puede figurar en la FAM (se comparan sin distinguir
  mayúsculas, acentos ni puntuación, pero una abreviatura distinta hay que añadirla).
- `emails`: direcciones visibles, que van en "Para".
- `cco` (opcional): direcciones en **copia oculta**. Reciben el mismo correo y no aparecen en el mensaje
  que recibe nadie. Una dirección que esté en `emails` y en `cco` se trata como oculta.
- Cada club necesita alguna dirección en `emails` o en `cco`; la otra lista puede faltar o estar vacía.
  Todas reciben un único correo, y un club nunca ve las direcciones ni los atletas de otro.
- Si un club tiene **todas** sus direcciones en `cco`, en "Para" figura la cuenta remitente, así que esa
  cuenta recibe una copia de sus avisos.
- Sin fichero, no se envía nada. Para dejar de avisar, vacía la lista o usa `--sin-avisos`.
- Los cambios de direcciones se aplican al subir `avisos.json` a `main`.

Si un club suscrito no tiene atletas en la jornada, se muestra un `AVISO` con los clubes de la jornada
de nombre parecido, para detectar variantes del nombre que falten (p. ej. `A. Moralzarzal`).

### Qué lleva el PDF y el correo

Por prueba en la que compite el club, ordenadas por hora: hora de la prueba, descripción, grupo con su
hora, y los atletas **del club** con dorsal, nombre, categoría, calle u orden de salida y MI (o
«Sin MI»), ordenados por calle u orden como en la web. Si el grupo empieza a una hora distinta de la de la
prueba, se indica «Inicio prueba general: X» (también en la vista por hora de la web). Con los horarios leídos del PDF
de la FAM, bajo cada grupo van las horas que haya de calentamiento, cámara, pista e inicio (ver
[Horarios](#horarios-de-calentamiento-cámara-y-pista)). La primera página del PDF y el cuerpo del correo
llevan además la [hora de los datos](#hora-de-los-datos).
No lleva resultados, puestos, licencias, fechas de
nacimiento ni atletas de otros clubes. El PDF lleva en el pie «Página X de N» en todas las páginas y, a
partir de la segunda, una cabecera con la jornada, la fecha y el club. El cuerpo del correo contiene exactamente lo mismo, en dos versiones dentro
del mismo mensaje: una con formato (HTML sencillo: título de la jornada en grande, cada prueba
resaltada con su hora en negrita, y los atletas en una tabla con el dorsal en negrita) y otra en texto
plano, que es la que muestra un cliente de correo sin HTML:

```
10:30  Longitud Sub 10 Masculino - Grupo A (10:30)
       Tonó Pogaze Geveno (dorsal 144, S10) - Orden 9 - MI 2.95
```

### Cuándo se envía

- Solo con la jornada en **Lista de salida**; en curso o finalizada no se envía nada.
- Una vez por jornada y club: al relanzar (p. ej. con resultados) no se reenvía si el PDF no cambia (la
  [hora de los datos](#hora-de-los-datos) no cuenta). Si cambia la fecha, una hora, un horario de
  calentamiento, cámara o pista, una prueba, los atletas del club, o la calle, el orden o la MI de alguno,
  o el aviso pasa a llevar (o a dejar de llevar) el error de lectura de horarios, o cambia el texto de
  ese error, se envía de nuevo.
- Lo enviado se anota en `.avisos/enviados.json` (local, no versionado). Un envío fallido no se anota y
  se reintenta en la siguiente publicación. Para forzar el reenvío a un club, borra su entrada. Al ser
  local, publicar desde otro ordenador reenvía los avisos de la jornada: por eso, con la publicación
  desde el móvil, ese estado vive **solo en el clon del portátil** (ver
  [Publicar desde el móvil](#publicar-desde-el-móvil)) y no se debe publicar a mano desde otra copia.
- Añadir una dirección **no reenvía** un aviso ya enviado. Para que la reciba el destinatario nuevo,
  borra la entrada `<id de jornada>|<club>` (p. ej. `14036|a d sprint`) de `.avisos/enviados.json` en la
  copia desde la que se publica y vuelve a publicar la jornada, que debe seguir en Lista de salida. El
  correo lo reciben de nuevo **todas** las direcciones del club.

### `correo.json` (credenciales de envío)

Copia `correo.ejemplo.json` a `correo.json` (ignorado por git) y rellénalo:

```json
{
  "servidor": "smtp.gmail.com",
  "puerto": 587,
  "usuario": "avisos.cuenta.dedicada@gmail.com",
  "contrasena": "contraseña-de-aplicación-de-16-letras",
  "remitente": "Avisos de jornada <avisos.cuenta.dedicada@gmail.com>",
  "soporte": ["servicio-tecnico@ejemplo.es"],
  "pruebas": ["cuenta-de-pruebas@ejemplo.es"]
}
```

- Usa una **cuenta dedicada** a los avisos, no la personal: envía a terceros.
- `contrasena` es una *contraseña de aplicación* (en Gmail: Cuenta de Google → Seguridad →
  Verificación en dos pasos → Contraseñas de aplicaciones), no la contraseña de la cuenta.
- Puerto 587 usa STARTTLS; el 465, SSL directo.
- `soporte` (opcional): direcciones del servicio técnico, que reciben el aviso si no se pueden leer los
  horarios de la FAM (ver [Aviso al servicio técnico](#aviso-al-servicio-técnico)). Sin él, ese aviso
  no se envía y se informa.
- `pruebas` (opcional): direcciones de la cuenta de pruebas, que reciben los avisos en lugar de sus
  destinatarios reales cuando se pide (ver [Avisos a la cuenta de pruebas](#avisos-a-la-cuenta-de-pruebas)).
- Si falta `correo.json`, se informa y no se envía nada (la publicación no se ve afectada).
- **Nada de este fichero se muestra jamás**: ni en la salida del comando, ni en los errores (si una
  librería repitiera la contraseña, el usuario o el remitente en un mensaje, se sustituyen por `***`),
  ni en la web o los tests. En los correos solo figura el remitente, como remitente (y en "Para" si el
  club tiene todas sus direcciones en copia oculta). Para comprobarlo, mira solo sus claves, no sus
  valores.

### Probar antes de enviar

```bash
python -m fam <url> --simular-avisos
```

Muestra, sin enviar ni anotar nada, a quién se enviaría (las direcciones de `cco` salen marcadas como
«copia oculta»):

```
AVISO: el club suscrito 'Atletismo Moralzarzal' no tiene atletas en la jornada.
Avisos (simulación): se enviaría a A.D. Sprint -> sprint@ejemplo.es, otro@ejemplo.es (copia oculta) (18 pruebas, 181 atletas).
Avisos: 1 simulados, 0 omitidos, 0 fallidos.
```

### Avisos a la cuenta de pruebas

Para ver los correos reales sin que lleguen a los clubes, no hace falta tocar `avisos.json`:

```bash
python -m fam <url> --avisos-a-pruebas              # sin publicar: solo los correos
python -m fam <url> --publicar --avisos-a-pruebas   # publica y envía a la cuenta de pruebas
```

- Cada correo (aviso de jornada con su PDF, de evento especial y avisos técnicos) se construye igual que
  el real y va **solo** a `pruebas` de `correo.json`, sin copia oculta. El asunto empieza por
  `[PRUEBA · <club> · N direcciones]`: a quién iba y a cuántas direcciones habría llegado.
- Se anota en `.avisos/enviados-pruebas.json`, nunca en el registro real: después, la publicación en
  producción envía a los clubes como siempre. Repetir la prueba no reenvía lo que no ha cambiado; para
  forzarlo, borra ese fichero. Los fallos del automático avisados en pruebas se anotan aparte
  (`fallos_pruebas` de `.automatico/estado.json`).
- Si `correo.json` no tiene `pruebas`, **no se envía nada** y se indica: nunca se cae a los destinatarios
  reales.
- También existe en `scripts/publicador.ps1` (`-AvisosAPruebas`, también con `-Programado`) y en el móvil
  (*Avisos* → `pruebas`).

## Puesta en marcha

1. **Repositorio privado en GitHub**: el código está en el repo **privado** `oianer/atletismo`.
   En un ordenador nuevo: `git clone https://github.com/oianer/atletismo.git` y
   `pip install -r requirements.txt`. Hace falta poder hacer `git push` con la cuenta dueña del repo.
   Si en ese ordenador `gh` tiene varias cuentas, fija la del repo solo para este repositorio:
   ```bash
   git config --local credential.https://github.com.helper ""
   git config --local --add credential.https://github.com.helper '!f() { test "$1" = get && echo username=oianer && echo "password=$(gh auth token --user oianer)"; }; f'
   ```
2. **Vercel** (plan Hobby, gratuito, uso personal o no comercial): *Add New → Project → Import Git
   Repository* y elige el repo (autoriza a Vercel a ver los repos privados de la cuenta). La
   configuración la toma de `vercel.json`: carpeta publicada `web`, sin comando de build, y no
   despliega los commits que no cambian `web/`. Cada push a `main` que cambia la web la publica.
   Si al abrirla pide iniciar sesión en Vercel, quita la protección en *Settings → Deployment
   Protection → Vercel Authentication → Disabled* (la web es pública por diseño).
   Comprueba que la web muestra las jornadas.
3. **`club.json`**: pon los nombres del club (ver arriba) y, si cambias de club, también
   `<meta name="club">` en `web/index.html`.
4. **Cada jornada**: el [modo automático](#modo-automático) las publica solas de jueves a domingo. A
   mano: copia la URL del índice de la jornada en la web de resultados en directo de la
   FAM (`…/resultadosDirecto/<id>/index.html`) y lanza `python -m fam <url> --publicar` la víspera
   (lista de salida) y otra vez al terminar (resultados), o lánzalo desde el móvil (ver
   [Publicar desde el móvil](#publicar-desde-el-móvil)). Comparte después el enlace de
   la web o el fichero para WhatsApp.

El workflow **Tests** de GitHub Actions se ejecuta en cada push: pasa los tests y comprueba que `web/`
no contiene licencias. Si falla, GitHub avisa por correo.

## Publicar desde el móvil

El workflow **Publicar jornada** (`.github/workflows/publicar.yml`) lanza `python -m fam <url> --publicar`
en el portátil de casa, que tiene la conexión residencial que la FAM exige. El portátil ejecuta un
*runner* de GitHub que solo hace conexiones de salida: no se abre ningún puerto en casa.

### Lanzarlo

1. En la app **GitHub Mobile**: repo `oianer/atletismo` → *Actions* → **Publicar jornada** → *Run
   workflow* (si la app no ofrece las entradas, hazlo igual desde el navegador del móvil en
   `github.com/oianer/atletismo/actions`).
2. Escribe el **id** de la jornada (solo dígitos: el `14041` de `…/resultadosDirecto/14041/index.html`).
   El workflow construye la URL.
3. Elige **Avisos**: `produccion` (por defecto: los avisos que correspondan, a los clubes), `pruebas`
   (solo a la cuenta de pruebas de `correo.json` del portátil), `simular` (muestra a quién se avisaría,
   sin enviar nada) o `ninguno` (sin correos). El workflow **siempre publica**: no hay simulación pura.
4. En el registro de la ejecución, el job **comprobar** (en GitHub) valida lo que has escrito y el job
   **publicar** (en el portátil) muestra el mismo resumen que en local (pruebas, atletas, `AVISO:`,
   «Publicar: …», líneas `Avisos:`). GitHub Mobile te avisa al terminar si en
   `github.com/settings/notifications` → *Actions* tienes **desmarcada** la opción «Send notifications
   for failed workflows only» (por defecto solo avisa de los fallos). Si no llega nada, abre la
   ejecución desde la pestaña *Actions*.

Un **segundo lanzamiento falla** («Ya hay una publicación en curso o en cola») si hay otra ejecución sin
terminar. Si el portátil está apagado, dormido o fuera de casa, el job queda **en cola** y se ejecuta
cuando vuelva (GitHub lo cancela pasadas ~24 h). Para quitar una ejecución pendiente: ábrela en
*Actions* y pulsa *Cancel workflow*.

### Puesta en marcha del portátil (una sola vez)

Se hace desde PowerShell. Rutas orientativas: si cambias `C:\publicador`, cámbiala también en
`working-directory` de `publicar.yml`.

1. **Clon dedicado**, aparte de la carpeta de trabajo y con su entorno virtual (el Python base debe ser
   legible por el usuario limitado del paso 3, p. ej. una instalación para todos los usuarios):
   ```powershell
   git clone https://github.com/oianer/atletismo.git C:\publicador
   cd C:\publicador
   python -m venv .venv
   .\.venv\Scripts\python -m pip install -r requirements.txt git-filter-repo
   $env:PATH = "$PWD\.venv\Scripts;$env:PATH"; git filter-repo --version; python -m pytest -q
   ```
2. **Estado que no se versiona** (credenciales de correo y avisos ya enviados), copiado desde la carpeta
   de trabajo (`<trabajo>`) para no reenviar avisos antiguos:
   ```powershell
   Copy-Item <trabajo>\correo.json C:\publicador\
   New-Item -ItemType Directory C:\publicador\.avisos -Force
   Copy-Item <trabajo>\.avisos\enviados.json C:\publicador\.avisos\
   git status --ignored   # correo.json y .avisos/ deben salir como ignorados
   python -m fam <url-de-una-jornada-ya-avisada> --simular-avisos   # «ya enviado, sin cambios»
   ```
3. **Usuario de Windows limitado** para el servicio, sin ser administrador y con acceso solo al clon
   (PowerShell como administrador; te pedirá la contraseña):
   ```powershell
   net user publicador * /add
   icacls C:\publicador /grant "publicador:(OI)(CI)M"
   ```
   Inicia sesión una vez con ese usuario (`runas /user:publicador powershell`) para que se cree su
   perfil, y comprueba ahí `cd C:\publicador; .\.venv\Scripts\python -m fam --help`.
4. **Deploy key de escritura** (no se usa `GITHUB_TOKEN`: un push hecho con él no dispara el workflow
   Tests). Desde la sesión del usuario `publicador`:
   ```powershell
   New-Item -ItemType Directory -Force $HOME\.ssh   # en Windows ssh-keygen no la crea
   ssh-keygen -t ed25519 -f $HOME\.ssh\id_ed25519   # pulsa Intro dos veces: sin contraseña (el servicio no puede escribirla)
   Get-Content $HOME\.ssh\id_ed25519.pub            # copia la clave pública
   ```
   Añádela en el repo: *Settings → Deploy keys → Add deploy key* con **Allow write access**. Después,
   en el clon y con ese mismo usuario:
   ```powershell
   cd C:\publicador
   git config --global --add safe.directory C:/publicador   # el clon lo creó otro usuario; sin esto git se niega
   git remote set-url origin git@github.com:oianer/atletismo.git
   git config user.name "Publicador"; git config user.email "publicador@ejemplo.es"
   git fetch; git push --dry-run
   ```
   La rama `main` **no debe tener protección de rama**: la retirada de jornadas antiguas hace
   `push --force-with-lease`.
5. **Runner como servicio**: en el repo, *Settings → Actions → Runners → New self-hosted runner*
   (Windows x64) da los comandos de descarga y un token. Descomprímelo en `C:\actions-runner`, dale
   permisos al usuario (`icacls C:\actions-runner /grant "publicador:(OI)(CI)M"`) y configúralo con la
   etiqueta `publicador`:
   ```powershell
   .\config.cmd --url https://github.com/oianer/atletismo --token <TOKEN> --labels publicador --runasservice --windowslogonaccount publicador
   ```
   Debe aparecer *Idle* en *Settings → Actions → Runners* y seguir ahí tras reiniciar. **El repo debe
   seguir siendo privado**: nunca uses un runner propio en un repo público.
6. **Energía** (enchufado: no suspender; la pantalla puede apagarse). Con Modern Standby el runner no es
   fiable dormido:
   ```powershell
   powercfg /change standby-timeout-ac 0
   powercfg /setacvalueindex SCHEME_CURRENT SUB_BUTTONS LIDACTION 0
   powercfg /setactive SCHEME_CURRENT
   ```
   Limita la carga de la batería al 80 % con la aplicación del fabricante.

Quien tenga permiso de escritura en el repo puede ejecutar código en el portátil editando un workflow:
mantén el repo privado, la verificación en dos pasos y el bloqueo biométrico en el móvil.

### Un único lugar de publicación

El estado de avisos (`.avisos/enviados.json`) y `correo.json` viven **solo en `C:\publicador`**. Si
publicas a mano desde otra copia (p. ej. la de trabajo), esa copia no sabe qué avisos ya se enviaron y
**los reenviará**. Publica siempre desde el móvil, o a mano desde `C:\publicador`.

### Alinear la copia de trabajo tras una limpieza del historial

Cada publicación que retira jornadas reescribe el historial de `main` en el remoto, así que tu copia de
trabajo queda desfasada. **No hagas `git pull` ni `git push --force` desde ella sin alinearla**: podrías
volver a subir jornadas ya retiradas.

```bash
git fetch origin
git status                                      # guarda (commit/stash) lo que tengas sin guardar
git rebase --onto origin/main main mi-rama      # solo si tienes commits propios en otra rama (antes del reset)
git switch main
git reset --hard origin/main                    # descarta el main local antiguo
```

Si en la copia de trabajo solo tenías el `main` antiguo, basta con los dos últimos comandos.

## Modo automático

Una tarea programada del portátil publica sola las jornadas de la sección «Result. en Directo» de la
portada de la FAM, sin indicar ningún id:

```powershell
python -m fam --descubrir [--programado] [--publicar] [--simular-avisos | --sin-avisos | --avisos-a-pruebas]
```

- **Cuándo**: de jueves a domingo, cada hora de 08:00 a 22:00 (hora de Madrid). Fuera de ese horario una
  pasada programada no lee, publica ni envía nada.
- **Qué jornadas**: las de ayer en adelante. Las sin finalizar de ayer, hoy y mañana se leen en cada pasada;
  las demás, unas 3 veces al día (08, 14 y 20 h). Solo se leen los enlaces a `…/resultadosDirecto/<id>/index.html`.
- **Eventos con formato especial** (otra página de la carpeta del evento, p. ej. `…/14069/index.php`): no se
  leen. La web los muestra en la lista de jornadas con su nombre, lugar y fecha, el aviso de que no se pueden
  mostrar y el enlace a la FAM, y todos los clubes de `avisos.json` reciben un correo con ese aviso, una sola
  vez por evento (registro en `.avisos/enviados.json`).
- **Una publicación por pasada**, con todas las jornadas que hayan cambiado (commit `Actualización
  automática: <ids>`), y después los avisos, igual que a mano (solo a quien le cambie el contenido).
- **Sin retirar jornadas en seguimiento**: una jornada 7 o más días posterior a otra en seguimiento se
  aplaza (la salida lo indica) hasta que la anterior deje de seguirse.
- **Fallos pasajeros**: si una lectura empeora lo publicado (el PDF de horarios deja de leerse, falta una
  prueba ya publicada o una jornada nueva llega con errores), esa jornada no se publica ni se avisa; a la
  tercera pasada seguida se publica tal como llegue.
- **Aviso al servicio técnico** (`soporte` de `correo.json`) si falla la actualización del código o la
  publicación, si la portada ya no tiene la lista, o si la portada o una jornada no se pueden leer en 3
  pasadas seguidas. Un correo por fallo mientras persista; si se resuelve y vuelve, otro.
- El estado de las pasadas está en `.automatico/estado.json` (ignorado por git; si falta o se corrompe,
  se empieza de cero).

**Límites**: los resultados del domingo publicados después de las 22:00 y las jornadas de lunes a
miércoles no se actualizan solos (el jueves ya están fuera del seguimiento); se lanzan a mano. Con el
portátil apagado o suspendido no hay pasadas ni aviso. Si una fecha errónea en la lista deja fuera una
jornada, también se lanza a mano.

### Probarlo sin publicar

En `C:\publicador`, como `publicador`: muestra qué jornadas seguiría, cuáles aplazaría y qué avisos
enviaría, sin commit, sin correos y sin tocar el estado. Escribe en `web/`, que la siguiente actualización
del clon descarta.

```powershell
cd C:\publicador; .\.venv\Scripts\python -m fam --descubrir --simular-avisos
```

### `scripts/publicador.ps1`

Lo usan la tarea programada (`-Programado`) y el workflow **Publicar jornada** (`-Id <id>`). Bajo el
mutex `Global\fam-publicador` actualiza el clon a `origin/main`, instala las dependencias si
`requirements.txt` ha cambiado y ejecuta `python -m fam`. Así una pasada y un lanzamiento desde el móvil
nunca coinciden: la pasada se omite si hay otra publicación en curso, y el lanzamiento espera hasta 10
minutos. Si una ejecución muere a medias, Windows libera el mutex. Un cambio del propio script se aplica
en la ejecución siguiente; por eso, **la primera vez** (y cuando el workflow pase al script una opción
nueva, como `pruebas`), actualiza `C:\publicador` a mano antes de lanzar desde el móvil:

```powershell
cd C:\publicador; git fetch origin main; git checkout --force main; git reset --hard origin/main
```

### Tarea programada (una sola vez)

PowerShell **como administrador** (pide la contraseña de `publicador`). La hora va sin zona horaria
(`StartBoundary`) para que siga siendo las 08:00 con el cambio de hora:

```powershell
$accion = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument '-ExecutionPolicy Bypass -NoProfile -WindowStyle Hidden -File C:\publicador\scripts\publicador.ps1 -Programado' -WorkingDirectory 'C:\publicador'
$disparador = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Thursday, Friday, Saturday, Sunday -At 08:00
$disparador.StartBoundary = (Get-Date -Hour 8 -Minute 0 -Second 0).ToString('yyyy-MM-ddTHH:mm:ss')
$disparador.Repetition = (New-ScheduledTaskTrigger -Once -At 08:00 -RepetitionInterval (New-TimeSpan -Hours 1) -RepetitionDuration (New-TimeSpan -Hours 14 -Minutes 1)).Repetition
$ajustes = New-ScheduledTaskSettingsSet -StartWhenAvailable -WakeToRun -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 30) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
$cred = Get-Credential publicador
Register-ScheduledTask -TaskName 'FAM publicador automatico' -Action $accion -Trigger $disparador -Settings $ajustes -User $cred.UserName -Password $cred.GetNetworkCredential().Password
```

Con usuario y contraseña la tarea se ejecuta «tanto si el usuario inició sesión como si no». Si
`Register-ScheduledTask` o la primera ejecución fallan por el tipo de inicio de sesión, da a `publicador`
el derecho *Iniciar sesión como proceso por lotes* (`secpol.msc` → *Directivas locales* → *Asignación de
derechos de usuario*). Comprobarla, ejecutarla ya y pausarla o reanudarla (como administrador):

```powershell
Get-ScheduledTaskInfo -TaskName 'FAM publicador automatico'    # NextRunTime: próxima pasada
Start-ScheduledTask -TaskName 'FAM publicador automatico'      # una pasada ahora (fuera de horario no hace nada)
Disable-ScheduledTask -TaskName 'FAM publicador automatico'    # pausar; el lanzamiento manual sigue funcionando
Enable-ScheduledTask -TaskName 'FAM publicador automatico'     # reanudar
```

### Registro de las pasadas

Cada pasada programada escribe en `C:\publicador\.automatico\registro-AAAA-MM-DD.log` lo leído,
publicado, retenido, aplazado y enviado, y los errores (sin credenciales). Se conservan 14 días.

```powershell
Get-Content "C:\publicador\.automatico\registro-$(Get-Date -Format yyyy-MM-dd).log" -Tail 60
```

## Avisos

Los datos proceden de los resultados en directo de
[atletismomadrid.com](https://www.atletismomadrid.com/); no se usa su logotipo. La web es pública para
quien tenga la URL: solo contiene lo que la FAM publica en cada jornada, sin licencias.
