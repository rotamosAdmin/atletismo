"""Pasada del modo automático sobre repos temporales con un remoto --bare local (nunca el repo real).

La FAM se sustituye por jornadas extraídas de las fixtures; leer, escribir y publicar son las operaciones
reales del lanzamiento con URL.
"""

import copy
import json
import subprocess
from datetime import datetime, timedelta

import pytest

from fam import __main__ as cli
from fam import automatico as a
from fam import pasada
from fam.club import Club
from fam.lector import extraer_jornada
from conftest import BASE, URL_14036, ObtenerFixtures

VIERNES = datetime(2026, 11, 27, 10, 0, tzinfo=a.MADRID)
HORARIOS_OK = {"estado": "ok", "url": "https://www.atletismomadrid.com/x.pdf",
               "informe": {"identificados": 0, "total": 0, "columnas_ausentes": [], "sustituidas": [],
                           "sin_identificar": [], "incompletos": [], "filas_sin_grupo": []}}
SECRETOS = {"servidor": "smtp.ejemplo.es", "puerto": 587, "usuario": "usuario-secreto",
            "contrasena": "clave-secreta", "remitente": "Remitente <remitente-secreto@ejemplo.es>"}


def git(cwd, *args, check=True):
    return subprocess.run(["git", *args], cwd=cwd, check=check, capture_output=True, text=True, encoding="utf-8")


def _sha(repo, ref="HEAD"):
    return git(repo, "rev-parse", ref).stdout.strip()


@pytest.fixture(scope="module")
def base():
    return extraer_jornada(URL_14036, obtener=ObtenerFixtures(), avisar=lambda m: None)


def jornada(base, id_, fecha, **cambios):
    j = copy.deepcopy(base)
    # Sin omitidas por defecto: las de la fixture (páginas no guardadas) harían dudosa cualquier lectura.
    j.update(id=id_, url=f"{BASE}/{id_}/index.html", fecha=fecha, nombre=f"Jornada {id_}", omitidas=[])
    j.update(cambios)
    return j


def portada(*jornadas):
    items = "".join(f"<li>{f[:5].replace('/', '.')} - <a href='images/stories/ficheros/eventos/resultadosDirecto/"
                    f"{i}/index.html'>J{i}</a> - Gallur</li>" for i, f in jornadas)
    return f"<h2>Result. en Directo</h2><div class='compt_circu_principal'><ul>{items}</ul></div>"


class Fam:
    """La FAM simulada: portada y jornadas (o excepciones) por id."""

    def __init__(self, html, jornadas):
        self.html, self.jornadas, self.leidas = html, dict(jornadas), []

    def __call__(self, url):  # obtener: solo la portada
        assert url == a.URL_PORTADA
        if isinstance(self.html, Exception):
            raise self.html
        return self.html

    def leer(self, url, dir_web, club, obtener):
        id_ = url.split("/")[-2]
        self.leidas.append(id_)
        valor = self.jornadas[id_]
        if isinstance(valor, Exception):
            raise valor
        return copy.deepcopy(valor)


@pytest.fixture
def repo(tmp_path, monkeypatch):
    remoto = tmp_path / "remoto.git"
    git(tmp_path, "init", "-q", "--bare", "-b", "main", str(remoto))
    repo = tmp_path / "repo"
    git(tmp_path, "init", "-q", "-b", "main", str(repo))
    git(repo, "config", "user.name", "Prueba")
    git(repo, "config", "user.email", "prueba@ejemplo.es")
    git(repo, "remote", "add", "origin", str(remoto))
    (repo / "club.json").write_text('{"nombres": ["A.D. Sprint"]}', encoding="utf-8")
    (repo / ".gitignore").write_text(".automatico/\ncorreo.json\n.avisos/\n", encoding="utf-8")
    (repo / "web").mkdir()
    (repo / "web" / "index.html").write_text("<html></html>", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "inicio")
    git(repo, "push", "-q", "-u", "origin", "main")
    monkeypatch.setattr(cli.descarga, "generar",
                        lambda publicos, web: (web / "descargas").mkdir(exist_ok=True)
                        or (web / "descargas" / f"{publicos['id']}.html").write_text(
                            json.dumps(publicos, sort_keys=True), encoding="utf-8"))
    return repo


