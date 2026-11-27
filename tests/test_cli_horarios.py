"""python -m fam: resumen de los horarios del PDF en la salida de la ejecución."""

import json

import pytest

from fam import __main__ as cli
from fam.lector import extraer_jornada, leer_prueba
import pdfs_sinteticos
from conftest import URL_14036, ObtenerFixtures, leer_fixture
from pdfs_sinteticos import bloque, fila, pdf_horarios
from test_lector import fallo_404, pdf_con_dia, pdf_de_event14


def _lanzar(tmp_path, monkeypatch, obtener_bytes, club="Atletismo Moralzarzal", alcance="todos",
            en_actions=False):
    (tmp_path / "club.json").write_text(json.dumps({"nombres": [club], "alcance": alcance}), encoding="utf-8")

    def extraer(url, obtener=None, avisar=print, club=None, fecha_conocida=None):
        return extraer_jornada(url, obtener=ObtenerFixtures(), avisar=avisar,
                               obtener_bytes=obtener_bytes, club=club, fecha_conocida=fecha_conocida)

    monkeypatch.setattr(cli, "extraer_jornada", extraer)
    monkeypatch.setattr(cli, "EN_ACTIONS", en_actions)
    monkeypatch.setattr(cli.descarga, "generar", lambda publicos, web: web / "descargas" / "x.html")
    return cli.main([URL_14036, "--raiz", str(tmp_path)])


def test_resumen_con_todos_los_grupos_identificados(tmp_path, monkeypatch, capsys):
    assert _lanzar(tmp_path, monkeypatch, lambda url: pdf_de_event14()) == 0
    out = capsys.readouterr().out
    assert "Horarios: 6 de 6 grupos identificados (PDF modificado_jornadamenores_gallur_2026_11_22.pdf)" in out
    assert "Sin horarios:" not in out and "AVISO: sin horarios" not in out
    assert "orarios incompletos" not in out and "no tiene las columnas" not in out
    assert "no se han podido leer los horarios" not in out


def test_resumen_destaca_el_grupo_del_club_propio(tmp_path, monkeypatch, capsys):
    grupos = leer_prueba(leer_fixture("14036_event14.html"))
    club = grupos[0]["atletas"][0]["club"]
    horas = lambda inicio: {"calentamiento": ["09:00"], "camara": ["09:30"], "pista": ["09:35"], "inicio": [inicio]}
    filas = [fila(g["nombre"], horas(g["hora"] if i else "23:59"), ["Longitud Sub 10 Masculino"])
             for i, g in enumerate(grupos)]
    pdf = pdf_horarios([[bloque("cuatro", filas)]])
    assert _lanzar(tmp_path, monkeypatch, lambda url: pdf, club=club) == 0
    out = capsys.readouterr().out
    assert "Horarios: " in out and " de 6 grupos identificados" in out
    # el grupo A tiene atletas del club propio: se avisa; los demás de ese club (si los hay) también
    assert "AVISO: sin horarios (grupo del club propio): Longitud Sub 10 Masculino - Grupo A: " in out
    assert "no coincide con el de la FAM (10:30)" in out


@pytest.mark.parametrize("en_actions,prefijo", [(False, "AVISO: "), (True, "::warning::")])
def test_resumen_de_las_horas_sustituidas_destacando_el_club_propio(tmp_path, monkeypatch, capsys,
                                                                    en_actions, prefijo):
    grupos = leer_prueba(leer_fixture("14036_event14.html"))
    clubes = [{a["club"] for a in g["atletas"]} for g in grupos]
    club = sorted(clubes[0] - clubes[1])[0]          # compite en el grupo A y no en el B
    # la FAM publica como inicio la hora de acceso: en la convocatoria se empieza 30 minutos después
    filas = [fila(g["nombre"], {"acceso": [g["hora"]], "inicio": ["23:59"]}, ["Longitud Sub 10 Masculino"])
             for g in grupos]
    pdf = pdf_horarios([[bloque("dos", filas)]])
    assert _lanzar(tmp_path, monkeypatch, lambda url: pdf, club=club, en_actions=en_actions) == 0
    out = capsys.readouterr().out
    assert "Horarios: 6 de 6 grupos identificados" in out
    texto = "Longitud Sub 10 Masculino - Grupo {}: {} -> 23:59"
    assert (f"{prefijo}hora de inicio sustituida por la de la convocatoria (grupo del club propio): "
            + texto.format("A", grupos[0]["hora"])) in out
    assert ("  Hora de inicio sustituida por la de la convocatoria: "
            + texto.format("B", grupos[1]["hora"])) in out


