"""Publicación con retirada de jornadas antiguas, sobre repos temporales con un remoto --bare local.

Nunca se toca el repo real ni su remoto. Requieren `git filter-repo` (pip install git-filter-repo).
"""

import copy
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from fam import __main__ as cli
from fam import reescritura
from fam.lector import extraer_jornada
from conftest import URL_14036, ObtenerFixtures
from pdfs_sinteticos import pdf_horarios

pytestmark = pytest.mark.skipif(not reescritura.filter_repo_instalado(Path(".")),
                                reason="git filter-repo no está instalado")

WEB = Path(__file__).resolve().parent.parent / "web"
NOMBRES = {"1": "Zoe Ficticia Pruebas", "2": "Ulises Inventado Ejemplo"}
FECHAS = {"1": "21/11/2026", "2": "22/11/2026"}


def git(cwd, *args, check=True):
    return subprocess.run(["git", *args], cwd=cwd, check=check, capture_output=True, text=True, encoding="utf-8")


def _jornada(web, id_, fecha, atleta):
    (web / "jornadas").mkdir(parents=True, exist_ok=True)
    (web / "descargas").mkdir(parents=True, exist_ok=True)
    (web / "jornadas" / f"{id_}.json").write_text(json.dumps({"id": id_, "atleta": atleta}), encoding="utf-8")
    (web / "descargas" / f"{id_}.html").write_text(f"<html>{atleta}</html>", encoding="utf-8")
    ruta = web / "jornadas" / "index.json"
    indice = json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else []
    indice = [e for e in indice if e["id"] != id_] + [{"id": id_, "fecha": fecha}]
    ruta.write_text(json.dumps(indice), encoding="utf-8")


@pytest.fixture
def entorno(tmp_path):
    """(repo, remoto): repo con las jornadas 1 (21/11) y 2 (22/11) ya publicadas en el remoto."""
    remoto = tmp_path / "remoto.git"
    git(tmp_path, "init", "-q", "--bare", "-b", "main", str(remoto))
    repo = tmp_path / "repo"
    git(tmp_path, "init", "-q", "-b", "main", str(repo))
    git(repo, "config", "user.name", "Prueba")
    git(repo, "config", "user.email", "prueba@ejemplo.es")
    git(repo, "remote", "add", "origin", str(remoto))
    (repo / "README.md").write_text("proyecto\n", encoding="utf-8")
    for i in ("1", "2"):
        _jornada(repo / "web", i, FECHAS[i], NOMBRES[i])
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", f"Jornada {i}")
    git(repo, "push", "-q", "-u", "origin", "main")
    return repo, remoto


def _historia(repo):
    return git(repo, "log", "--all", "-p").stdout


def _sha(repo, ref="HEAD"):
    return git(repo, "rev-parse", ref).stdout.strip()


def _remoto_clona(tmp, remoto, nombre="otro"):
    otro = tmp / nombre
    git(tmp, "clone", "-q", str(remoto), str(otro))
    git(otro, "config", "user.name", "Otro")
    git(otro, "config", "user.email", "otro@ejemplo.es")
    return otro


# --- sin jornadas que retirar ----------------------------------------------------------------------

def test_sin_jornadas_que_retirar_solo_hay_commit_y_push_normales(entorno):
    repo, remoto = entorno
    antes = _sha(repo)
    _jornada(repo / "web", "3", "22/11/2026", "Olga Imaginaria Muestra")
    assert cli.publicar(repo, "Jornada 3", "22/11/2026") == 0
    assert git(repo, "merge-base", "--is-ancestor", antes, "HEAD", check=False).returncode == 0
    assert _sha(repo) == _sha(remoto, "main")
    assert NOMBRES["1"] in _historia(repo) and NOMBRES["2"] in _historia(repo)


# --- retirada y reescritura -------------------------------------------------------------------------

