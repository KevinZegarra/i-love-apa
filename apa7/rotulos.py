"""Rótulos APA 7 de tablas y figuras.

Cada rótulo es un solo párrafo con estilo ``Caption``:

    Tabla 1
    Título en cursiva

El número es un campo ``SEQ`` de Word (con el resultado en caché) y todo el
rótulo queda rodeado por un marcador (``_apa_tabla_N`` / ``_apa_figura_N``)
para poder enlazarlo desde el índice de tablas y figuras.
"""
from __future__ import annotations

import re

from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from docx.text.paragraph import Paragraph

BLACK = RGBColor(0, 0, 0)
ESTILOS_LEYENDA = {"caption", "leyenda", "epígrafe", "epigrafe"}
PREFIJO_MARCADOR = "_apa_"
_ROTULO_RE = re.compile(
    r"^\s*(tabla|figura)\s+(\d+)\s*([.:–—-])?\s*(.*)$", re.IGNORECASE
)


# --------------------------------------------------------------------------- utilidades
def _fix_rfonts(rfonts, name: str) -> None:
    for attr in ("ascii", "hAnsi", "eastAsia", "cs"):
        rfonts.set(qn(f"w:{attr}"), name)
    for attr in ("asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme"):
        rfonts.attrib.pop(qn(f"w:{attr}"), None)


def _fuente(run, cfg, *, bold=None, italic=None) -> None:
    run.font.name = cfg["fuente"]["nombre"]
    _fix_rfonts(run._r.get_or_add_rPr().get_or_add_rFonts(), cfg["fuente"]["nombre"])
    run.font.size = Pt(cfg["fuente"]["tamano"])
    run.font.color.rgb = BLACK
    if bold is not None:
        run.font.bold = bold
    if italic is not None:
        run.font.italic = italic


def _texto_run(p: Paragraph, texto: str, cfg, *, bold, italic) -> None:
    run = p.add_run(texto)
    _fuente(run, cfg, bold=bold, italic=italic)


def _campo_seq(p: Paragraph, instruccion: str, numero: int, cfg) -> None:
    """Inserta ``SEQ <Tipo> \\* ARABIC`` con ``numero`` como resultado en caché."""
    partes = (("begin", None), (None, f" {instruccion} "), ("separate", None),
              (None, str(numero)), ("end", None))
    for tipo, valor in partes:
        run = p.add_run()
        _fuente(run, cfg, bold=True)
        if tipo is not None:
            el = OxmlElement("w:fldChar")
            el.set(qn("w:fldCharType"), tipo)
            run._r.append(el)
        elif valor is not None and valor.startswith(" "):
            el = OxmlElement("w:instrText")
            el.set(qn("xml:space"), "preserve")
            el.text = valor
            run._r.append(el)
        elif valor is not None:
            run.text = valor


def _normalizar(p: Paragraph) -> str:
    return " ".join(p.text.split())


def _estilo(p: Paragraph) -> str:
    return (p.style.name if p.style is not None else "").strip().lower()


def _marcador(p: Paragraph) -> str | None:
    for bs in p._p.findall(qn("w:bookmarkStart")):
        nombre = bs.get(qn("w:name")) or ""
        if nombre.startswith(PREFIJO_MARCADOR):
            return nombre
    return None


def _leer_rotulo(p: Paragraph) -> tuple[str, str | None] | None:
    """Devuelve ``(tipo, título)`` si el párrafo es un rótulo; ``tipo`` vacío si
    solo lo delata el estilo. Devuelve ``None`` si no es un rótulo."""
    texto = _normalizar(p)
    m = _ROTULO_RE.match(texto)
    if m:
        separador, resto = m.group(3), m.group(4).strip()
        if separador is None and resto:
            return None  # "Tabla 3 muestra..." es texto normal, no un rótulo
        return m.group(1).lower(), resto or None
    if _estilo(p) in ESTILOS_LEYENDA and texto:
        return "", texto
    return None


def _etiqueta_adyacente(ancla, parent, tipo: str, numero: int):
    """Busca un rótulo pegado antes o después de la tabla/figura.

    Devuelve ``(párrafo, título, es_nuestro)`` o ``None``. Un rótulo ya marcado
    por nosotros no se reutiliza para otro elemento.
    """
    for vecino in (ancla.getprevious(), ancla.getnext()):
        if vecino is None or vecino.tag != qn("w:p"):
            continue
        p = Paragraph(vecino, parent)
        marcador = _marcador(p)
        if marcador is not None:
            if marcador == f"{PREFIJO_MARCADOR}{tipo}_{numero}":
                partes = p.text.split("\n", 1)
                titulo = partes[1].strip() if len(partes) > 1 else None
                return p, titulo, True
            continue
        leido = _leer_rotulo(p)
        if leido is None:
            continue
        clase, titulo = leido
        if clase and clase != tipo:
            continue
        return p, titulo, False
    return None