@pytest.mark.parametrize("en_actions,prefijo", [(False, "AVISO: "), (True, "::warning::")])
def test_resumen_de_columnas_ausentes_y_horarios_incompletos(tmp_path, monkeypatch, capsys,
                                                             en_actions, prefijo):
    grupos = leer_prueba(leer_fixture("14036_event14.html"))
    clubes = [{a["club"] for a in g["atletas"]} for g in grupos]
    club = sorted(clubes[0] - clubes[1])[0]          # compite en el grupo A y no en el B
    columnas, cabeceras = pdfs_sinteticos.PLANTILLAS["cuatro"]
    x0, x1 = columnas["pista"]
    monkeypatch.setitem(pdfs_sinteticos.PLANTILLAS, "cuatro",                           # sin columna de pista
                        ({k: v for k, v in columnas.items() if k != "pista"},
                         [c for c in cabeceras if not x0 <= c[0] < x1]))
    filas = [fila(g["nombre"], {"calentamiento": ["08:00", "08:10"], "camara": ["09:30"],
                                "inicio": [g["hora"]]}, ["Longitud Sub 10 Masculino"]) for g in grupos]
    pdf = pdf_horarios([[bloque("cuatro", filas)]])
    assert _lanzar(tmp_path, monkeypatch, lambda url: pdf, club=club, en_actions=en_actions) == 0
    out = capsys.readouterr().out
    assert "Horarios: 6 de 6 grupos identificados" in out
    assert f"{prefijo}la tabla de la convocatoria no tiene las columnas de hora: pista" in out
    motivo = ": celda de calentamiento con varios valores (08:00, 08:10)"
    assert (f"{prefijo}horarios incompletos (grupo del club propio): Longitud Sub 10 Masculino - Grupo A"
            + motivo) in out
    assert "  Horarios incompletos: Longitud Sub 10 Masculino - Grupo B" + motivo in out


def test_resumen_si_el_pdf_da_404_se_publica_igualmente(tmp_path, monkeypatch, capsys):
    def fallo(url):
        raise OSError("404 Client Error: Not Found")

    assert _lanzar(tmp_path, monkeypatch, fallo) == 0
    captured = capsys.readouterr()
    assert "AVISO: no se han podido leer los horarios (descarga): OSError: 404 Client Error" in captured.out
    assert "Horarios: ninguno (la jornada se publica sin ellos; verificar a mano)" in captured.out
    assert (tmp_path / "web" / "jornadas" / "14036.json").exists()


def test_la_fecha_de_la_convocatoria_se_conserva_si_despues_el_pdf_da_404(tmp_path, monkeypatch, capsys):
    ruta = tmp_path / "web" / "jornadas" / "14036.json"
    assert _lanzar(tmp_path, monkeypatch, lambda url: pdf_con_dia("28/11/2026")) == 0
    primera = json.loads(ruta.read_text(encoding="utf-8"))
    assert (primera["fecha"], primera["fecha_convocatoria"]) == ("28/11/2026", True)
    aviso = "AVISO: la convocatoria indica el 28/11/2026 y las páginas de la FAM el 22/11/2026"
    assert aviso in capsys.readouterr().out

    for _ in range(2):  # la fecha conservada se sigue recordando en las ejecuciones siguientes
        assert _lanzar(tmp_path, monkeypatch, fallo_404) == 0
        datos = json.loads(ruta.read_text(encoding="utf-8"))
        assert (datos["fecha"], datos["fecha_convocatoria"]) == ("28/11/2026", True)
        assert {p["fecha"] for p in datos["pruebas"]} == {"28/11/2026"}
        assert "se conserva la leída de ella anteriormente (28/11/2026)" in capsys.readouterr().out
    indice = json.loads((tmp_path / "web" / "jornadas" / "index.json").read_text(encoding="utf-8"))
    assert [e["fecha"] for e in indice] == ["28/11/2026"]


@pytest.mark.parametrize("contenido", [
    "esto no es JSON",
    '{"fecha": "28/11/2026"}',                                     # no procede de la convocatoria
    '{"fecha": "mañana", "fecha_convocatoria": true}',
    "[]",
])
def test_un_json_anterior_sin_fecha_de_convocatoria_valida_no_se_usa(tmp_path, monkeypatch, contenido):
    ruta = tmp_path / "web" / "jornadas" / "14036.json"
    ruta.parent.mkdir(parents=True)
    ruta.write_text(contenido, encoding="utf-8")
    assert _lanzar(tmp_path, monkeypatch, fallo_404) == 0
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    assert datos["fecha"] == "22/11/2026" and "fecha_convocatoria" not in datos


def test_resumen_sin_enlace_al_pdf(tmp_path, monkeypatch, capsys):
    assert _lanzar(tmp_path, monkeypatch, None) == 0
    assert "Horarios: el índice no enlaza ningún PDF" in capsys.readouterr().out


def test_resumen_filas_del_pdf_sin_grupo(tmp_path, monkeypatch, capsys):
    filas = [fila("Grupo Z", {"calentamiento": ["09:00"], "camara": ["09:30"], "pista": ["09:35"],
                              "inicio": ["10:00"]}, ["Prueba inexistente"])]
    pdf = pdf_horarios([[bloque("cuatro", filas)]])
    assert _lanzar(tmp_path, monkeypatch, lambda url: pdf) == 0
    assert "Fila del PDF sin grupo en la FAM: Prueba inexistente - Grupo Z" in capsys.readouterr().out
