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
