"""PDF del aviso de un club (fpdf2, en memoria, fuente base Latin-1)."""

import unicodedata

from fpdf import FPDF

from .avisos import (
    aviso_error_horarios, hora_destacada, marca_horarios, nota_hora_prueba, texto_horarios, texto_mi,
    texto_posicion,
)

MARGEN = 15
COLUMNAS = 2
HUECO_COLUMNAS = 8  # mm entre las dos columnas
ALTO_PIE = 13  # el pie «Página X de N» empieza a 13 mm del borde inferior
# dorsal, atleta, categoría, calle/orden, MI: proporciones del ancho de la columna
PROPORCIONES = (12, 67.5, 10, 20, 20)  # en mm sobre una columna de 129,5
ALTO_FILA = 5.5
HUECO = 3  # tras cada prueba
ALTO_SEPARADOR = 3  # línea entre pruebas y hueco por debajo (el de encima es el HUECO de la prueba anterior)
LETRA_PRUEBA, LETRA_GRUPO, LETRA_TABLA = 11, 9.5, 9  # puntos: título de la prueba, sus líneas y la tabla


def latin1(texto):
    """Sustituye lo que no cabe en Latin-1 por su equivalente sin tilde o por '?', sin fallar."""
    salida = []
    for c in str(texto):
        try:
            c.encode("latin-1")
            salida.append(c)
            continue
        except UnicodeEncodeError:
            pass
        base = unicodedata.normalize("NFKD", c)[:1]
        try:
            base.encode("latin-1")
            salida.append(base if base and unicodedata.category(base) != "Mn" else "?")
        except UnicodeEncodeError:
            salida.append("?")
    return "".join(salida)


def _ajustar(pdf, texto, ancho):
    """Recorta el texto para que quepa en una celda de ese ancho (mm) con la fuente actual."""
    texto = latin1(texto)
    disponible = ancho - 2 * pdf.c_margin
    while texto and pdf.get_string_width(texto) > disponible:
        texto = texto[:-1]
    return texto


def _celda_nombre(pdf, nombre, ancho):
    """Un nombre que no cabe se escribe con letra algo más pequeña (hasta 7 puntos) antes de recortarlo."""
    tam = LETRA_TABLA
    while tam > 7 and pdf.get_string_width(latin1(nombre)) > ancho - 2 * pdf.c_margin:
        tam -= 0.5
        pdf.set_font_size(tam)
    pdf.cell(ancho, ALTO_FILA, _ajustar(pdf, nombre, ancho), border=1)
    pdf.set_font_size(LETRA_TABLA)


def _alto_bloque(contenido, entrada, separador=False):
    lineas_titulo = 2  # prueba; grupo con la nota de la hora de la prueba
    if texto_horarios(entrada) or marca_horarios(contenido, entrada):
        lineas_titulo += 1  # horarios del grupo o marca de «no disponibles»
    alto = ALTO_FILA * (lineas_titulo + 1 + len(entrada["atletas"])) + HUECO  # + cabecera, filas y hueco
    return alto + (ALTO_SEPARADOR if separador else 0)


def _separador(pdf, x, ancho):
    """Línea gris fina al ancho de la columna: separa una prueba de la anterior, también en blanco y negro."""
    y = pdf.get_y()
    pdf.set_draw_color(150, 150, 150)
    pdf.set_line_width(0.3)
    pdf.line(x, y, x + ancho, y)
    pdf.set_draw_color(0, 0, 0)
    pdf.set_line_width(0.2)
    pdf.ln(ALTO_SEPARADOR)


def _marca(pdf, texto, x, ancho_total, borde=0.2):
    """Recuadro gris con borde y «(!)» en negrita: se distingue también impreso en blanco y negro.

    Ocupa ``ancho_total`` desde ``x``; el texto ocupa las líneas que necesite y el «(!)» queda junto a la primera.
    """
    pdf.set_fill_color(238, 238, 238)
    pdf.set_draw_color(0, 0, 0)
    pdf.set_line_width(borde)
    pdf.set_font("Helvetica", "B", LETRA_TABLA)
    ancho_signo = pdf.get_string_width("(!) ") + 2 * pdf.c_margin
    pdf.set_font("Helvetica", "", LETRA_TABLA)
    ancho = ancho_total - ancho_signo
    lineas = pdf.multi_cell(ancho, ALTO_FILA, latin1(texto), align="L", dry_run=True, output="LINES")
    alto = ALTO_FILA if len(lineas) == 1 else 4.5  # varias líneas, más juntas
    y = pdf.get_y()
    pdf.set_xy(x, y)
    pdf.cell(ancho_signo, alto * len(lineas), "", border="LTB", fill=True)
    pdf.set_xy(x, y)
    pdf.set_font("Helvetica", "B", LETRA_TABLA)
    pdf.cell(ancho_signo, alto, "(!)")
    pdf.set_font("Helvetica", "", LETRA_TABLA)
    pdf.set_xy(x + ancho_signo, y)
    pdf.multi_cell(ancho, alto, latin1(texto), border="RTB", align="L", fill=True,
                   new_x="LMARGIN", new_y="NEXT")
    pdf.set_line_width(0.2)