def test_la_jornada_retirada_desaparece_de_todos_los_commits_local_y_remoto(entorno):
    repo, remoto = entorno
    antiguo = _sha(repo)
    _jornada(repo / "web", "3", "28/11/2026", "Olga Imaginaria Muestra")
    assert cli.publicar(repo, "Jornada 3", "28/11/2026") == 0

    assert not (repo / "web" / "jornadas" / "1.json").exists()
    assert not (repo / "web" / "descargas" / "1.html").exists()
    assert (repo / "web" / "jornadas" / "2.json").exists()  # 6 días: se conserva
    indice = json.loads((repo / "web" / "jornadas" / "index.json").read_text(encoding="utf-8"))
    assert sorted(e["id"] for e in indice) == ["2", "3"]

    for donde in (repo, remoto):
        historia = _historia(donde)
        assert NOMBRES["1"] not in historia
        assert NOMBRES["2"] in historia and "Olga Imaginaria Muestra" in historia
    assert _sha(repo) == _sha(remoto, "main")
    # el repo local ya no conserva ni el commit antiguo
    assert git(repo, "cat-file", "-e", antiguo, check=False).returncode != 0
    assert git(repo, "status", "--porcelain").stdout == ""
    assert (repo / "README.md").exists()


def test_el_resumen_nombra_las_jornadas_retiradas(entorno, capsys):
    repo, _ = entorno
    _jornada(repo / "web", "3", "28/11/2026", "Olga Imaginaria Muestra")
    assert cli.publicar(repo, "Jornada 3", "28/11/2026") == 0
    out = capsys.readouterr().out
    assert "Jornadas retiradas" in out and ": 1" in out


def test_python_m_fam_retira_al_publicar_pero_no_al_extraer(entorno, monkeypatch):
    repo, remoto = entorno
    jornada = extraer_jornada(URL_14036, obtener=ObtenerFixtures(), avisar=lambda m: None)
    jornada["fecha"] = "29/11/2026"  # 8 días después de la 1 (21/11) y 7 después de la 2 (22/11)
    monkeypatch.setattr(cli, "extraer_jornada", lambda *a, **k: jornada)
    monkeypatch.setattr(cli.descarga, "generar", lambda publicos, web: web / "descargas" / "x.html")
    (repo / "club.json").write_text('{"nombres": ["A.D. Sprint"]}', encoding="utf-8")
    git(repo, "add", "club.json")
    git(repo, "commit", "-q", "-m", "club")
    git(repo, "push", "-q")

    # sin --publicar no se borra nada
    assert cli.main([URL_14036, "--raiz", str(repo)]) == 0
    assert (repo / "web" / "jornadas" / "1.json").exists() and (repo / "web" / "jornadas" / "2.json").exists()

    assert cli.main([URL_14036, "--raiz", str(repo), "--publicar", "--sin-avisos"]) == 0
    assert not (repo / "web" / "jornadas" / "1.json").exists()
    assert not (repo / "web" / "jornadas" / "2.json").exists()
    assert (repo / "web" / "jornadas" / "14036.json").exists()
    for donde in (repo, remoto):
        assert NOMBRES["1"] not in _historia(donde) and NOMBRES["2"] not in _historia(donde)


def test_la_retencion_usa_la_fecha_de_la_convocatoria(entorno, monkeypatch):
    repo, _ = entorno
    # las páginas de la FAM indican el 22/11, con lo que no se retiraría nada; la convocatoria, el 28/11
    jornada = extraer_jornada(URL_14036, obtener=ObtenerFixtures(), avisar=lambda m: None,
                              obtener_bytes=lambda url: pdf_horarios([[]], portada=["DÍA: 28/11/2026"]))
    monkeypatch.setattr(cli, "extraer_jornada", lambda *a, **k: jornada)
    monkeypatch.setattr(cli.descarga, "generar", lambda publicos, web: web / "descargas" / "x.html")
    (repo / "club.json").write_text('{"nombres": ["A.D. Sprint"]}', encoding="utf-8")
    git(repo, "add", "club.json")
    git(repo, "commit", "-q", "-m", "club")
    git(repo, "push", "-q")

    assert cli.main([URL_14036, "--raiz", str(repo), "--publicar", "--sin-avisos"]) == 0
    assert not (repo / "web" / "jornadas" / "1.json").exists()  # 21/11: 7 días antes
    assert (repo / "web" / "jornadas" / "2.json").exists()  # 22/11: 6 días
    assert (repo / "web" / "jornadas" / "14036.json").exists()


