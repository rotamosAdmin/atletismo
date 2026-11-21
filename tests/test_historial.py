import copy

from fam import historial
from fam.club import Club
from fam.historial import id_atleta, temporada
from fam.lector import extraer_jornada
from conftest import URL_14035, URL_14036, ObtenerFixtures

MORALZARZAL = Club(["Atletismo Moralzarzal", "At. Moralzarzal"])


def _extraer(url):
    return extraer_jornada(url, obtener=ObtenerFixtures(), avisar=lambda m: None)


# 4.1 club
def test_variantes_del_club():
    club = Club(["Atletismo Moralzarzal", "At. Moralzarzal"])
    assert club.es_propio("Atletismo Moralzarzal")
    assert club.es_propio("ATLETISMO MORALZARZAL")
    assert club.es_propio("At. Moralzarzal")
    assert club.es_propio("at moralzarzal")
    assert not club.es_propio("A.D. Sprint")
    solo_uno = Club(["Atletismo Moralzarzal"])
    assert not solo_uno.es_propio("At. Moralzarzal")


def test_clubes_parecidos():
    club = Club(["Atletismo Moralzarzal"])
    parecidos = club.parecidos(["Atletismo Moralzarzal", "At. Moralzarzal", "C.A. Moralzarzal Sierra",
                                "A.D. Sprint", "Atletismo Leganes"])
    assert parecidos == ["At. Moralzarzal", "C.A. Moralzarzal Sierra"]


def test_cargar_club_json(tmp_path):
    ruta = tmp_path / "club.json"
    ruta.write_text('{"nombres": ["Atletismo Moralzarzal", "At. Moralzarzal"]}', encoding="utf-8")
    assert Club.cargar(ruta).nombres == ["Atletismo Moralzarzal", "At. Moralzarzal"]


# 4.2 id_atleta y temporada
def test_id_atleta_acentos():
    assert id_atleta("Tonó Pogaze Geveno", "05/10/2017") == id_atleta("Tono Pogazé  Geveno ", "05/10/2017")
    assert id_atleta("Tonó Pogaze Geveno", "05/10/2017") != id_atleta("Tonó Pogaze Geveno", "28/04/2017")


def test_temporada_ano_natural():
    assert temporada("31/12/2025") == "2025"
    assert temporada("01/01/2026") == "2026"
    assert temporada("22/11/2026") == "2026"


def test_cambio_de_temporada_mismo_atleta(tmp_path):
    j1 = _extraer(URL_14035)
    j2 = copy.deepcopy(j1)
    j2["id"], j2["fecha"] = "99999", "10/01/2027"
    for p in j2["pruebas"]:
        p["fecha"] = "10/01/2027"
        for g in p["grupos"]:
            g["fecha"] = "10/01/2027"
            for a in g["atletas"]:
                a["dorsal"], a["licencia"] = "412", "M99999"
    ruta = tmp_path / "resultados.csv"
    historial.actualizar(j1, MORALZARZAL, ruta)
    historial.actualizar(j2, MORALZARZAL, ruta)
    filas = [f for f in historial.leer(ruta) if f["nombre"] == "Lorun Sotuzigo Pogaze"]
    assert {f["temporada"] for f in filas} == {"2026", "2027"}
    assert len({f["id_atleta"] for f in filas}) == 1


# 4.3 CSV
def test_historial_jornada_finalizada(tmp_path):
    ruta = tmp_path / "resultados.csv"
    n = historial.actualizar(_extraer(URL_14035), MORALZARZAL, ruta)
    filas = historial.leer(ruta)
    assert n == len(filas) > 0
    assert all(f["club"] == "Atletismo Moralzarzal" for f in filas)
    ines = next(f for f in filas if f["nombre"] == "Lorun Sotuzigo Pogaze")
    assert (ines["resultado"], ines["puesto"]) == ("DNS", "")
    alba = next(f for f in filas if f["nombre"] == "Renus Murivodir Neverarul" and f["evento"] == "event3")
    assert (alba["mi"], alba["resultado"], alba["temporada"], alba["grupo"]) == ("2:00.56", "1:48.76", "2026", "Serie 3")
    raw = ruta.read_bytes()
    assert raw.startswith(b"\xef\xbb\xbf")
    assert raw.splitlines()[0].decode("utf-8-sig").split(";") == historial.COLUMNAS


def test_sin_duplicados_al_repetir(tmp_path):
    ruta = tmp_path / "resultados.csv"
    historial.actualizar(_extraer(URL_14035), MORALZARZAL, ruta)
    primera = historial.leer(ruta)
    historial.actualizar(_extraer(URL_14035), MORALZARZAL, ruta)
    segunda = historial.leer(ruta)
    assert len(primera) == len(segunda)
    claves = [(f["jornada"], f["evento"], f["id_atleta"]) for f in segunda]
    assert len(claves) == len(set(claves))


def test_jornada_sin_resultados_no_modifica(tmp_path):
    ruta = tmp_path / "resultados.csv"
    historial.actualizar(_extraer(URL_14035), MORALZARZAL, ruta)
    antes = ruta.read_bytes()
    sprint = Club(["A.D. Sprint"])
    assert historial.actualizar(_extraer(URL_14036), sprint, ruta) is None
    assert ruta.read_bytes() == antes
    vacio = tmp_path / "vacio.csv"
    assert historial.actualizar(_extraer(URL_14036), sprint, vacio) is None
    assert not vacio.exists()