class _Marcadores:
    """Reparte identificadores y nombres de marcador únicos en el documento."""

    def __init__(self, doc) -> None:
        ids, nombres = [], set()
        for bs in doc.element.body.iter(qn("w:bookmarkStart")):
            identificador = bs.get(qn("w:id")) or ""
            if identificador.isdigit():
                ids.append(int(identificador))
            nombres.add(bs.get(qn("w:name")) or "")
        self._siguiente = max(ids) + 1 if ids else 0
        self._usados = nombres

    def id(self) -> int:
        valor = self._siguiente
        self._siguiente += 1
        return valor

    def nombre(self, tipo: str, numero: int) -> str:
        base = f"{PREFIJO_MARCADOR}{tipo}_{numero}"
        nombre, intento = base, 2
        while nombre in self._usados:
            nombre, intento = f"{base}_{intento}", intento + 1
        self._usados.add(nombre)
        return nombre


def _titulo_manual(titulos: dict, numero: int) -> str | None:
    titulo = titulos.get(numero)
    if titulo is None:
        titulo = titulos.get(str(numero))
    if titulo is None:
        return None
    titulo = str(titulo).strip()
    return titulo or None


# --------------------------------------------------------------------------- escritura
def _esta_despues(elemento, ancla) -> bool:
    """¿`elemento` aparece después de `ancla` dentro del mismo padre?"""
    padre = ancla.getparent()
    if elemento.getparent() is not padre:
        return False
    return padre.index(elemento) > padre.index(ancla)


def _escribir(p: Paragraph, cfg, tipo: str, numero: int, titulo: str | None,
              marcadores: _Marcadores) -> None:
    pf = p.paragraph_format
    pf.alignment = WD_ALIGN_PARAGRAPH.LEFT
    pf.left_indent = Inches(0)
    pf.right_indent = Inches(0)
    pf.first_line_indent = Inches(0)
    pf.line_spacing = cfg["parrafo"]["interlineado"]
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    pf.keep_with_next = True

    identificador = marcadores.id()
    inicio = OxmlElement("w:bookmarkStart")
    inicio.set(qn("w:id"), str(identificador))
    inicio.set(qn("w:name"), marcadores.nombre(tipo, numero))
    p._p.append(inicio)

    etiqueta = "Tabla" if tipo == "tabla" else "Figura"
    _texto_run(p, f"{etiqueta} ", cfg, bold=True, italic=False)
    _campo_seq(p, f"SEQ {etiqueta} \\* ARABIC", numero, cfg)
    if titulo:
        salto = p.add_run()
        _fuente(salto, cfg, bold=False, italic=False)
        salto.add_break()
        _texto_run(p, titulo, cfg, bold=False, italic=True)

    fin = OxmlElement("w:bookmarkEnd")
    fin.set(qn("w:id"), str(identificador))
    p._p.append(fin)


def _crear(doc, ancla, cfg, tipo: str, numero: int, titulo: str | None,
           marcadores: _Marcadores) -> Paragraph:
    p = doc.add_paragraph()
    try:
        p.style = doc.styles["Caption"]
    except KeyError:
        pass
    ancla.addprevious(p._p)
    _escribir(p, cfg, tipo, numero, titulo, marcadores)
    return p


def _reescribir(p: Paragraph, doc, cfg, tipo: str, numero: int, titulo: str | None,
                marcadores: _Marcadores) -> None:
    try:
        p.style = doc.styles["Caption"]
    except KeyError:
        pass
    for hijo in list(p._p):
        if hijo.tag != qn("w:pPr"):
            p._p.remove(hijo)
    _escribir(p, cfg, tipo, numero, titulo, marcadores)


# --------------------------------------------------------------------------- API
def aplicar_rotulos(doc, cfg) -> dict[str, int]:
    """Pone o reformatea los rótulos APA de tablas y figuras del documento."""
    stats = {"rotulos_tablas": 0, "rotulos_figuras": 0}
    tf = cfg.get("tablas_figuras") or {}
    if not tf.get("rotulos", True):
        return stats
    autonombrar = tf.get("autonombrar", True)
    manuales = {
        "tabla": tf.get("titulos_tablas") or {},
        "figura": tf.get("titulos_figuras") or {},
    }
    marcadores = _Marcadores(doc)

    def rotular(clase: str, ancla, parent, numero: int) -> None:
        encontrado = _etiqueta_adyacente(ancla, parent, clase, numero)
        titulo_manual = _titulo_manual(manuales[clase], numero)
        if encontrado is not None:
            p, titulo_previo, propio = encontrado
            if not propio:
                if _esta_despues(p._p, ancla):
                    ancla.addprevious(p._p)  # el rótulo APA va encima
                _reescribir(p, doc, cfg, clase, numero,
                            titulo_manual or titulo_previo, marcadores)
        else:
            titulo = titulo_manual
            if titulo is None and not autonombrar:
                return
            _crear(doc, ancla, cfg, clase, numero, titulo, marcadores)
        stats["rotulos_tablas" if clase == "tabla" else "rotulos_figuras"] += 1

    for numero, tabla in enumerate(doc.tables, start=1):
        rotular("tabla", tabla._tbl, tabla._parent, numero)

    figuras = [p for p in doc.paragraphs if p._p.xpath(".//w:drawing")]
    for numero, p in enumerate(figuras, start=1):
        rotular("figura", p._p, p._parent, numero)
    return stats
