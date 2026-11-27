"""Reglas de seguridad del workflow «Publicar jornada», comprobadas sobre su texto.

Ese workflow se ejecuta en un runner autoalojado (el portátil de casa): un cambio descuidado aquí
equivale a ejecutar código ajeno en esa máquina. No se usa un parser de YAML para no añadir dependencias.
"""

import re
from pathlib import Path

PUBLICAR = Path(__file__).resolve().parent.parent / ".github" / "workflows" / "publicar.yml"

INTERPOLACION_ENTRADA = re.compile(r"\$\{\{[^}]*\b(inputs|github\.event\.inputs)\b")


def _sangria(linea):
    return len(linea) - len(linea.lstrip(" "))


def disparadores(texto):
    """Claves directas del bloque `on:` (sin comentarios)."""
    lineas = texto.splitlines()
    inicio = next(i for i, l in enumerate(lineas) if re.match(r"on:\s*$", l))
    claves = []
    for l in lineas[inicio + 1:]:
        if l.strip() == "" or l.lstrip().startswith("#"):
            continue
        if _sangria(l) == 0:
            break
        if _sangria(l) == 2:
            claves.append(l.strip().rstrip(":"))
    return claves


def bloques_run(texto):
    """Contenido de cada `run:` (en una línea o en bloque `|` / `>`)."""
    lineas = texto.splitlines()
    bloques = []
    for i, l in enumerate(lineas):
        m = re.match(r"(\s*)(?:- )?run:\s*(.*)$", l)
        if not m:
            continue
        resto = m.group(2).strip()
        if not re.match(r"^[|>][+-]?\d*$", resto):
            bloques.append(resto)
            continue
        base = len(m.group(1))
        cuerpo = []
        for siguiente in lineas[i + 1:]:
            if siguiente.strip() and _sangria(siguiente) <= base:
                break
            cuerpo.append(siguiente)
        bloques.append("\n".join(cuerpo))
    return bloques


def bloque_job(texto, nombre):
    """Líneas del job `nombre` (hijo directo de `jobs:`)."""
    lineas = texto.splitlines()
    inicio = next(i for i, l in enumerate(lineas) if re.match(rf"  {re.escape(nombre)}:\s*$", l))
    fin = len(lineas)
    for i in range(inicio + 1, len(lineas)):
        if lineas[i].strip() and not lineas[i].lstrip().startswith("#") and _sangria(lineas[i]) <= 2:
            fin = i
            break
    return "\n".join(lineas[inicio:fin])


def test_unico_disparador_es_workflow_dispatch():
    assert disparadores(PUBLICAR.read_text(encoding="utf-8")) == ["workflow_dispatch"]


def test_ningun_run_interpola_las_entradas():
    bloques = bloques_run(PUBLICAR.read_text(encoding="utf-8"))
    assert bloques, "no se encontró ningún bloque run:"
    for bloque in bloques:
        assert not INTERPOLACION_ENTRADA.search(bloque), f"entrada interpolada dentro de run:\n{bloque}"


def test_publicar_usa_el_runner_publicador_y_espera_a_comprobar():
    job = bloque_job(PUBLICAR.read_text(encoding="utf-8"), "publicar")
    assert re.search(r"runs-on:.*\bpublicador\b", job)
    assert re.search(r"needs:\s*comprobar\b", job)


def test_publicar_llama_al_script_del_publicador():
    """El job usa el mismo script que la tarea programada (y su mutex), no sus propios pasos de git y pip."""
    job = bloque_job(PUBLICAR.read_text(encoding="utf-8"), "publicar")
    runs = "\n".join(bloques_run(job))
    assert re.search(r"^\s*& \.\\scripts\\publicador\.ps1 -Id \$env:ID\b", runs, re.M)
    assert not re.search(r"\bgit (reset|clean|fetch)\b|pip install|python -m fam", runs)
    assert (PUBLICAR.parent.parent.parent / "scripts" / "publicador.ps1").exists()


def test_avisos_se_eligen_en_un_desplegable_con_produccion_por_defecto():
    texto = PUBLICAR.read_text(encoding="utf-8")
    entrada = re.search(r"^      avisos:\n((?:        .*\n)+)", texto, re.M)
    assert entrada, "falta la entrada «avisos»"
    bloque = entrada.group(1)
    assert re.search(r"type: choice", bloque) and re.search(r"default: produccion\b", bloque)
    assert re.findall(r"^          - (\w+)$", bloque, re.M) == ["produccion", "pruebas", "simular", "ninguno"]
    assert "simular_avisos" not in texto and "sin_avisos" not in texto
    # cada opción (salvo producción) llega al script como su parámetro
    runs = "\n".join(bloques_run(bloque_job(texto, "publicar")))
    for opcion, parametro in (("pruebas", "AvisosAPruebas"), ("simular", "SimularAvisos"), ("ninguno", "SinAvisos")):
        assert re.search(rf"{opcion} = '{parametro}'", runs)
        assert f"[switch]${parametro}" in (PUBLICAR.parent.parent.parent / "scripts" / "publicador.ps1").read_text(encoding="utf-8")


# Comprobación de los propios verificadores: deben detectar lo que vigilan.

def test_detecta_entrada_interpolada_en_run():
    malo = 'jobs:\n  a:\n    steps:\n      - run: echo ${{ inputs.id }}\n      - run: |\n          echo "${{ github.event.inputs.id }}"\n'
    bloques = bloques_run(malo)
    assert len(bloques) == 2
    assert all(INTERPOLACION_ENTRADA.search(b) for b in bloques)


def test_acepta_entrada_por_env():
    bueno = 'jobs:\n  a:\n    steps:\n      - env:\n          ID: ${{ inputs.id }}\n        run: |\n          echo "$ID"\n'
    assert not any(INTERPOLACION_ENTRADA.search(b) for b in bloques_run(bueno))


def test_detecta_otro_disparador():
    assert disparadores("on:\n  workflow_dispatch:\n  pull_request:\n\njobs:\n") == ["workflow_dispatch", "pull_request"]
