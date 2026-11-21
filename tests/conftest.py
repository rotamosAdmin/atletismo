from pathlib import Path

import pytest

FIXTURES = Path(__file__).parent / "fixtures"
BASE = "https://www.atletismomadrid.com/images/stories/ficheros/eventos/resultadosDirecto"
URL_14036 = f"{BASE}/14036/index.html"
URL_14035 = f"{BASE}/14035/index.html"


def leer_fixture(nombre):
    return (FIXTURES / nombre).read_text(encoding="utf-8")


class ObtenerFixtures:
    """Sustituye a la descarga: sirve las páginas guardadas; el resto da error."""

    def __init__(self, extra=None):
        self.paginas = {}
        for f in FIXTURES.glob("*.html"):
            jornada, pagina = f.stem.split("_", 1)
            self.paginas[f"{BASE}/{jornada}/{pagina}.html"] = f.read_text(encoding="utf-8")
        self.paginas.update(extra or {})
        self.pedidas = []

    def __call__(self, url):
        self.pedidas.append(url)
        if url not in self.paginas:
            raise FileNotFoundError(url)
        return self.paginas[url]


@pytest.fixture
def obtener():
    return ObtenerFixtures()