class Registro:
    def __init__(self):
        self.avisos, self.correos = [], []

    def avisar_jornada(self, jornada, raiz, simular=False, sin_avisos=False, pruebas=False):
        self.avisos.append((jornada["id"], simular, sin_avisos))
        self.pruebas = pruebas

    def enviar(self, config, mensaje):
        self.correos.append(mensaje)


def pasar(repo, fam, registro, ahora=VIERNES, publicar=True, publicar_op=None, **kw):
    ops = pasada.Operaciones(leer=fam.leer, escribir=cli.escribir_y_resumir, publicar=publicar_op or cli.publicar,
                             avisar_jornada=registro.avisar_jornada, avisar=print)
    return pasada.ejecutar(repo, Club.cargar(repo / "club.json"), obtener=fam, ahora=ahora, operaciones=ops,
                           publicar=publicar, enviar=registro.enviar, **kw)


def _commits(repo):
    return git(repo, "log", "--format=%s").stdout.splitlines()


def _estado(repo):
    return json.loads((repo / ".automatico" / "estado.json").read_text(encoding="utf-8"))


def _soporte(repo, soporte=("tecnico@ejemplo.es",)):
    if not (repo / "club.json").exists():
        (repo / "club.json").write_text('{"nombres": ["A.D. Sprint"]}', encoding="utf-8")
    datos = {**SECRETOS, **({"soporte": list(soporte)} if soporte else {})}
    (repo / "correo.json").write_text(json.dumps(datos), encoding="utf-8")


# --- 2.2 la pasada ----------------------------------------------------------------------------------

def test_varias_jornadas_en_un_commit_y_despues_los_avisos(repo, base, capsys):
    fam = Fam(portada(("14037", "28/11"), ("14038", "29/11"), ("14035", "21/11")),
              {"14037": jornada(base, "14037", "28/11/2026"), "14038": jornada(base, "14038", "29/11/2026")})
    reg = Registro()
    assert pasar(repo, fam, reg) == 0
    assert _commits(repo)[0] == "Actualización automática: 14037, 14038"
    assert len(_commits(repo)) == 2 and _sha(repo) == _sha(repo / ".." / "remoto.git", "main")
    assert sorted(fam.leidas) == ["14037", "14038"]           # la del 21/11 ya no se sigue
    assert reg.avisos == [("14037", False, False), ("14038", False, False)]
    assert set(_estado(repo)["jornadas"]) == {"14037", "14038"}
    assert "14035 (21/11/2026): fuera de seguimiento" in capsys.readouterr().out


def test_pasada_sin_cambios_no_hace_commit(repo, base, capsys):
    j = jornada(base, "14037", "28/11/2026")
    fam = Fam(portada(("14037", "28/11")), {"14037": j})
    assert pasar(repo, fam, Registro()) == 0
    antes = _sha(repo)
    fam.jornadas["14037"] = {**j, "extraido_en": "2026-11-27T10:00:00+00:00"}   # misma jornada, otra hora
    capsys.readouterr()
    assert pasar(repo, fam, Registro(), ahora=VIERNES + timedelta(hours=1)) == 0
    assert _sha(repo) == antes and "sin cambios, no se hace commit" in capsys.readouterr().out
    assert git(repo, "status", "--porcelain").stdout == ""


def test_el_fallo_de_una_jornada_no_impide_las_demas(repo, base, capsys):
    fam = Fam(portada(("14037", "28/11"), ("14038", "29/11")),
              {"14037": OSError("403 Forbidden"), "14038": jornada(base, "14038", "29/11/2026")})
    reg = Registro()
    assert pasar(repo, fam, reg) == 0
    assert _commits(repo)[0] == "Actualización automática: 14038"
    assert reg.avisos == [("14038", False, False)]
    estado = _estado(repo)
    assert "14037" not in estado["jornadas"]                  # se vuelve a leer en la siguiente
    assert estado["fallos"]["jornada:14037"] == {"n": 1, "comunicado": False}
    assert "no se ha podido leer la jornada 14037" in capsys.readouterr().out