# --- hora de los datos: relanzar sin cambios ---------------------------------------------------------

def test_relanzar_sin_cambios_no_crea_commit_y_un_cambio_de_la_web_conserva_la_hora(entorno, monkeypatch, capsys):
    repo, remoto = entorno
    for nombre in ("index.html", "style.css", "app.js"):
        shutil.copy(WEB / nombre, repo / "web" / nombre)
    (repo / "club.json").write_text('{"nombres": ["A.D. Sprint"]}', encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "web y club")
    git(repo, "push", "-q")
    base = extraer_jornada(URL_14036, obtener=ObtenerFixtures(), avisar=lambda m: None)
    base["fecha"] = "22/11/2026"  # nada que retirar

    def publicar_a_las(hora):
        jornada = {**copy.deepcopy(base), "extraido_en": hora}
        monkeypatch.setattr(cli, "extraer_jornada", lambda *a, **k: jornada)
        capsys.readouterr()
        assert cli.main([URL_14036, "--raiz", str(repo), "--publicar", "--sin-avisos"]) == 0
        assert _sha(repo) == _sha(remoto, "main")
        return capsys.readouterr().out

    def hora_guardada():
        return json.loads((repo / "web" / "jornadas" / "14036.json").read_text(encoding="utf-8"))["extraido_en"]

    publicar_a_las("2026-11-22T15:45:00+00:00")
    primero = _sha(repo)

    assert "Publicar: sin cambios, no se hace commit." in publicar_a_las("2026-11-22T17:00:00+00:00")
    assert _sha(repo) == primero and hora_guardada() == "2026-11-22T15:45:00+00:00"
    assert git(repo, "status", "--porcelain", "web").stdout == ""

    with open(repo / "web" / "app.js", "a", encoding="utf-8") as f:
        f.write("// cambio de presentación\n")
    publicar_a_las("2026-11-22T18:00:00+00:00")
    cambiados = git(repo, "diff", "--name-only", primero, "HEAD").stdout.split()
    assert sorted(cambiados) == ["web/app.js", "web/descargas/14036.html"]
    descarga = (repo / "web" / "descargas" / "14036.html").read_text(encoding="utf-8")
    assert "// cambio de presentación" in descarga and '"extraido_en":"2026-11-22T15:45:00+00:00"' in descarga
    assert hora_guardada() == "2026-11-22T15:45:00+00:00"


# --- comprobaciones previas -------------------------------------------------------------------------

def test_cambios_sin_guardar_fuera_de_web_detienen_la_publicacion(entorno, capsys):
    repo, remoto = entorno
    (repo / "README.md").write_text("modificado\n", encoding="utf-8")
    _jornada(repo / "web", "3", "28/11/2026", "Olga Imaginaria Muestra")
    antes, remoto_antes = _sha(repo), _sha(remoto, "main")

    assert cli.publicar(repo, "Jornada 3", "28/11/2026") == 1
    err = capsys.readouterr().err
    assert "cambios sin guardar" in err and "README.md" in err
    assert (repo / "web" / "jornadas" / "1.json").exists()  # no se ha retirado nada
    assert (repo / "README.md").read_text(encoding="utf-8") == "modificado\n"
    assert _sha(repo) == antes and _sha(remoto, "main") == remoto_antes


