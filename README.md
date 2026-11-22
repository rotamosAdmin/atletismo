# Planning de jornada FAM

Web no oficial del club para ver, desde el móvil, en qué pruebas, grupos/series y a qué hora compiten
los atletas de un club en una jornada de la Federación de Atletismo de Madrid (FAM), con su marca de
partida (MI) y, cuando la jornada termina, su resultado y puesto.

```
Tu PC                                   GitHub (repo privado)            Vercel
  python -m fam <url> --publicar ─push─▶  Actions "Tests" ─────────▶  publica solo web/
  fam/        lector + generador (Python)
  web/        web estática publicada  ◀── jornadas/<id>.json, descargas/<id>.html
  club.json   nombres del club propio y alcance de lo que se publica
  avisos.json clubes que reciben el aviso por correo (privado, NO se publica)
```

La extracción se lanza desde un ordenador con conexión normal (p. ej. el de casa): la web de la FAM
rechaza (error 403) las peticiones que salen de los servidores de GitHub, así que no puede hacerse en
GitHub Actions.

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

Si existe `avisos.json`, después de publicar se envían los avisos por correo a los clubes suscritos
(ver [Aviso por correo a los clubes](#aviso-por-correo-a-los-clubes)). Opciones:

- `--simular-avisos`: muestra a qué clubes y direcciones se enviaría, sin enviar nada ni anotar nada.
  Funciona también sin `--publicar`.
- `--sin-avisos`: publica sin enviar avisos.

El orden es siempre **publicar primero, avisar después**, y solo si la publicación ha ido bien
(también cuenta "sin cambios"): si falla `git push`, no se envía nada. Un fallo de correo no cambia el
código de salida del comando, porque la web ya está publicada.

Al terminar muestra un resumen. Conviene revisar:

- **Pruebas omitidas**: las que no se han podido leer (estructura desconocida, error de red…). El resto de la jornada se extrae igualmente.
- **Reparado: …**: nombres con la "ñ" rota en la FAM (`Carre��o` → `Carreño`). Solo se repara ese caso.
- **AVISO: el club … se parece al configurado**: posible variante del nombre del club que habría que añadir a `club.json`.
- **AVISO: la plantilla de la FAM es la versión …**: la FAM ha cambiado su web; revisar los datos.

Para ver la web en local:

```bash
python -m http.server 8000 --directory web
# abrir http://localhost:8000
```

Tests: `python -m pytest` (incluye los tests de la lógica de la web si está instalado Node.js).

## Retención de datos: solo la última semana

La web y el repo solo conservan las jornadas de la última semana, para no acumular datos de atletas
(muchos, menores de edad). Al publicar con `--publicar` se retiran las jornadas guardadas cuya fecha
es **7 o más días anterior** a la de la jornada publicada (su JSON, su fichero compartible y su
entrada en el índice). Un fin de semana con jornada de sábado y de domingo se conserva entero; las
jornadas más recientes que la publicada nunca se retiran. Una extracción sin `--publicar` no borra nada.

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
- **No mantengas otras ramas ni etiquetas con datos de jornadas**: solo se reescribe `main`.
- **Vercel** conserva los despliegues anteriores, con los datos ya retirados, accesibles por su URL
  propia: bórralos en el panel del proyecto (*Deployments*) cuando se retire una jornada.
- GitHub puede seguir mostrando commits antiguos por su identificador hasta que los recolecte.

## Uso de la web

1. **Jornada**: el desplegable muestra las jornadas extraídas, la más reciente primero.
2. **Club**: elige un club (por defecto el del club propio). Se listan, ordenadas por hora, las pruebas
   en las que participa, con su grupo o serie y la hora, y solo los atletas de ese club: dorsal,
   nombre, categoría, orden o calle y MI.
3. **Buscar atleta**: escribe parte del nombre (da igual acentos y mayúsculas, p. ej. `tono pogaze`) o el
   dorsal exacto (`144`). Busca en todos los clubes publicados (con `"alcance": "club"`, solo el propio).
4. **Por hora / Por atleta**: la vista por atleta junta todas las pruebas de cada atleta, ordenadas por hora.
5. Con la jornada terminada se ven el **resultado** y el **puesto** junto a la MI. DNS, DNF, DQ y NM se
   muestran tal cual. La etiqueta **Mejora MI** indica que el resultado supera la MI (tiempo menor en
   carreras, marca mayor en concursos).

La dirección guarda la jornada, el club y la búsqueda (`#j=14036&club=…`), así que se puede compartir
un enlace ya filtrado.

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
    "emails": ["entrenadora@ejemplo.es"]
  }
]
```

- `nombres`: las formas con que el club puede figurar en la FAM (se comparan sin distinguir
  mayúsculas, acentos ni puntuación, pero una abreviatura distinta hay que añadirla).
- `emails`: todas las direcciones del club van en "Para" de un único correo; un club nunca ve las
  direcciones ni los atletas de otro.
- Sin fichero, no se envía nada. Para dejar de avisar, vacía la lista o usa `--sin-avisos`.

Si un club suscrito no tiene atletas en la jornada, se muestra un `AVISO` con los clubes de la jornada
de nombre parecido, para detectar variantes del nombre que falten (p. ej. `A. Moralzarzal`).

### Qué lleva el PDF y el correo

Por prueba en la que compite el club, ordenadas por hora: hora de la prueba, descripción, grupo con su
hora, y los atletas **del club** con dorsal, nombre y categoría. No lleva MI, resultados, licencias ni
atletas de otros clubes. El cuerpo del correo contiene exactamente lo mismo, en dos versiones dentro
del mismo mensaje: una con formato (HTML sencillo: título de la jornada en grande, cada prueba
resaltada con su hora en negrita, y los atletas en una tabla con el dorsal en negrita) y otra en texto
plano, que es la que muestra un cliente de correo sin HTML:

```
10:30  Longitud Sub 10 Masculino - Grupo A (10:30)
       Tonó Pogaze Geveno (dorsal 144, S10)
