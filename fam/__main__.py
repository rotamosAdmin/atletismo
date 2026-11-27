"""Uso: python -m fam <url-del-indice-de-la-jornada> | --descubrir [--programado]"""

import argparse
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from . import avisos, descarga, pasada, reescritura
from .club import Club
from .lector import Descargador, UrlNoValida, extraer_jornada, validar_url
from .salida import (escribir_jornada, estado_jornada, fecha_de_convocatoria, jornadas_a_retirar,
                     problemas_privacidad, retirar_jornadas)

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


def informar_horarios(jornada):
    """Resumen de los horarios del PDF: grupos identificados, horas sustituidas, columnas que faltan y
    grupos sin horarios o con horas incompletas."""
    h = jornada.get("horarios") or {}
    if h.get("estado") == "ok":
        informe = h["informe"]
        pdf = h["url"].rsplit("/", 1)[-1].split("?")[0]
        print(f"  Horarios: {informe['identificados']} de {informe['total']} grupos identificados (PDF {pdf})")
        if informe["columnas_ausentes"]:
            avisar("AVISO: la tabla de la convocatoria no tiene las columnas de hora: "
                   f"{', '.join(informe['columnas_ausentes'])}")
        for g in informe["sustituidas"]:
            texto = f"{g['prueba']} - {g['grupo']}: {g['antes'] or '(sin hora)'} -> {g['despues']}"
            if g["propio"]:
                avisar(f"AVISO: hora de inicio sustituida por la de la convocatoria (grupo del club propio): "
                       f"{texto}")
            else:
                print(f"  Hora de inicio sustituida por la de la convocatoria: {texto}")
        for g in informe["sin_identificar"]:
            texto = f"{g['prueba']} - {g['grupo']}: {g['motivo']}"
            if g["propio"]:
                avisar(f"AVISO: sin horarios (grupo del club propio): {texto}")
            else:
                print(f"  Sin horarios: {texto}")
        for g in informe["incompletos"]:
            texto = f"{g['prueba']} - {g['grupo']}: {g['motivo']}"
            if g["propio"]:
                avisar(f"AVISO: horarios incompletos (grupo del club propio): {texto}")
            else:
                print(f"  Horarios incompletos: {texto}")
        for f in informe["filas_sin_grupo"]:
            print(f"  Fila del PDF sin grupo en la FAM: {f['prueba']} - {f['grupo']}")
    elif h.get("estado") == "error":
        print("  Horarios: ninguno (la jornada se publica sin ellos; verificar a mano)")
    else:
        print("  Horarios: el índice no enlaza ningún PDF")


def leer_jornada(url, dir_web, club, obtener):
    """Extrae la jornada de la FAM sin escribir nada (con la fecha de la convocatoria ya guardada, si la hay).

    Lanza ``UrlNoValida`` o el error de lectura."""
    anterior = fecha_de_convocatoria(dir_web, validar_url(url))
    return extraer_jornada(url, obtener=obtener, avisar=avisar, club=club, fecha_conocida=anterior)


def escribir_y_resumir(jornada, dir_web, club):
    """Escribe los datos públicos y el fichero compartible de la jornada y muestra el resumen.

    Devuelve los datos públicos, o None si con el alcance «club» no hay nada que publicar."""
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

    atletas = sum(len(g["atletas"]) for p in jornada["pruebas"] for g in p["grupos"])
    print(f"Jornada {jornada['id']}: {jornada['nombre']} ({estado}) - {jornada['fecha']}")
    print(f"  Pruebas leídas: {len(jornada['pruebas'])}, omitidas: {len(jornada['omitidas'])}, "
          f"atletas: {atletas}, reparaciones: {len(jornada['reparaciones'])}")
    for o in jornada["omitidas"]:
        print(f"  Omitida {o['evento']} ({o['descripcion']}): {o['motivo']}")
    informar_horarios(jornada)
    if publicos:
        publicados = sum(len(g["atletas"]) for p in publicos["pruebas"] for g in p["grupos"])
        print(f"  Publicado (alcance {club.alcance}): {len(publicos['pruebas'])} de {len(jornada['pruebas'])} "
              f"pruebas, {publicados} de {atletas} atletas")
        print(f"  Web: {dir_web / 'jornadas' / (jornada['id'] + '.json')}")
        print(f"  Fichero compartible: {ruta_descarga}")
    else:
        print(f"  Publicado (alcance {club.alcance}): nada (0 de {len(jornada['pruebas'])} pruebas, "
              f"0 de {atletas} atletas)")
    return publicos


