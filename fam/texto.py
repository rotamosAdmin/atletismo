"""Utilidades de texto: reparación de caracteres rotos y normalización."""

import re
import unicodedata

VOCALES = "aeiouáéíóúüAEIOUÁÉÍÓÚÜ"
_ENYE_ROTA = re.compile(f"(?<=[{VOCALES}])��(?=[{VOCALES}])")


def reparar(texto, reparaciones=None):
    """Repara solo el caso evidente: '��' entre dos vocales -> 'ñ'.

    Si se pasa una lista ``reparaciones``, se añade una entrada por cada texto reparado.
    """
    if not texto or "�" not in texto:
        return texto

    def _sustituir(m):
        antes = m.string[m.start() - 1]
        despues = m.string[m.end()]
        return "Ñ" if antes.isupper() and despues.isupper() else "ñ"

    nuevo = _ENYE_ROTA.sub(_sustituir, texto)
    if nuevo != texto and reparaciones is not None:
        reparaciones.append({"original": texto, "reparado": nuevo})
    return nuevo


def normalizar(texto):
    """Quita acentos, mayúsculas y espacios sobrantes (para comparar nombres)."""
    if not texto:
        return ""
    sin_acentos = "".join(
        c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn"
    )
    return " ".join(sin_acentos.lower().split())


def normalizar_club(texto):
    """Como ``normalizar`` pero ignorando también la puntuación."""
    return " ".join(re.sub(r"[^\w\s]", " ", normalizar(texto)).split())