def test_push_fallido_no_avisa_y_se_reintenta(repo, base):
    _soporte(repo)
    fam = Fam(portada(("14037", "28/11")), {"14037": jornada(base, "14037", "28/11/2026")})
    reg = Registro()
    assert pasar(repo, fam, reg, publicar_op=lambda *a: 1) == 1
    assert reg.avisos == []
    estado = _estado(repo)
    assert estado["jornadas"] == {"14037": {"leida": None}}   # la lectura no cuenta: se repite
    assert estado["fallos"]["publicacion"]["comunicado"] is True
    assert len(reg.correos) == 1 and "publicacion" in reg.correos[0]["Subject"]
    # la siguiente pasada, una hora después, la vuelve a leer y publicar
    fam.leidas.clear()
    assert pasar(repo, fam, reg, ahora=VIERNES + timedelta(hours=1)) == 0
    assert fam.leidas == ["14037"] and reg.avisos == [("14037", False, False)]
    assert "publicacion" not in _estado(repo)["fallos"]


def test_simulacion_sin_efectos(repo, base, capsys):
    _soporte(repo)
    fam = Fam(portada(("14037", "28/11"), ("14050", "05/12")),
              {"14037": jornada(base, "14037", "28/11/2026"), "14050": jornada(base, "14050", "05/12/2026")})
    reg = Registro()
    antes = _sha(repo)
    assert pasar(repo, fam, reg, publicar=False, simular=True) == 0
    assert _sha(repo) == antes and reg.correos == []
    assert not (repo / ".automatico").exists()
    assert reg.avisos == [("14037", True, False)]
    out = capsys.readouterr().out
    assert "14050 (05/12/2026) aplazada: publicarla retiraría la jornada del 28/11/2026" in out


def test_python_m_fam_descubrir_simular(repo, base, monkeypatch, capsys):
    # python -m fam usa la hora real: la jornada es de hoy para que siempre esté en seguimiento
    hoy = a.hoy_en_madrid(datetime.now(a.MADRID))
    fam = Fam(portada(("14037", f"{hoy:%d/%m}")), {"14037": jornada(base, "14037", f"{hoy:%d/%m/%Y}")})
    monkeypatch.setattr(cli, "Descargador", lambda pausa: fam)
    monkeypatch.setattr(cli, "leer_jornada", fam.leer)
    monkeypatch.setattr(cli.avisos, "avisar_clubes", lambda *a, **k: print("avisos clubes simulados"))
    assert cli.main(["--descubrir", "--raiz", str(repo), "--simular-avisos"]) == 0
    out = capsys.readouterr().out
    assert "Leyendo la jornada 14037" in out and "avisos clubes simulados" in out
    assert not (repo / ".automatico").exists()


@pytest.mark.parametrize("argv", [[], ["--programado"], [URL_14036, "--descubrir"],
                                  [URL_14036, "--informar-fallo", "actualizacion"]])
def test_python_m_fam_modos_excluyentes(argv):
    with pytest.raises(SystemExit):
        cli.main(argv)


def test_programada_fuera_de_horario_no_hace_nada(repo, base):
    fam = Fam(RuntimeError("no debe leerse"), {})
    reg = Registro()
    martes = datetime(2026, 11, 24, 12, 0, tzinfo=a.MADRID)
    madrugada = datetime(2026, 11, 28, 2, 0, tzinfo=a.MADRID)
    for momento in (martes, madrugada):
        assert pasar(repo, fam, reg, ahora=momento, programado=True) == 0
    assert reg.avisos == [] and not (repo / ".automatico").exists()


def test_programada_lee_las_lejanas_menos_veces(repo, base):
    fam = Fam(portada(("14037", "28/11"), ("14038", "29/11")),
              {"14037": jornada(base, "14037", "28/11/2026"), "14038": jornada(base, "14038", "29/11/2026")})
    jueves = datetime(2026, 11, 26, 8, 0, tzinfo=a.MADRID)
    assert pasar(repo, fam, Registro(), ahora=jueves, programado=True) == 0
    assert sorted(fam.leidas) == ["14037", "14038"]
    fam.leidas.clear()
    assert pasar(repo, fam, Registro(), ahora=jueves + timedelta(hours=1), programado=True) == 0
    assert fam.leidas == []                                   # el sábado y el domingo aún son lejanas
    assert pasar(repo, fam, Registro(), ahora=jueves + timedelta(hours=6), programado=True) == 0
    assert sorted(fam.leidas) == ["14037", "14038"]