def avisar_jornada(jornada, raiz, simular=False, sin_avisos=False, pruebas=False):
    """Avisos de una jornada ya publicada: a los clubes y, si fallan los horarios, al servicio técnico.

    Con ``pruebas`` todos van a la cuenta de pruebas. Un fallo de correo no cambia el resultado: la
    publicación ya está hecha."""
    if not sin_avisos:
        avisos.avisar_clubes(jornada, raiz, simular=simular, avisar=avisar, pruebas=pruebas)
    # El fallo de los horarios se comunica al servicio técnico aunque no haya clubes suscritos ni la jornada
    # esté en lista de salida; con --simular-avisos o --sin-avisos solo se muestra que se le habría avisado.
    avisos.avisar_soporte(jornada, raiz, simular=simular or sin_avisos,
                          motivo_sin_envio="sin avisos" if sin_avisos else "simulación", avisar=avisar,
                          pruebas=pruebas)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m fam", description="Extrae una jornada de la FAM.")
    ap.add_argument("url", nargs="?", help="URL .../resultadosDirecto/<id>/index.html")
    ap.add_argument("--descubrir", action="store_true",
                    help="modo automático: lee las jornadas de la portada de la FAM (sin indicar URL)")
    ap.add_argument("--programado", action="store_true",
                    help="con --descubrir, aplica el horario (jueves a domingo, 08:00-22:59) y la "
                         "frecuencia de lectura de las pasadas programadas")
    ap.add_argument("--informar-fallo", choices=sorted(pasada.CAUSAS_EXTERNAS),
                    help="avisa al servicio técnico de un fallo del modo automático ajeno a Python "
                         "(lo usa scripts/publicador.ps1)")
    ap.add_argument("--detalle", default="", help="con --informar-fallo, el texto del error")
    ap.add_argument("--raiz", default=str(RAIZ), help="carpeta del proyecto (por defecto, la del repo)")
    ap.add_argument("--pausa", type=float, default=1.0, help="segundos entre peticiones (por defecto 1)")
    ap.add_argument("--publicar", action="store_true",
                    help="tras extraer, hace un único commit de web/ y git push, "
                         "y envía los avisos por correo a los clubes de avisos.json")
    grupo_avisos = ap.add_mutually_exclusive_group()
    grupo_avisos.add_argument("--simular-avisos", action="store_true",
                              help="muestra a quién se enviaría el aviso, sin enviar nada "
                                   "(funciona también sin --publicar)")
    grupo_avisos.add_argument("--sin-avisos", action="store_true",
                              help="con --publicar, publica sin enviar avisos por correo")
    grupo_avisos.add_argument("--avisos-a-pruebas", action="store_true",
                              help="envía cada aviso, tal cual, solo a la cuenta de pruebas («pruebas» de "
                                   "correo.json), con su propio registro de envíos; funciona también sin "
                                   "--publicar")
    args = ap.parse_args(argv)
    raiz = Path(args.raiz)

    if sum(bool(x) for x in (args.url, args.descubrir, args.informar_fallo)) != 1:
        ap.error("indica una URL, --descubrir o --informar-fallo (solo uno)")
    if args.programado and not args.descubrir:
        ap.error("--programado solo vale con --descubrir")
    if args.informar_fallo:
        return pasada.informar_fallo(raiz, args.informar_fallo, args.detalle, simular=args.simular_avisos,
                                     avisar=avisar, pruebas=args.avisos_a_pruebas)

    # La configuración se valida antes de leer la FAM: si no es válida no se hace ni se modifica nada.
    try:
        club = Club.cargar(raiz / "club.json")
    except (OSError, ValueError) as e:
        print(f"ERROR: configuración del club no válida ({raiz / 'club.json'}): {e}. "
              "No se modifica ningún dato.", file=sys.stderr)
        return 2

    if args.descubrir:
        return pasada.ejecutar(
            raiz, club, obtener=Descargador(args.pausa), ahora=datetime.now(timezone.utc),
            programado=args.programado, publicar=args.publicar, simular=args.simular_avisos,
            sin_avisos=args.sin_avisos, pruebas=args.avisos_a_pruebas, operaciones=pasada.Operaciones(
                leer=leer_jornada, escribir=escribir_y_resumir, publicar=publicar,
                avisar_jornada=avisar_jornada, avisar=avisar))

    dir_web = raiz / "web"
    try:
        jornada = leer_jornada(args.url, dir_web, club, Descargador(args.pausa))
    except UrlNoValida as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2
    except Exception as e:
        print(f"ERROR: no se ha podido leer la jornada: {type(e).__name__}: {e}", file=sys.stderr)
        return 1

    if not jornada["pruebas"]:
        print("ERROR: no se ha podido leer ninguna prueba; no se modifica ningún dato.", file=sys.stderr)
        return 1

    publicos = escribir_y_resumir(jornada, dir_web, club)
    estado = publicos["estado"] if publicos else estado_jornada(jornada)
    mensaje = f"Jornada {jornada['id']}: {jornada['nombre']} ({estado})"
    _salida_actions(mensaje=mensaje, jornada=jornada["id"])
    codigo = publicar(raiz, mensaje, jornada["fecha"]) if args.publicar else 0
    # El aviso va después de publicar y solo si se ha publicado bien (también con "sin cambios").
    if codigo == 0 and (args.publicar or args.simular_avisos or args.avisos_a_pruebas):
        avisar_jornada(jornada, raiz, simular=args.simular_avisos, sin_avisos=args.sin_avisos,
                       pruebas=args.avisos_a_pruebas)
    return codigo


