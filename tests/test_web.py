import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from fam import descarga
from fam.avisos import AVISOS_ERROR_HORARIOS
from fam.lector import extraer_jornada
from fam.salida import escribir_jornada, problemas_privacidad
from conftest import URL_14036, ObtenerFixtures

RAIZ = Path(__file__).resolve().parent.parent
WEB = RAIZ / "web"


@pytest.mark.skipif(shutil.which("node") is None, reason="Node no está instalado")
def test_logica_js():
    # PYTHON: con el que web.test.js compara los textos que la web y el correo deben compartir
    r = subprocess.run(["node", "--test", "tests/web.test.js"], cwd=RAIZ, capture_output=True, text=True,
                       encoding="utf-8", env={**os.environ, "PYTHON": sys.executable})
    assert r.returncode == 0, r.stdout + r.stderr


def test_web_sin_licencias():
    """Ningún fichero publicado (web/) contiene licencias."""
    assert problemas_privacidad(WEB) == []


def test_detecta_licencia_y_ficheros_privados(tmp_path):
    (tmp_path / "jornadas").mkdir()
    (tmp_path / "jornadas" / "1.json").write_text('{"nombre": "X", "lic": "M-9000045-A-T-s"}', encoding="utf-8")
    (tmp_path / "avisos.json").write_text("{}", encoding="utf-8")
    assert len(problemas_privacidad(tmp_path)) == 2


def test_un_csv_o_un_id_ya_no_son_problema(tmp_path):
    (tmp_path / "datos.csv").write_text("id_atleta;nombre\n", encoding="utf-8")
    assert problemas_privacidad(tmp_path) == []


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


def test_fichero_compartible_con_horarios(tmp_path):
    from fam.salida import datos_publicos
    from test_lector import pdf_de_event14
    for nombre in ("index.html", "style.css", "app.js"):
        shutil.copy(WEB / nombre, tmp_path / nombre)
    j = extraer_jornada(URL_14036, obtener=ObtenerFixtures(), avisar=lambda m: None,
                        obtener_bytes=lambda url: pdf_de_event14())
    ruta = descarga.generar(datos_publicos(j), tmp_path)
    html = ruta.read_text(encoding="utf-8")
    datos = html.split("window.JORNADA_INCRUSTADA = ", 1)[1].split(";</script>", 1)[0]
    assert '"horarios":"ok"' in datos
    assert '"horario":{"calentamiento":"10:00","camara":"10:25","pista":"10:27"}' in datos
    # la misma app: pinta la tira y las dos marcas, y no ofrece compartir el fichero recibido
    assert "Horarios específicos no disponibles" in html
    assert all(texto in html for texto in AVISOS_ERROR_HORARIOS.values())
    assert "$('share').hidden = true" in html
    assert "M-9000045-A-T-s" not in html