def test_fecha_distinta_en_la_lista(repo, base, capsys):
    fam = Fam(portada(("14268", "28/11")), {"14268": jornada(base, "14268", "02/12/2026")})
    assert pasar(repo, fam, Registro()) == 0
    assert "la portada indica el 28/11/2026 para la jornada 14268 y la jornada el 02/12/2026" in capsys.readouterr().out
    assert _estado(repo)["jornadas"]["14268"]["fecha"] == "02/12/2026"


def test_aplazada_hasta_que_la_anterior_deja_el_seguimiento(repo, base):
    fam = Fam(portada(("14037", "28/11"), ("14050", "05/12")),
              {"14037": jornada(base, "14037", "28/11/2026"), "14050": jornada(base, "14050", "05/12/2026")})
    assert pasar(repo, fam, Registro()) == 0
    assert _commits(repo)[0] == "Actualización automática: 14037"
    jueves = datetime(2026, 12, 3, 8, 0, tzinfo=a.MADRID)
    reg = Registro()
    if not cli.reescritura.filter_repo_instalado(repo):
        pytest.skip("git filter-repo no está instalado (la retirada lo necesita)")
    assert pasar(repo, fam, reg, ahora=jueves, programado=True) == 0
    assert _commits(repo)[0] == "Actualización automática: 14050"
    assert not (repo / "web" / "jornadas" / "14037.json").exists()   # retirada por la regla de siempre


def test_jornada_sin_atletas_del_club_no_aplaza(repo, base):
    (repo / "club.json").write_text('{"nombres": ["Club Inexistente"], "alcance": "club"}', encoding="utf-8")
    git(repo, "commit", "-qam", "club")
    git(repo, "push", "-q")
    otra = jornada(base, "14050", "05/12/2026")
    for p in otra["pruebas"]:
        for g in p["grupos"]:
            g["atletas"][0]["club"] = "Club Inexistente"
    fam = Fam(portada(("14037", "28/11"), ("14050", "05/12")),
              {"14037": jornada(base, "14037", "28/11/2026"), "14050": otra})
    assert pasar(repo, fam, Registro()) == 0
    assert _commits(repo)[0] == "Actualización automática: 14050"


# --- retención de lecturas dudosas --------------------------------------------------------------------

def test_fallo_de_una_sola_pasada_no_llega_a_la_web(repo, base):
    bien = jornada(base, "14037", "28/11/2026", horarios=HORARIOS_OK)
    mal = jornada(base, "14037", "28/11/2026", horarios={"estado": "error", "url": "x", "tipo": "descarga",
                                                         "mensaje": "404"})
    fam = Fam(portada(("14037", "28/11")), {"14037": bien})
    assert pasar(repo, fam, Registro()) == 0
    publicado = (repo / "web" / "jornadas" / "14037.json").read_text(encoding="utf-8")
    fam.jornadas["14037"] = mal
    reg = Registro()
    assert pasar(repo, fam, reg, ahora=VIERNES + timedelta(hours=1)) == 0
    assert reg.avisos == [] and (repo / "web" / "jornadas" / "14037.json").read_text(encoding="utf-8") == publicado
    assert _estado(repo)["jornadas"]["14037"]["retenciones"] == 1
    fam.jornadas["14037"] = bien
    assert pasar(repo, fam, reg, ahora=VIERNES + timedelta(hours=2)) == 0
    assert _estado(repo)["jornadas"]["14037"]["retenciones"] == 0
    assert '"horarios": "error"' not in (repo / "web" / "jornadas" / "14037.json").read_text(encoding="utf-8")


