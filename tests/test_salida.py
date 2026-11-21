import json

from fam.lector import extraer_jornada
from fam.salida import escribir_jornada
from conftest import BASE, URL_14035, URL_14036, ObtenerFixtures, leer_fixture


def _extraer(url, extra=None):
    return extraer_jornada(url, obtener=ObtenerFixtures(extra), avisar=lambda m: None)


def test_json_sin_licencias(tmp_path):
    j = _extraer(URL_14036)
    licencias = {a["licencia"] for p in j["pruebas"] for g in p["grupos"] for a in g["atletas"]}
    assert "M-9000045-A-T-s" in licencias
    escribir_jornada(j, tmp_path)
    texto = (tmp_path / "jornadas" / "14036.json").read_text(encoding="utf-8")
    assert "licencia" not in texto
    for lic in licencias:
        assert lic not in texto
    assert json.loads(texto)["nombre"] == "Jornada de Menores 6 Gallur"


def test_reextraer_sustituye_e_indice_ordenado(tmp_path):
    escribir_jornada(_extraer(URL_14036), tmp_path)
    escribir_jornada(_extraer(URL_14035), tmp_path)
    # reextracción de 14036 con un resultado ya publicado
    html = leer_fixture("14036_event14.html").replace(
        "<td>2.95</td><td></td>", "<td>2.95</td><td>3.10</td>", 1)
    escribir_jornada(_extraer(URL_14036, {f"{BASE}/14036/event14.html": html}), tmp_path)

    indice = json.loads((tmp_path / "jornadas" / "index.json").read_text(encoding="utf-8"))
    assert [e["id"] for e in indice] == ["14036", "14035"]
    datos = json.loads((tmp_path / "jornadas" / "14036.json").read_text(encoding="utf-8"))
    jose = next(a for p in datos["pruebas"] for g in p["grupos"] for a in g["atletas"] if a["dorsal"] == "144")
    assert jose["resultado"] == "3.10"
