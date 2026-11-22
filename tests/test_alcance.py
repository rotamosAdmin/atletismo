"""python -m fam con el alcance del club: configuración inválida y club que no participa."""

import json

import pytest

from fam import __main__ as cli
from fam.lector import extraer_jornada
from conftest import URL_14036, ObtenerFixtures


@pytest.fixture
def j14036():
    return extraer_jornada(URL_14036, obtener=ObtenerFixtures(), avisar=lambda m: None)


def _club_json(raiz, **datos):
    (raiz / "club.json").write_text(json.dumps(datos), encoding="utf-8")


def _lanzar(raiz):
    return cli.main([URL_14036, "--raiz", str(raiz)])


def _sin_leer_la_fam(monkeypatch, jornada=None):
    def extraer(*a, **k):
        if jornada is None:
            raise AssertionError("no se debe leer la FAM con una configuración inválida")
        return jornada
    monkeypatch.setattr(cli, "extraer_jornada", extraer)
    # En GitHub Actions los avisos salen como «::warning::»; aquí se comprueba el formato normal.
    monkeypatch.setattr(cli, "EN_ACTIONS", False)
    monkeypatch.setattr(cli.descarga, "generar", lambda publicos, web: web / "descargas" / "x.html")


@pytest.mark.parametrize("datos,fragmento", [
    ({"nombres": ["Atletismo Moralzarzal"], "alcance": "mios"}, "alcance 'mios' no existe"),
    ({"nombres": [], "alcance": "club"}, "faltan los nombres del club"),
])
def test_configuracion_invalida_termina_con_error_y_no_toca_nada(tmp_path, monkeypatch, capsys, datos, fragmento):
    _club_json(tmp_path, **datos)
    _sin_leer_la_fam(monkeypatch)
    assert _lanzar(tmp_path) == 2
    err = capsys.readouterr().err
    assert "ERROR" in err and fragmento in err
    assert [f.name for f in tmp_path.iterdir()] == ["club.json"]


def test_falta_club_json_termina_con_error(tmp_path, monkeypatch, capsys):
    _sin_leer_la_fam(monkeypatch)
    assert _lanzar(tmp_path) == 2
    assert "ERROR" in capsys.readouterr().err
    assert list(tmp_path.iterdir()) == []


def test_club_que_no_participa_avisa_y_no_publica_nada(tmp_path, monkeypatch, capsys, j14036):
    _club_json(tmp_path, nombres=["Atletismo Moralzarzal"], alcance="club")
    _sin_leer_la_fam(monkeypatch, j14036)
    assert _lanzar(tmp_path) == 0
    out = capsys.readouterr().out
    assert "AVISO" in out and "el club no participa" in out
    assert "Publicado (alcance club): nada" in out
    assert [f.name for f in tmp_path.iterdir()] == ["club.json"]


def test_club_que_participa_publica_solo_sus_atletas_y_resume(tmp_path, monkeypatch, capsys, j14036):
    _club_json(tmp_path, nombres=["A.D. Sprint"], alcance="club")
    _sin_leer_la_fam(monkeypatch, j14036)
    assert _lanzar(tmp_path) == 0
    out = capsys.readouterr().out
    publicados = json.loads((tmp_path / "web" / "jornadas" / "14036.json").read_text(encoding="utf-8"))
    clubes = {a["club"] for p in publicados["pruebas"] for g in p["grupos"] for a in g["atletas"]}
    assert clubes == {"A.D. Sprint"}
    assert "Publicado (alcance club): 1 de 1 pruebas" in out and " atletas" in out
    indice = json.loads((tmp_path / "web" / "jornadas" / "index.json").read_text(encoding="utf-8"))
    assert [e["id"] for e in indice] == ["14036"]
