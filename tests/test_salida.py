import copy
import json

from fam.club import Club
from fam.lector import extraer_jornada
from fam.salida import datos_publicos, escribir_jornada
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


# --- alcance de los datos publicados -----------------------------------------------------------------

SPRINT = Club(["A.D. Sprint"], "club")
MORALZARZAL = Club(["Atletismo Moralzarzal"], "club")


def _atletas(jornada):
    return [a for p in jornada["pruebas"] for g in p["grupos"] for a in g["atletas"]]


def test_alcance_club_deja_solo_el_club_propio():
    j = _extraer(URL_14036)
    assert len({a["club"] for a in _atletas(j)}) > 1
    publicos = datos_publicos(j, SPRINT)
    assert {a["club"] for a in _atletas(publicos)} == {"A.D. Sprint"}
    assert len(_atletas(publicos)) == len([a for a in _atletas(j) if a["club"] == "A.D. Sprint"])


def test_alcance_todos_lo_deja_todo():
    j = _extraer(URL_14036)
    for club in (None, Club(["A.D. Sprint"], "todos"), Club(["A.D. Sprint"])):
        publicos = datos_publicos(j, club)
        assert len(_atletas(publicos)) == len(_atletas(j))
        assert {a["club"] for a in _atletas(publicos)} == {a["club"] for a in _atletas(j)}


def test_pruebas_y_grupos_sin_atletas_del_club_desaparecen():
    j = _extraer(URL_14036)
    [grupo_sprint] = [g["nombre"] for g in j["pruebas"][0]["grupos"]
                      if any(a["club"] == "A.D. Sprint" for a in g["atletas"])]
    publicos = datos_publicos(j, SPRINT)
    assert [g["nombre"] for g in publicos["pruebas"][0]["grupos"]] == [grupo_sprint]

    j35 = _extraer(URL_14035)
    publicos35 = datos_publicos(j35, MORALZARZAL)
    assert len(publicos35["pruebas"]) == 2
    series = {g["nombre"] for p in publicos35["pruebas"] if p["evento"] == "event3" for g in p["grupos"]}
    assert series == {"Serie 2", "Serie 3", "Serie 4"}  # la Serie 1 no tiene atletas del club

    # una prueba sin ningún atleta del club se elimina entera
    j["pruebas"].append(copy.deepcopy(j35["pruebas"][0]))
    assert len(datos_publicos(j, SPRINT)["pruebas"]) == 1


def test_no_se_modifica_la_jornada_completa():
    j = _extraer(URL_14036)
    antes = copy.deepcopy(j)
    datos_publicos(j, SPRINT)
    assert j == antes


def test_estado_se_calcula_sobre_la_jornada_completa():
    j = _extraer(URL_14036)
    base = j["pruebas"][0]
    del_club = copy.deepcopy(base)
    del_club["estado"] = "Finalizado"
    for g in del_club["grupos"]:
        g["atletas"] = [a for a in g["atletas"] if a["club"] == "A.D. Sprint"]
    de_otros = copy.deepcopy(base)
    for g in de_otros["grupos"]:
        g["atletas"] = [a for a in g["atletas"] if a["club"] != "A.D. Sprint"]
    j["pruebas"] = [del_club, de_otros]

    publicos = datos_publicos(j, SPRINT)
    assert len(publicos["pruebas"]) == 1 and publicos["pruebas"][0]["estado"] == "Finalizado"
    assert publicos["estado"] == "En curso"


def test_escribir_jornada_con_alcance_club_no_publica_otros_clubes(tmp_path):
    escribir_jornada(_extraer(URL_14036), tmp_path, SPRINT)
    texto = (tmp_path / "jornadas" / "14036.json").read_text(encoding="utf-8")
    assert "A.D. Sprint" in texto and "A.A. Valdemoro" not in texto and "Mostoles" not in texto


def test_escribir_jornada_sin_participacion_no_escribe_nada(tmp_path):
    assert escribir_jornada(_extraer(URL_14036), tmp_path, MORALZARZAL) is None
    assert list(tmp_path.iterdir()) == []
