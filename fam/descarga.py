"""Genera el fichero HTML único y compartible de una jornada (web/descargas/<id>.html)."""

import json
from pathlib import Path

ENLACE_CSS = '<link rel="stylesheet" href="style.css">'
SCRIPT_APP = '<script src="app.js" defer></script>'
ENLACE_MANIFEST = '<link rel="manifest" href="manifest.json">'


def _json_seguro(datos):
    """JSON que se puede incrustar en <script> sin cerrar la etiqueta."""
    return (json.dumps(datos, ensure_ascii=False, separators=(",", ":"))
            .replace("</", "<\\/").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029"))


def generar(publicos, dir_web):
    """Incrusta style.css, app.js y los datos de la jornada en una copia de index.html."""
    dir_web = Path(dir_web)
    html = (dir_web / "index.html").read_text(encoding="utf-8")
    css = (dir_web / "style.css").read_text(encoding="utf-8")
    js = (dir_web / "app.js").read_text(encoding="utf-8")
    for marca in (ENLACE_CSS, SCRIPT_APP):
        if marca not in html:
            raise ValueError(f"web/index.html no contiene {marca!r}")

    html = html.replace(ENLACE_MANIFEST, "")
    html = html.replace(ENLACE_CSS, f"<style>\n{css}\n</style>")
    datos = f"<script>window.JORNADA_INCRUSTADA = {_json_seguro(publicos)};</script>"
    js_seguro = js.replace("</script", "<\\/script")
    html = html.replace(SCRIPT_APP, f"{datos}\n<script>\n{js_seguro}\n</script>")

    ruta = dir_web / "descargas" / f"{publicos['id']}.html"
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(html, encoding="utf-8")
    return ruta
