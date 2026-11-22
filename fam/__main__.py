"""Uso: python -m fam <url-del-indice-de-la-jornada>"""

import argparse
import os
import subprocess
import sys
from pathlib import Path

from . import avisos, descarga, historial
from .club import Club
from .lector import Descargador, UrlNoValida, extraer_jornada
from .salida import escribir_jornada, estado_jornada, problemas_privacidad

RAIZ = Path(__file__).resolve().parent.parent
EN_ACTIONS = os.environ.get("GITHUB_ACTIONS") == "true"


def avisar(mensaje):
    if mensaje.startswith("AVISO: "):
        mensaje = ("::warning::" if EN_ACTIONS else "AVISO: ") + mensaje[len("AVISO: "):]
    print(mensaje, flush=True)


def _salida_actions(**valores):
    ruta = os.environ.get("GITHUB_OUTPUT")
    if ruta:
        with open(ruta, "a", encoding="utf-8") as f:
            for k, v in valores.items():
                f.write(f"{k}={v}\n")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m fam", description="Extrae una jornada de la FAM.")
    ap.add_argument("url", help="URL .../resultadosDirecto/<id>/index.html")
    ap.add_argument("--raiz", default=str(RAIZ), help="carpeta del proyecto (por defecto, la del repo)")
    ap.add_argument("--pausa", type=float, default=1.0, help="segundos entre peticiones (por defecto 1)")
    ap.add_argument("--publicar", action="store_true",
                    help="tras extraer, hace un único commit de web/ e historial/ y git push, "
                         "y envía los avisos por correo a los clubes de avisos.json")
    grupo_avisos = ap.add_mutually_exclusive_group()
    grupo_avisos.add_argument("--simular-avisos", action="store_true",
                              help="muestra a quién se enviaría el aviso, sin enviar nada "
                                   "(funciona también sin --publicar)")
    grupo_avisos.add_argument("--sin-avisos", action="store_true",
                              help="con --publicar, publica sin enviar avisos por correo")
    args = ap.parse_args(argv)
    raiz = Path(args.raiz)

    # La configuración se valida antes de leer la FAM: si no es válida no se hace ni se modifica nada.
    try:
        club = Club.cargar(raiz / "club.json")
    except (OSError, ValueError) as e:
        print(f"ERROR: configuración del club no válida ({raiz / 'club.json'}): {e}. "
              "No se modifica ningún dato.", file=sys.stderr)
        return 2

    try:
        jornada = extraer_jornada(args.url, obtener=Descargador(args.pausa), avisar=avisar)
    except UrlNoValida as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2
    except Exception as e:
        print(f"ERROR: no se ha podido leer la jornada: {type(e).__name__}: {e}", file=sys.stderr)
        return 1

    if not jornada["pruebas"]:
        print("ERROR: no se ha podido leer ninguna prueba; no se modifica ningún dato.", file=sys.stderr)
        return 1

    dir_web = raiz / "web"
    publicos = escribir_jornada(jornada, dir_web, club)
    ruta_descarga = descarga.generar(publicos, dir_web) if publicos else None
    estado = publicos["estado"] if publicos else estado_jornada(jornada)

    clubes = {a["club"] for p in jornada["pruebas"] for g in p["grupos"] for a in g["atletas"]}
    propios = sorted(c for c in clubes if club.es_propio(c))
    print(f"Club propio en la jornada: {', '.join(propios) or '(ninguno)'}")
    for c in club.parecidos(clubes):
        avisar(f"AVISO: el club {c!r} se parece al configurado en club.json pero no coincide.")
    if publicos is None:
        avisar(f"AVISO: el club no participa en la jornada {jornada['id']} y el alcance es 'club': "
               "no se publica ningún dato de esta jornada.")
    escritas = historial.actualizar(jornada, club, raiz / "historial" / "resultados.csv")

    atletas = sum(len(g["atletas"]) for p in jornada["pruebas"] for g in p["grupos"])
    print(f"Jornada {jornada['id']}: {jornada['nombre']} ({estado}) - {jornada['fecha']}")
    print(f"  Pruebas leídas: {len(jornada['pruebas'])}, omitidas: {len(jornada['omitidas'])}, "
          f"atletas: {atletas}, reparaciones: {len(jornada['reparaciones'])}")
    for o in jornada["omitidas"]:
        print(f"  Omitida {o['evento']} ({o['descripcion']}): {o['motivo']}")
    if publicos:
        publicados = sum(len(g["atletas"]) for p in publicos["pruebas"] for g in p["grupos"])
        print(f"  Publicado (alcance {club.alcance}): {len(publicos['pruebas'])} de {len(jornada['pruebas'])} "
              f"pruebas, {publicados} de {atletas} atletas")
        print(f"  Web: {dir_web / 'jornadas' / (jornada['id'] + '.json')}")
        print(f"  Fichero compartible: {ruta_descarga}")
    else:
        print(f"  Publicado (alcance {club.alcance}): nada (0 de {len(jornada['pruebas'])} pruebas, "
              f"0 de {atletas} atletas)")
    print(f"  Historial: {'sin cambios' if escritas is None else f'{escritas} filas del club'}")

    mensaje = f"Jornada {jornada['id']}: {jornada['nombre']} ({estado})"
    _salida_actions(mensaje=mensaje, jornada=jornada["id"])
    codigo = publicar(raiz, mensaje) if args.publicar else 0
    # El aviso va después de publicar y solo si se ha publicado bien (también con "sin cambios").
    # Un fallo de correo no cambia el código de salida: la publicación ya está hecha.
    if codigo == 0 and not args.sin_avisos and (args.publicar or args.simular_avisos):
        avisos.avisar_clubes(jornada, raiz, simular=args.simular_avisos, avisar=avisar)
    return codigo


def publicar(raiz, mensaje):
    """Commit único de web/ e historial/ (solo si hay cambios) y push."""
    problemas = problemas_privacidad(raiz / "web")
    if problemas:
        print("ERROR: no se publica; web/ contiene datos privados:", *problemas, sep="\n  ", file=sys.stderr)
        return 1

    def git(*a, comprobar=True):
        return subprocess.run(["git", *a], cwd=raiz, check=comprobar)

    git("add", "web", "historial")
    if git("diff", "--cached", "--quiet", comprobar=False).returncode == 0:
        print("Publicar: sin cambios, no se hace commit.")
        return 0
    try:
        git("commit", "-q", "-m", mensaje)
        git("push", "-q")
    except subprocess.CalledProcessError as e:
        print(f"ERROR al publicar ({' '.join(e.cmd)}). Revisa git y vuelve a hacer 'git push'.", file=sys.stderr)
        return 1
    print(f"Publicado: {mensaje}. La web se actualizará en un par de minutos.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