def test_si_el_remoto_va_por_delante_no_se_sube_nada(entorno, tmp_path, capsys):
    repo, remoto = entorno
    otro = _remoto_clona(tmp_path, remoto)
    (otro / "otro.txt").write_text("x", encoding="utf-8")
    git(otro, "add", "-A")
    git(otro, "commit", "-q", "-m", "commit ajeno")
    git(otro, "push", "-q")
    remoto_antes = _sha(remoto, "main")
    antes = _sha(repo)
    _jornada(repo / "web", "3", "28/11/2026", "Olga Imaginaria Muestra")

    assert cli.publicar(repo, "Jornada 3", "28/11/2026") == 1
    assert "remoto tiene commits" in capsys.readouterr().err
    assert (repo / "web" / "jornadas" / "1.json").exists()
    assert _sha(repo) == antes and _sha(remoto, "main") == remoto_antes


def test_sin_git_filter_repo_se_detiene_sin_tocar_nada(entorno, monkeypatch, capsys):
    repo, remoto = entorno
    monkeypatch.setattr(reescritura, "filter_repo_instalado", lambda raiz: False)
    antes, remoto_antes = _sha(repo), _sha(remoto, "main")
    _jornada(repo / "web", "3", "28/11/2026", "Olga Imaginaria Muestra")

    assert cli.publicar(repo, "Jornada 3", "28/11/2026") == 1
    err = capsys.readouterr().err
    assert "pip install git-filter-repo" in err and "No se ha modificado nada" in err
    assert (repo / "web" / "jornadas" / "1.json").exists()
    assert _sha(repo) == antes and _sha(remoto, "main") == remoto_antes


# --- fallos al subir --------------------------------------------------------------------------------

def test_push_rechazado_conserva_el_historial_y_no_pierde_datos_y_se_puede_reintentar(entorno, tmp_path,
                                                                                    monkeypatch, capsys):
    repo, remoto = entorno
    antes = _sha(repo)
    original = reescritura.comprobar_previas
    ajeno = {}

    def comprobar_y_que_el_remoto_avance(raiz):
        resultado = original(raiz)
        otro = _remoto_clona(tmp_path, remoto)  # el remoto avanza entre la comprobación y el push
        (otro / "otro.txt").write_text("x", encoding="utf-8")
        git(otro, "add", "-A")
        git(otro, "commit", "-q", "-m", "commit ajeno")
        git(otro, "push", "-q")
        ajeno["sha"] = _sha(otro)
        return resultado

    monkeypatch.setattr(reescritura, "comprobar_previas", comprobar_y_que_el_remoto_avance)
    _jornada(repo / "web", "3", "28/11/2026", "Olga Imaginaria Muestra")

    assert cli.publicar(repo, "Jornada 3", "28/11/2026") == 1
    assert "rechazado" in capsys.readouterr().err
    # el repo real conserva su historial anterior, solo con el commit normal añadido
    assert git(repo, "rev-parse", "HEAD~1").stdout.strip() == antes
    assert NOMBRES["1"] in _historia(repo)
    # no se pierde ningún dato nuevo y no se pisa lo que subió el otro ordenador
    assert (repo / "web" / "jornadas" / "3.json").exists()
    assert "Olga Imaginaria Muestra" in git(repo, "show", "HEAD:web/descargas/3.html").stdout
    assert _sha(remoto, "main") == ajeno["sha"]

    # reintento tras traer los cambios del remoto: aunque ya no haya jornadas "por retirar", el
    # historial pendiente se limpia
    monkeypatch.setattr(reescritura, "comprobar_previas", original)
    git(repo, "pull", "-q", "--rebase", "origin", "main")
    assert cli.publicar(repo, "Jornada 3", "28/11/2026") == 0
    for donde in (repo, remoto):
        assert NOMBRES["1"] not in _historia(donde)
        assert "Olga Imaginaria Muestra" in _historia(donde)
    assert (repo / "otro.txt").exists() and _sha(repo) == _sha(remoto, "main")
