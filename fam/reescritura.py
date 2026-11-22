"""Retirada de las jornadas antiguas también del historial de git (con `git filter-repo`).

Borrar un fichero no limpia los commits anteriores. Para que los datos retirados no puedan
recuperarse, la reescritura se hace en un clon temporal y solo se aplica al repo real cuando el
push forzado ha salido bien; si algo falla antes, el repo real solo tiene un commit normal más.
"""

import shutil
import stat
import subprocess
import tempfile
from pathlib import Path

REMOTO = "origin"
CARPETAS_DATOS = ("web/jornadas", "web/descargas")


class ReescrituraError(Exception):
    """Motivo (en castellano) por el que no se puede o no se ha podido reescribir el historial."""


def _git(cwd, *args, check=True):
    try:
        return subprocess.run(["git", *args], cwd=cwd, check=check, capture_output=True,
                              text=True, encoding="utf-8")
    except FileNotFoundError as e:
        raise ReescrituraError("git no está instalado") from e
    except subprocess.CalledProcessError as e:
        detalle = (e.stderr or e.stdout or "").strip()
        raise ReescrituraError(f"falló 'git {' '.join(args)}'" + (f": {detalle}" if detalle else "")) from e


def _salida(proceso):
    return (proceso.stdout or "").strip()


def filter_repo_instalado(raiz):
    try:
        return subprocess.run(["git", "filter-repo", "--version"], cwd=raiz, capture_output=True,
                              text=True).returncode == 0
    except FileNotFoundError:
        return False


def rutas_a_purgar(raiz):
    """Ficheros de jornadas que existieron en algún commit y ya no están en el repo.

    Incluye las retiradas en una publicación anterior que no llegó a limpiarse del historial
    (p. ej. un push rechazado), de modo que reintentar sea siempre seguro.
    """
    historicas = _salida(_git(raiz, "log", "--all", "--no-renames", "--pretty=format:", "--name-only",
                              "--", *CARPETAS_DATOS)).splitlines()
    actuales = set(_salida(_git(raiz, "ls-files", "--", *CARPETAS_DATOS)).splitlines())
    return sorted({r for r in historicas if r.strip() and r not in actuales})


def comprobar_previas(raiz):
    """Comprueba que se puede reescribir sin riesgo; devuelve (rama, sha del remoto).

    Si algo falla lanza ReescrituraError sin haber modificado nada (salvo traer objetos del remoto).
    """
    if not filter_repo_instalado(raiz):
        raise ReescrituraError("falta 'git filter-repo' (instálalo con: pip install git-filter-repo, "
                               "y comprueba que 'git filter-repo --version' funciona)")
    rama = _salida(_git(raiz, "rev-parse", "--abbrev-ref", "HEAD"))
    if rama == "HEAD":
        raise ReescrituraError("el repositorio no está en ninguna rama")
    cambios = _salida(_git(raiz, "status", "--porcelain", "--untracked-files=no", "--", ".",
                           ":(exclude)web")).splitlines()
    if cambios:
        raise ReescrituraError("hay cambios sin guardar fuera de web/ (haz commit o descártalos):\n  "
                               + "\n  ".join(cambios))
    try:
        _git(raiz, "fetch", "-q", REMOTO)
    except ReescrituraError as e:
        raise ReescrituraError(f"no se ha podido consultar el remoto {REMOTO!r} ({e})") from e
    remota = f"{REMOTO}/{rama}"
    if _git(raiz, "rev-parse", "--verify", "-q", remota, check=False).returncode != 0:
        raise ReescrituraError(f"el remoto no tiene la rama {rama!r}: haz primero un 'git push' normal")
    sha_remoto = _salida(_git(raiz, "rev-parse", remota))
    if _git(raiz, "merge-base", "--is-ancestor", remota, "HEAD", check=False).returncode != 0:
        raise ReescrituraError(f"el remoto tiene commits que no están en este repositorio: "
                               f"trae los cambios primero (git pull --rebase {REMOTO} {rama})")
    return rama, sha_remoto


def _borrar(funcion, ruta, _):
    Path(ruta).chmod(stat.S_IWRITE)  # en Windows los ficheros de .git son de solo lectura
    funcion(ruta)


def reescribir_y_subir(raiz, rama, sha_remoto, rutas):
    """Elimina `rutas` de todo el historial y sube el resultado con un push forzado seguro.

    1. clon temporal donde se ejecuta `git filter-repo --invert-paths`;
    2. el repo real trae esa rama y la sube con `--force-with-lease` (solo si el remoto sigue en
       `sha_remoto`);
    3. solo si el push sale bien, el repo local adopta el historial nuevo y descarta el antiguo.

    Lanza ReescrituraError; el atributo `subido` indica si el push ya se hizo.
    """
    tmp = Path(tempfile.mkdtemp(prefix="fam-reescritura-"))
    try:
        clon = tmp / "clon"
        _git(raiz, "clone", "-q", "--no-local", "--single-branch", "--branch", rama, str(raiz), str(clon))
        args = ["filter-repo", "--invert-paths"]
        for ruta in rutas:
            args += ["--path", ruta]
        _git(clon, *args)
        _git(raiz, "fetch", "-q", str(clon), rama)
        nuevo = _salida(_git(raiz, "rev-parse", "FETCH_HEAD"))
        try:
            _git(raiz, "push", "-q", f"--force-with-lease={rama}:{sha_remoto}", REMOTO,
                 f"{nuevo}:refs/heads/{rama}")
        except ReescrituraError as e:
            raise ReescrituraError(f"el remoto ha rechazado el push ({e}). Tu repositorio conserva su "
                                   "historial anterior con el commit normal; trae los cambios del remoto "
                                   "y vuelve a lanzar --publicar") from e
        try:
            _git(raiz, "reset", "-q", "--hard", nuevo)
            _git(raiz, "reflog", "expire", "--expire=now", "--all")
            _git(raiz, "gc", "-q", "--prune=now")
        except ReescrituraError as e:
            err = ReescrituraError(f"el remoto ya está limpio, pero no se ha podido limpiar el repositorio "
                                   f"local ({e}). Ejecuta: git reset --hard {REMOTO}/{rama}; "
                                   "git reflog expire --expire=now --all; git gc --prune=now")
            err.subido = True
            raise err from e
    finally:
        shutil.rmtree(tmp, onerror=_borrar)
