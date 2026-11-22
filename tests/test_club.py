import json

import pytest

from fam.club import Club


def _cargar(tmp_path, datos):
    ruta = tmp_path / "club.json"
    ruta.write_text(json.dumps(datos), encoding="utf-8")
    return Club.cargar(ruta)


def test_sin_alcance_vale_todos(tmp_path):
    assert _cargar(tmp_path, {"nombres": ["Atletismo Moralzarzal"]}).alcance == "todos"


@pytest.mark.parametrize("alcance", ["club", "todos"])
def test_alcances_validos_se_cargan(tmp_path, alcance):
    club = _cargar(tmp_path, {"nombres": ["Atletismo Moralzarzal"], "alcance": alcance})
    assert club.alcance == alcance
    assert club.nombres == ["Atletismo Moralzarzal"]


def test_alcance_desconocido_da_error_claro(tmp_path):
    with pytest.raises(ValueError, match="alcance 'mios' no existe"):
        _cargar(tmp_path, {"nombres": ["Atletismo Moralzarzal"], "alcance": "mios"})


def test_alcance_club_sin_nombres_da_error_claro(tmp_path):
    with pytest.raises(ValueError, match="faltan los nombres del club"):
        _cargar(tmp_path, {"nombres": [], "alcance": "club"})
    with pytest.raises(ValueError, match="faltan los nombres del club"):
        _cargar(tmp_path, {"alcance": "club"})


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


def test_cargar_club_json_con_variantes(tmp_path):
    club = _cargar(tmp_path, {"nombres": ["Atletismo Moralzarzal", "At. Moralzarzal"]})
    assert club.nombres == ["Atletismo Moralzarzal", "At. Moralzarzal"]
