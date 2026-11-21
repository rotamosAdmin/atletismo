import re
import shutil
import subprocess
from pathlib import Path

import pytest

from fam import descarga
from fam.lector import extraer_jornada
from fam.salida import escribir_jornada
from conftest import URL_14036, ObtenerFixtures

RAIZ = Path(__file__).resolve().parent.parent
WEB = RAIZ / "web"
# Licencias FAM: "M12345" o "M-1234567-A-T-s"
PATRON_LICENCIA = re.compile(r"\bM-?\d{5,7}(?:-[A-Z]-[A-Z]-s)?\b")


@pytest.mark.skipif(shutil.which("node") is None, reason="Node no está instalado")
def test_logica_js():
    r = subprocess.run(["node", "--test", "tests/web.test.js"], cwd=RAIZ, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


def test_web_sin_licencias_ni_historial():
    """Ningún fichero publicado (web/) contiene licencias ni datos del historial."""
    for f in WEB.rglob("*"):
        if not f.is_file():
            continue
        assert f.suffix != ".csv", f"{f} parece un fichero de historial"
        assert "historial" not in f.parts
        if f.suffix in {".html", ".json", ".js", ".css", ".svg"}:
            texto = f.read_text(encoding="utf-8")
            assert not PATRON_LICENCIA.search(texto), f"{f} contiene una licencia"
            assert '"licencia"' not in texto, f"{f} contiene el campo licencia"
            assert "id_atleta" not in texto, f"{f} contiene datos del historial"


def test_fichero_compartible(tmp_path):
    for nombre in ("index.html", "style.css", "app.js"):
        shutil.copy(WEB / nombre, tmp_path / nombre)
    j = extraer_jornada(URL_14036, obtener=ObtenerFixtures(), avisar=lambda m: None)
    publicos = escribir_jornada(j, tmp_path)
    ruta = descarga.generar(publicos, tmp_path)
    html = ruta.read_text(encoding="utf-8")
    assert ruta.name == "14036.html"
    assert 'href="style.css"' not in html and 'src="app.js"' not in html
    assert "manifest.json" not in html
    assert "window.JORNADA_INCRUSTADA" in html and "Tonó Pogaze Geveno" in html
    assert "M-9000045-A-T-s" not in html
    # el JSON incrustado no puede cerrar la etiqueta <script>
    datos = html.split("window.JORNADA_INCRUSTADA = ", 1)[1].split(";</script>", 1)[0]
    assert "</" not in datos