def test_fallo_persistente_se_publica_a_la_tercera(repo, base):
    bien = jornada(base, "14037", "28/11/2026", horarios=HORARIOS_OK)
    mal = jornada(base, "14037", "28/11/2026", horarios={"estado": "error", "url": "x", "tipo": "descarga",
                                                         "mensaje": "404"})
    fam = Fam(portada(("14037", "28/11")), {"14037": bien})
    assert pasar(repo, fam, Registro()) == 0
    fam.jornadas["14037"] = mal
    reg = Registro()
    for hora in (1, 2):
        assert pasar(repo, fam, reg, ahora=VIERNES + timedelta(hours=hora)) == 0
        assert reg.avisos == []
    assert pasar(repo, fam, reg, ahora=VIERNES + timedelta(hours=3)) == 0
    assert reg.avisos == [("14037", False, False)]
    datos = json.loads((repo / "web" / "jornadas" / "14037.json").read_text(encoding="utf-8"))
    assert datos["horarios"] == "error"


def test_prueba_sin_atletas_todavia_no_retiene(repo, base):
    j = jornada(base, "14037", "28/11/2026",
                omitidas=[{"evento": "event99", "descripcion": "Altura",
                           "motivo": "EstructuraDesconocida: La prueba aún no tiene atletas publicados"}])
    fam = Fam(portada(("14037", "28/11")), {"14037": j})
    reg = Registro()
    assert pasar(repo, fam, reg) == 0
    assert reg.avisos == [("14037", False, False)]


SIN_ATLETAS = "EstructuraDesconocida: La prueba aún no tiene atletas publicados"


def test_jornada_sin_listas_de_salida_no_es_un_fallo(repo, base, capsys):
    _soporte(repo)
    sin_listas = jornada(base, "14037", "28/11/2026", pruebas=[],
                         omitidas=[{"evento": f"event{n}", "descripcion": "60m", "motivo": SIN_ATLETAS}
                                   for n in (1, 2)])
    fam = Fam(portada(("14037", "28/11")), {"14037": sin_listas})
    reg = Registro()
    for hora in range(4):
        assert pasar(repo, fam, reg, ahora=VIERNES + timedelta(hours=hora)) == 0
    assert reg.correos == [] and reg.avisos == []
    assert fam.leidas == ["14037"] * 4                       # se relee en cada pasada
    estado = _estado(repo)
    assert "14037" not in estado["jornadas"] and "jornada:14037" not in estado["fallos"]
    salida = capsys.readouterr().out
    assert "sin listas de salida 14037; sin poder leer ninguna" in salida
    assert "no se ha podido leer la jornada" not in salida
    fam.jornadas["14037"] = jornada(base, "14037", "28/11/2026")   # la FAM publica las listas
    assert pasar(repo, fam, reg, ahora=VIERNES + timedelta(hours=4)) == 0
    assert reg.avisos == [("14037", False, False)] and "14037" in _estado(repo)["jornadas"]


def test_sin_listas_resuelve_un_fallo_ya_comunicado(tmp_path):
    _soporte(tmp_path)
    fam = Fam(portada(("14037", "28/11")), {"14037": OSError("403 Forbidden")})
    reg = Registro()
    for hora in range(3):
        assert pasar(tmp_path, fam, reg, ahora=VIERNES + timedelta(hours=hora)) == 0
    assert _estado(tmp_path)["fallos"]["jornada:14037"]["comunicado"]
    fam.jornadas["14037"] = {"id": "14037", "fecha": "28/11/2026", "pruebas": [],
                             "omitidas": [{"evento": "event1", "motivo": SIN_ATLETAS}]}
    assert pasar(tmp_path, fam, reg, ahora=VIERNES + timedelta(hours=3)) == 0
    assert "jornada:14037" not in _estado(tmp_path)["fallos"]


def test_sin_pruebas_por_otro_motivo_sigue_siendo_un_fallo(repo, base):
    j = jornada(base, "14037", "28/11/2026", pruebas=[],
                omitidas=[{"evento": "event1", "motivo": SIN_ATLETAS},
                          {"evento": "event2", "motivo": "EstructuraDesconocida: tabla sin columnas"}])
    fam = Fam(portada(("14037", "28/11")), {"14037": j})
    assert pasar(repo, fam, Registro()) == 0
    assert _estado(repo)["fallos"]["jornada:14037"] == {"n": 1, "comunicado": False}


