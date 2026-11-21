# Planning de jornada FAM

Web no oficial del club para ver, desde el móvil, en qué pruebas, grupos/series y a qué hora compiten
los atletas de un club en una jornada de la Federación de Atletismo de Madrid (FAM), con su marca de
partida (MI) y, cuando la jornada termina, su resultado y puesto. Además guarda un historial privado
con los resultados de los atletas del club.

```
Tu PC                                   GitHub (repo privado)            Netlify
  python -m fam <url> --publicar ─push─▶  Actions "Tests" ─────────▶  publica solo web/
  fam/        lector + generador (Python)
  web/        web estática publicada  ◀── jornadas/<id>.json, descargas/<id>.html
  historial/  resultados.csv (privado, NO se publica)
  club.json   nombres del club propio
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
- genera el fichero compartible `web/descargas/<id>.html`;
- si hay pruebas finalizadas, añade al historial los resultados de los atletas del club.

Para **publicar** en la web, añade `--publicar`:

```bash
python -m fam https://www.atletismomadrid.com/images/stories/ficheros/eventos/resultadosDirecto/14036/index.html --publicar
```

Tras extraer, comprueba que `web/` no contiene licencias ni historial, hace un único commit de `web/` e
`historial/` (`Jornada <id>: <nombre> (<estado>)`, solo si hay cambios) y `git push`. Netlify publica
la web en un par de minutos.

Se puede lanzar las veces que haga falta: la víspera (lista de salida) y otra vez al terminar
(resultados e historial). Cada ejecución sustituye los datos anteriores de esa jornada.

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

## Uso de la web

1. **Jornada**: el desplegable muestra las jornadas extraídas, la más reciente primero.
2. **Club**: elige un club (por defecto el del club propio). Se listan, ordenadas por hora, las pruebas
   en las que participa, con su grupo o serie y la hora, y solo los atletas de ese club: dorsal,
   nombre, categoría, orden o calle y MI.
3. **Buscar atleta**: escribe parte del nombre (da igual acentos y mayúsculas, p. ej. `tono pogaze`) o el
   dorsal exacto (`144`). Busca en todos los clubes.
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

**Fichero para WhatsApp**: el botón *Descargar para WhatsApp* baja `descargas/<id>.html`, un único
fichero con toda la jornada. Quien lo recibe lo abre en el móvil (desde WhatsApp → abrir con el
navegador) y puede filtrar por club, buscar y cambiar de vista sin conexión.

La web solo muestra lo que la FAM ya publica por jornada; no muestra licencias ni el historial.

## Historial de resultados

`historial/resultados.csv` es privado (vive fuera de `web/`, así que Netlify no lo publica). Se abre
directamente con Excel: separador `;`, codificación UTF-8 con BOM, una fila por atleta del club y
prueba finalizada.

| Columna | Contenido |
|---|---|
| `fecha` | fecha del grupo o serie (dd/mm/aaaa) |
| `temporada` | año natural de la fecha (la temporada empieza el 1 de enero) |
| `jornada` | id de la jornada en la FAM (p. ej. `14035`) |
| `jornada_nombre` | nombre de la jornada |
| `evento` | página de la prueba en la FAM (p. ej. `event13`) |
| `prueba` | descripción: prueba, categoría y sexo |
| `grupo` | grupo o serie tal como lo publica la FAM |
| `id_atleta` | nombre normalizado (sin acentos, minúsculas) + `\|` + fecha de nacimiento |
| `nombre` | nombre tal como figura en la FAM |
| `nacimiento` | fecha de nacimiento |
| `categoria` | categoría (S10, S12…) |
| `dorsal` | dorsal en esa jornada |
| `licencia` | licencia federativa (solo aquí, nunca en la web) |
| `club` | club tal como figura en la FAM |
| `mi` | marca de partida |
| `resultado` | resultado; `DNS`, `DNF`, `DQ` y `NM` se guardan tal cual |
| `puesto` | puesto (vacío si no hay marca) |
| `intentos` | intentos separados por ` / ` (concursos) |

- `id_atleta` agrupa los resultados del mismo atleta entre jornadas y temporadas aunque cambien su
  dorsal o licencia, o la FAM escriba el nombre con o sin acentos.
- Repetir una jornada sustituye sus filas (no hay duplicados). Una jornada sin pruebas finalizadas
  no modifica el fichero.

### `club.json`

```json
{
  "nombres": [
    "Atletismo Moralzarzal"
  ]
}
```

Lista de nombres con los que el club puede figurar en la FAM. Se comparan sin distinguir mayúsculas,
acentos ni puntuación (`ATLETISMO MORALZARZAL` coincide con `Atletismo Moralzarzal`), pero una
abreviatura distinta, como `At. Moralzarzal`, hay que añadirla como otro nombre. El nombre por defecto
del selector de club de la web está en `web/index.html` (`<meta name="club" …>`).

## Puesta en marcha

1. **Repositorio privado en GitHub**: el código está en el repo **privado** `oianer/atletismo`.
   En un ordenador nuevo: `git clone https://github.com/oianer/atletismo.git` y
   `pip install -r requirements.txt`. Hace falta poder hacer `git push` con la cuenta dueña del repo.
   Si en ese ordenador `gh` tiene varias cuentas, fija la del repo solo para este repositorio:
   ```bash
   git config --local credential.https://github.com.helper ""
   git config --local --add credential.https://github.com.helper '!f() { test "$1" = get && echo username=oianer && echo "password=$(gh auth token --user oianer)"; }; f'
   ```
2. **Netlify** (plan gratuito): *Add new site → Import an existing project → GitHub* y elige el repo
   (autoriza a Netlify a ver los repos privados de la cuenta). La configuración la toma de
   `netlify.toml`: carpeta publicada `web`, sin comando de build. Cada push a `main` publica la web.
   Si al abrirla pide iniciar sesión en Netlify (error 401), quita la protección en *Site configuration →
   Access & security → Visitor access → Site protection → No protection*.
   Comprueba que la web muestra las jornadas y que
   `https://<tu-sitio>.netlify.app/historial/resultados.csv` da 404.
3. **`club.json`**: pon los nombres del club (ver arriba) y, si cambias de club, también
   `<meta name="club">` en `web/index.html`.
4. **Cada jornada**: copia la URL del índice de la jornada en la web de resultados en directo de la
   FAM (`…/resultadosDirecto/<id>/index.html`) y lanza `python -m fam <url> --publicar` la víspera
   (lista de salida) y otra vez al terminar (resultados e historial). Comparte después el enlace de
   la web o el fichero para WhatsApp.

El workflow **Tests** de GitHub Actions se ejecuta en cada push: pasa los tests y comprueba que `web/`
no contiene licencias ni historial. Si falla, GitHub avisa por correo.

## Avisos

Web no oficial. Los datos proceden de los resultados en directo de
[atletismomadrid.com](https://www.atletismomadrid.com/); no se usa su logotipo. La web es pública para
quien tenga la URL: solo contiene lo que la FAM publica en cada jornada, sin licencias ni historial.