def publicar(raiz, mensaje, fecha_jornada=None):
    """Retira las jornadas de más de una semana, hace un commit único de web/ (si hay cambios) y push.

    Si hay jornadas retiradas, también se eliminan de todo el historial de git (ver reescritura.py).
    """
    web = raiz / "web"
    problemas = problemas_privacidad(web)
    if problemas:
        print("ERROR: no se publica; web/ contiene datos privados:", *problemas, sep="\n  ", file=sys.stderr)
        return 1

    def git(*a, comprobar=True):
        return subprocess.run(["git", *a], cwd=raiz, check=comprobar)

    # Las comprobaciones van antes de borrar nada: si fallan, no se ha modificado nada.
    retirar = jornadas_a_retirar(web, fecha_jornada)
    try:
        limpiar_historial = bool(retirar) or bool(reescritura.rutas_a_purgar(raiz))
        if limpiar_historial:
            rama, sha_remoto = reescritura.comprobar_previas(raiz)
    except reescritura.ReescrituraError as e:
        print(f"ERROR: no se publica: {e}. No se ha modificado nada.", file=sys.stderr)
        return 1

    if retirar:
        retirar_jornadas(web, retirar)
        print(f"Jornadas retiradas (7 o más días antes de la publicada): {', '.join(retirar)}")
    git("add", "web")
    hay_cambios = git("diff", "--cached", "--quiet", comprobar=False).returncode != 0
    if not hay_cambios and not limpiar_historial:
        print("Publicar: sin cambios, no se hace commit.")
        return 0
    try:
        if hay_cambios:
            git("commit", "-q", "-m", mensaje)
        rutas = reescritura.rutas_a_purgar(raiz) if limpiar_historial else []
        if rutas:
            reescritura.reescribir_y_subir(raiz, rama, sha_remoto, rutas)
        else:
            git("push", "-q")
    except subprocess.CalledProcessError as e:
        print(f"ERROR al publicar ({' '.join(e.cmd)}). Revisa git y vuelve a hacer 'git push'.", file=sys.stderr)
        return 1
    except reescritura.ReescrituraError as e:
        print(f"ERROR al retirar las jornadas antiguas del historial: {e}.", file=sys.stderr)
        return 1
    print(f"Publicado: {mensaje}. La web se actualizará en un par de minutos.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