@pytest.mark.parametrize("omitidas, esperado", [
    ([{"motivo": SIN_ATLETAS}, {"motivo": SIN_ATLETAS}], True),
    ([{"motivo": SIN_ATLETAS}, {"motivo": "otro"}], False),
    ([], False),
])
def test_sin_listas_de_salida(omitidas, esperado):
    assert a.sin_listas_de_salida({"pruebas": [], "omitidas": omitidas}) is esperado


# --- 2.3 estado ----------------------------------------------------------------------------------------

@pytest.mark.parametrize("contenido", [None, "esto no es JSON", "[]", '{"jornadas": 3, "fallos": []}'])
def test_estado_ausente_o_corrupto_es_vacio(tmp_path, contenido):
    if contenido is not None:
        (tmp_path / ".automatico").mkdir()
        (tmp_path / ".automatico" / "estado.json").write_text(contenido, encoding="utf-8")
    assert pasada.cargar_estado(tmp_path) == {"jornadas": {}, "fallos": {}, "fallos_pruebas": {}}


def test_estado_corrupto_no_impide_la_pasada(repo, base):
    (repo / ".automatico").mkdir()
    (repo / ".automatico" / "estado.json").write_text("{roto", encoding="utf-8")
    fam = Fam(portada(("14037", "28/11")), {"14037": jornada(base, "14037", "28/11/2026")})
    assert pasar(repo, fam, Registro()) == 0
    assert "14037" in _estado(repo)["jornadas"]


def test_automatico_esta_ignorado_por_git():
    from pathlib import Path
    assert ".automatico/" in (Path(__file__).resolve().parent.parent / ".gitignore").read_text(encoding="utf-8")


# --- 2.4 avisos técnicos ---------------------------------------------------------------------------------

def test_portada_no_reconocida_avisa_una_vez_y_otra_si_vuelve(tmp_path):
    _soporte(tmp_path)
    reg = Registro()
    sin_seccion = Fam("<h2>Noticias</h2><div></div>", {})
    for hora in range(3):
        assert pasar(tmp_path, sin_seccion, reg, ahora=VIERNES + timedelta(hours=hora)) == 1
    assert len(reg.correos) == 1 and "portada_no_reconocida" in reg.correos[0]["Subject"]
    assert pasar(tmp_path, Fam(portada(), {}), reg, ahora=VIERNES + timedelta(hours=3)) == 0   # lista vacía: bien
    assert _estado(tmp_path)["fallos"] == {}
    assert pasar(tmp_path, sin_seccion, reg, ahora=VIERNES + timedelta(hours=4)) == 1
    assert len(reg.correos) == 2


def test_portada_ilegible_avisa_a_la_tercera(tmp_path):
    _soporte(tmp_path)
    reg = Registro()
    fam = Fam(OSError("403 Forbidden"), {})
    for hora in range(4):
        assert pasar(tmp_path, fam, reg, ahora=VIERNES + timedelta(hours=hora)) == 1
        assert len(reg.correos) == (1 if hora >= 2 else 0)
    assert "portada" in reg.correos[0]["Subject"]


def test_jornada_ilegible_avisa_a_la_tercera(tmp_path):
    _soporte(tmp_path)
    (tmp_path / "club.json").write_text('{"nombres": ["A.D. Sprint"]}', encoding="utf-8")
    reg = Registro()
    fam = Fam(portada(("14037", "28/11")), {"14037": OSError("403 Forbidden")})
    for hora in range(4):
        assert pasar(tmp_path, fam, reg, ahora=VIERNES + timedelta(hours=hora)) == 0
    assert len(reg.correos) == 1 and "jornada 14037" in reg.correos[0]["Subject"]