```

### Cuándo se envía

- Solo con la jornada en **Lista de salida**; en curso o finalizada no se envía nada.
- Una vez por jornada y club: al relanzar (p. ej. con resultados) no se reenvía si el PDF no cambia. Si
  cambia una hora, una prueba o los atletas del club, se envía de nuevo.
- Lo enviado se anota en `.avisos/enviados.json` (local, no versionado). Un envío fallido no se anota y
  se reintenta en la siguiente publicación. Para forzar el reenvío a un club, borra su entrada. Al ser
  local, publicar desde otro ordenador reenvía los avisos de la jornada.

### `correo.json` (credenciales de envío)

Copia `correo.ejemplo.json` a `correo.json` (ignorado por git) y rellénalo:

```json
{
  "servidor": "smtp.gmail.com",
  "puerto": 587,
  "usuario": "avisos.cuenta.dedicada@gmail.com",
  "contrasena": "contraseña-de-aplicación-de-16-letras",
  "remitente": "Avisos de jornada <avisos.cuenta.dedicada@gmail.com>"
}
```

- Usa una **cuenta dedicada** a los avisos, no la personal: envía a terceros.
- `contrasena` es una *contraseña de aplicación* (en Gmail: Cuenta de Google → Seguridad →
  Verificación en dos pasos → Contraseñas de aplicaciones), no la contraseña de la cuenta.
- Puerto 587 usa STARTTLS; el 465, SSL directo.
- Si falta `correo.json`, se informa y no se envía nada (la publicación no se ve afectada).

### Probar antes de enviar

```bash
python -m fam <url> --simular-avisos
```

Muestra, sin enviar ni anotar nada, a quién se enviaría:

```
AVISO: el club suscrito 'Atletismo Moralzarzal' no tiene atletas en la jornada.
Avisos (simulación): se enviaría a A.D. Sprint -> sprint@ejemplo.es, otro@ejemplo.es (18 pruebas, 181 atletas).
Avisos: 1 simulados, 0 omitidos, 0 fallidos.
```

Antes de avisar a un club real, prueba con direcciones propias en `avisos.json`.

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
4. **Cada jornada**: copia la URL del índice de la jornada en la web de resultados en directo de la
   FAM (`…/resultadosDirecto/<id>/index.html`) y lanza `python -m fam <url> --publicar` la víspera
   (lista de salida) y otra vez al terminar (resultados). Comparte después el enlace de
   la web o el fichero para WhatsApp.

El workflow **Tests** de GitHub Actions se ejecuta en cada push: pasa los tests y comprueba que `web/`
no contiene licencias. Si falla, GitHub avisa por correo.

## Avisos

Web no oficial. Los datos proceden de los resultados en directo de
[atletismomadrid.com](https://www.atletismomadrid.com/); no se usa su logotipo. La web es pública para
quien tenga la URL: solo contiene lo que la FAM publica en cada jornada, sin licencias.