class AvisoPDF(FPDF):
    """A4 apaisado con pie «Página X de N» en todas las páginas y cabecera de la competición desde la segunda."""

    def __init__(self, contenido):
        super().__init__(orientation="L", unit="mm", format="A4")
        self.contenido = contenido
        self.alias_nb_pages()

    def header(self):
        if self.page_no() == 1:
            return  # la primera página ya lleva el título completo
        c = self.contenido
        self.set_font("Helvetica", "", 9)
        self.set_text_color(90, 90, 90)
        self.cell(0, 6, latin1(f"{c['jornada']} {c['fecha']} Club: {c['club']}"), new_x="LMARGIN", new_y="NEXT")
        self.set_text_color(0, 0, 0)
        self.ln(3)

    def footer(self):
        self.set_y(-13)
        self.set_font("Helvetica", "", 9)
        self.set_text_color(90, 90, 90)
        self.cell(0, 6, latin1(f"Página {self.page_no()} de {{nb}}"), align="C")
        self.set_text_color(0, 0, 0)


def _linea(pdf, x, ancho, texto, estilo, letra):
    pdf.set_font("Helvetica", estilo, letra)
    pdf.set_x(x)
    pdf.cell(ancho, ALTO_FILA, _ajustar(pdf, texto, ancho), new_x="LMARGIN", new_y="NEXT")


def _prueba(pdf, contenido, entrada, x, ancho):
    """Una prueba en la columna que empieza en ``x``: todo con el ancho de la columna y recortado a él."""
    _linea(pdf, x, ancho, f"{hora_destacada(entrada)}  {entrada['descripcion']}", "B", LETRA_PRUEBA)
    nota = nota_hora_prueba(entrada)
    _linea(pdf, x, ancho, f"{entrada['grupo']} - {entrada['hora_grupo']}" + (f" - {nota}" if nota else ""),
           "", LETRA_GRUPO)
    horarios = texto_horarios(entrada)
    marca = marca_horarios(contenido, entrada)
    if horarios:
        _linea(pdf, x, ancho, horarios, "", LETRA_GRUPO)
    elif marca:
        _marca(pdf, marca, x, ancho)
    anchos = [ancho * p / sum(PROPORCIONES) for p in PROPORCIONES]
    pdf.set_font("Helvetica", "B", LETRA_TABLA)
    pdf.set_fill_color(225, 225, 225)
    pdf.set_x(x)
    for a, titulo in zip(anchos, ("Dorsal", "Atleta", "Cat.", "Calle/Orden", "MI")):
        pdf.cell(a, ALTO_FILA, _ajustar(pdf, titulo, a), border=1, fill=True)
    pdf.ln(ALTO_FILA)
    pdf.set_font("Helvetica", "", LETRA_TABLA)
    for atleta in entrada["atletas"]:
        pdf.set_x(x)
        valores = (atleta["dorsal"], atleta["nombre"], atleta["categoria"], texto_posicion(atleta), texto_mi(atleta))
        for i, (a, valor) in enumerate(zip(anchos, valores)):
            if i == 1:
                _celda_nombre(pdf, valor, a)
            else:
                pdf.cell(a, ALTO_FILA, _ajustar(pdf, valor, a), border=1)
        pdf.ln(ALTO_FILA)
    pdf.ln(HUECO)


def generar_pdf(contenido):
    pdf = AvisoPDF(contenido)
    pdf.set_compression(False)  # PDF pequeño; así su texto se puede comprobar en los tests
    pdf.set_margins(MARGEN, MARGEN, MARGEN)
    pdf.set_auto_page_break(False)  # las columnas y las páginas las decide el bucle de las pruebas
    pdf.set_title(latin1(f"{contenido['jornada']} - {contenido['club']}"))
    pdf.add_page()

    pdf.set_font("Helvetica", "B", 16)
    pdf.multi_cell(0, 8, latin1(contenido["jornada"]), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 11)
    pdf.cell(0, 6, latin1(f"{contenido['fecha']} - {contenido['lugar']}"), new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 6, latin1(f"Club: {contenido['club']}"), new_x="LMARGIN", new_y="NEXT")
    if contenido.get("datos"):
        pdf.cell(0, 6, latin1(contenido["datos"]), new_x="LMARGIN", new_y="NEXT")
    if aviso_error_horarios(contenido):
        _marca(pdf, aviso_error_horarios(contenido), pdf.l_margin, pdf.epw, borde=0.5)
    pdf.ln(4)

    ancho = (pdf.epw - HUECO_COLUMNAS * (COLUMNAS - 1)) / COLUMNAS
    limite = pdf.h - MARGEN  # el pie va por debajo, en el margen inferior
    arriba = pdf.get_y()  # donde empiezan las columnas de esta página
    columna, vacia = 0, True  # columna actual y si aún no tiene ninguna prueba
    for entrada in contenido["pruebas"]:
        # Una prueba nunca se corta: si no cabe, pasa a la otra columna o a otra página. Una prueba más
        # alta que una columna entera se pinta igualmente desde arriba de una columna vacía.
        if not vacia and pdf.get_y() + _alto_bloque(contenido, entrada, separador=True) > limite:
            columna += 1
            if columna == COLUMNAS:
                pdf.add_page()
                columna, arriba = 0, pdf.get_y()
            pdf.set_y(arriba)
            vacia = True
        x = pdf.l_margin + columna * (ancho + HUECO_COLUMNAS)
        if not vacia:
            _separador(pdf, x, ancho)  # la primera prueba de cada columna no lleva línea
        _prueba(pdf, contenido, entrada, x, ancho)
        vacia = False

    return bytes(pdf.output())
