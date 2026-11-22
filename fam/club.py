"""Configuración del club propio (club.json) y comparación de nombres de club."""

import json
from difflib import SequenceMatcher
from pathlib import Path

from .texto import normalizar_club

PALABRAS_GENERICAS = {
    "atletismo", "atletico", "at", "club", "c", "a", "ad", "d", "cd", "de", "del", "la",
    "el", "los", "las", "y", "madrid", "escuela", "e", "asociacion", "deportiva", "agrupacion",
}


ALCANCE_CLUB = "club"
ALCANCE_TODOS = "todos"
ALCANCES = (ALCANCE_CLUB, ALCANCE_TODOS)


class Club:
    def __init__(self, nombres, alcance=ALCANCE_TODOS):
        if alcance not in ALCANCES:
            raise ValueError(
                f"club.json: el alcance {alcance!r} no existe; use {' o '.join(repr(a) for a in ALCANCES)}")
        self.alcance = alcance
        self.nombres = [n for n in nombres if n and n.strip()]
        if not self.nombres:
            raise ValueError("club.json debe contener al menos un nombre en 'nombres'"
                             + (" (faltan los nombres del club; el alcance 'club' los necesita)"
                                if alcance == ALCANCE_CLUB else ""))
        self._normalizados = {normalizar_club(n) for n in self.nombres}

    @classmethod
    def cargar(cls, ruta):
        datos = json.loads(Path(ruta).read_text(encoding="utf-8-sig"))
        return cls(datos.get("nombres", []), datos.get("alcance", ALCANCE_TODOS))

    def es_propio(self, club):
        return normalizar_club(club) in self._normalizados

    def parecidos(self, clubes):
        """Clubes que se parecen al configurado pero no coinciden con ningún nombre."""
        claves = set()
        for n in self._normalizados:
            claves |= {p for p in n.split() if p not in PALABRAS_GENERICAS and len(p) >= 3}
        resultado = []
        for club in sorted(set(clubes)):
            if self.es_propio(club):
                continue
            norm = normalizar_club(club)
            palabras = set(norm.split())
            ratio = max(SequenceMatcher(None, norm, n).ratio() for n in self._normalizados)
            if palabras & claves or ratio >= 0.75:
                resultado.append(club)
        return resultado