def test_informar_fallo_de_actualizacion(tmp_path, monkeypatch, capsys):
    _soporte(tmp_path)
    reg = Registro()
    monkeypatch.setattr(cli.avisos.correo, "enviar", reg.enviar)
    argv = ["--informar-fallo", "actualizacion", "--detalle", "fatal: unable to access", "--raiz", str(tmp_path)]
    assert cli.main(argv) == 0
    assert cli.main(argv) == 0
    assert len(reg.correos) == 1 and "fatal: unable to access" in reg.correos[0].get_content()
    # una pasada que llega a ejecutarse demuestra que la actualización vuelve a funcionar
    (tmp_path / "club.json").write_text('{"nombres": ["A.D. Sprint"]}', encoding="utf-8")
    assert pasar(tmp_path, Fam(portada(), {}), Registro()) == 0
    assert cli.main(argv) == 0
    assert len(reg.correos) == 2


def test_sin_soporte_solo_queda_en_el_registro(tmp_path, capsys):
    _soporte(tmp_path, soporte=None)
    reg = Registro()
    assert pasar(tmp_path, Fam("<p>nada</p>", {}), reg) == 1
    assert reg.correos == []
    assert "no se avisa al servicio técnico" in capsys.readouterr().out
    assert _estado(tmp_path)["fallos"]["portada_no_reconocida"]["comunicado"] is True


def test_el_aviso_tecnico_no_lleva_atletas_ni_valores_de_correo(tmp_path, base):
    _soporte(tmp_path)
    reg = Registro()
    detalle = f"error con {SECRETOS['contrasena']} y {SECRETOS['usuario']}"
    pasada.informar_fallo(tmp_path, "actualizacion", detalle, enviar=reg.enviar)
    texto = reg.correos[0].as_string()
    for valor in ("clave-secreta", "usuario-secreto"):
        assert valor not in texto
    nombres = {a["nombre"] for p in base["pruebas"] for g in p["grupos"] for a in g["atletas"]}
    assert not any(n in texto for n in nombres)


def test_simulacion_no_envia_avisos_tecnicos(tmp_path, capsys):
    _soporte(tmp_path)
    reg = Registro()
    assert pasar(tmp_path, Fam("<p>nada</p>", {}), reg, publicar=False, simular=True) == 1
    assert reg.correos == [] and "Aviso técnico (simulación)" in capsys.readouterr().out
    assert not (tmp_path / ".automatico").exists()


# --- eventos con formato especial ---------------------------------------------------------------------

def portada_con_especial(*jornadas, especial=("14069", "28/11")):
    i, f = especial
    extra = (f"<li>{f[:5].replace('/', '.')} - <a href='images/stories/ficheros/eventos/resultadosDirecto/{i}/"
             f"index.php'>I Cross Ciudad de Alcorcón</a> - Alcorcón</li>")
    return portada(*jornadas).replace("</ul>", extra + "</ul>")


def _suscritos(repo):
    (repo / "avisos.json").write_text(json.dumps([
        {"nombres": ["A.D. Sprint"], "emails": ["sprint@ejemplo.es"]},
        {"nombres": ["Club Oculto"], "cco": ["oculto@ejemplo.es"]}]), encoding="utf-8")
    _soporte(repo)


def _indice(repo):
    return {e["id"]: e for e in json.loads((repo / "web" / "jornadas" / "index.json").read_text(encoding="utf-8"))}


def test_evento_especial_se_publica_sin_leerlo_y_avisa_a_todos_los_clubes(repo, base):
    _suscritos(repo)
    fam = Fam(portada_con_especial(("14037", "28/11")), {"14037": jornada(base, "14037", "28/11/2026")})
    reg = Registro()
    assert pasar(repo, fam, reg) == 0
    assert fam.leidas == ["14037"]                                     # el especial no se descarga
    assert _commits(repo)[0] == "Actualización automática: 14037, 14069"
    assert _indice(repo)["14069"] == {
        "id": "14069", "nombre": "I Cross Ciudad de Alcorcón", "lugar": "Alcorcón", "fecha": "28/11/2026",
        "especial": True, "fuente": f"{BASE}/14069/index.php"}
    assert not (repo / "web" / "jornadas" / "14069.json").exists()
    assert "14069" not in _estado(repo)["jornadas"]
    assert len(reg.correos) == 2
    visible, oculto = reg.correos
    assert visible["To"] == "sprint@ejemplo.es" and "Bcc" not in visible
    assert oculto["Bcc"] == "oculto@ejemplo.es" and "oculto" not in oculto["To"]
    assert visible["Subject"] == "I Cross Ciudad de Alcorcón (28/11/2026): evento con formato especial"
    texto = visible.get_content()
    assert f"{BASE}/14069/index.php" in texto and "formato distinto al habitual" in texto
    nombres = {x["nombre"] for p in base["pruebas"] for g in p["grupos"] for x in g["atletas"]}
    assert not any(n in visible.as_string() for n in nombres)
    for valor in ("clave-secreta", "usuario-secreto"):
        assert valor not in visible.as_string()


def test_evento_especial_sin_cambios_no_hace_commit_ni_repite_el_correo(repo, base, capsys):
    _suscritos(repo)
    fam = Fam(portada_con_especial(), {})
    reg = Registro()
    assert pasar(repo, fam, reg) == 0
    antes, correos = _sha(repo), len(reg.correos)
    capsys.readouterr()
    assert pasar(repo, fam, reg, ahora=VIERNES + timedelta(hours=1)) == 0
    assert _sha(repo) == antes and len(reg.correos) == correos == 2
    assert "Evento con formato especial 14069: sin cambios." in capsys.readouterr().out


def test_evento_especial_con_push_fallido_no_avisa(repo, base):
    _suscritos(repo)
    fam = Fam(portada_con_especial(), {})
    reg = Registro()
    assert pasar(repo, fam, reg, publicar_op=lambda *a: 1) == 1
    assert [m for m in reg.correos if "especial" in m["Subject"]] == []
    assert "14069" not in _estado(repo)["jornadas"]


def test_evento_especial_simulado_o_sin_avisos(repo, base, capsys):
    _suscritos(repo)
    fam = Fam(portada_con_especial(), {})
    reg = Registro()
    assert pasar(repo, fam, reg, publicar=False, simular=True) == 0
    assert reg.correos == [] and not (repo / ".avisos").exists()
    out = capsys.readouterr().out
    assert "se enviaría el evento especial 14069 a A.D. Sprint" in out and "Club Oculto" in out
    assert pasar(repo, fam, reg, sin_avisos=True) == 0
    assert reg.correos == [] and "evento especial" not in capsys.readouterr().out.replace("Evento con formato especial", "")


def test_evento_especial_fuera_de_seguimiento_o_aplazado(repo, base, capsys):
    fam = Fam(portada_con_especial(("14037", "28/11"), especial=("14069", "21/11")),
              {"14037": jornada(base, "14037", "28/11/2026")})
    assert pasar(repo, fam, Registro()) == 0
    assert "14069" not in _indice(repo)
    assert "14069 (21/11/2026): evento con formato especial fuera de seguimiento" in capsys.readouterr().out
    fam.html = portada_con_especial(("14037", "28/11"), especial=("14070", "05/12"))
    assert pasar(repo, fam, Registro(), ahora=VIERNES + timedelta(hours=1)) == 0
    assert "14070" not in _indice(repo)
    assert "14070 (05/12/2026) aplazada" in capsys.readouterr().out


def test_pasada_con_avisos_a_pruebas_sin_publicar(repo, base):
    _suscritos(repo)
    datos = json.loads((repo / "correo.json").read_text(encoding="utf-8"))
    (repo / "correo.json").write_text(json.dumps({**datos, "pruebas": ["pruebas@ejemplo.es"]}), encoding="utf-8")
    fam = Fam(portada_con_especial(("14037", "28/11")), {"14037": jornada(base, "14037", "28/11/2026")})
    reg = Registro()
    antes = _sha(repo)
    assert pasar(repo, fam, reg, publicar=False, pruebas=True) == 0
    assert _sha(repo) == antes and not (repo / ".automatico").exists()
    assert reg.avisos == [("14037", False, False)] and reg.pruebas is True
    assert len(reg.correos) == 2
    for m in reg.correos:
        assert m["To"] == "pruebas@ejemplo.es" and m["Bcc"] is None and m["Subject"].startswith("[PRUEBA · ")
    assert not (repo / ".avisos" / "enviados.json").exists()
