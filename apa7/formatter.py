"""Aplica formato APA 7 a un documento de Word (python-docx).

Flujo: configurar página y estilos -> clasificar párrafos -> formatear cada tipo
-> ordenar referencias -> tablas -> encabezado con número de página -> portada.
"""
from __future__ import annotations

import datetime as dt
import re
import unicodedata
from collections import Counter
from pathlib import Path

from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from docx.text.paragraph import Paragraph
from docx.text.run import Run

from .config import deep_merge, load_config
from .convert import text_to_document
from .rotulos import _Marcadores, aplicar_rotulos

MARKER = "apa7-formatter"
BLACK = RGBColor(0, 0, 0)
PAGE_SIZES = {
    "carta": (Inches(8.5), Inches(11)),
    "a4": (Inches(8.27), Inches(11.69)),
}
MESES_ES = [
    "enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
    "agosto", "septiembre", "octubre", "noviembre", "diciembre",
]
MESES_EN = [
    "January", "February", "March", "April", "May", "June", "July",
    "August", "September", "October", "November", "December",
]
LEFT, CENTER, JUSTIFY = (
    WD_ALIGN_PARAGRAPH.LEFT,
    WD_ALIGN_PARAGRAPH.CENTER,
    WD_ALIGN_PARAGRAPH.JUSTIFY,
)


# --------------------------------------------------------------------------- utilidades
def _norm(text: str) -> str:
    """Minúsculas, sin tildes ni signos: para comparar títulos y ordenar."""
    t = unicodedata.normalize("NFKD", text)
    t = "".join(c for c in t if not unicodedata.combining(c))
    return re.sub(r"[^\w\s]", "", t).casefold().strip()


def _fix_rfonts(rfonts, name: str) -> None:
    for attr in ("ascii", "hAnsi", "eastAsia", "cs"):
        rfonts.set(qn(f"w:{attr}"), name)
    for attr in ("asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme"):
        rfonts.attrib.pop(qn(f"w:{attr}"), None)


def _style_font(style, cfg, *, bold=None, italic=None) -> None:
    style.font.name = cfg["fuente"]["nombre"]
    _fix_rfonts(style.element.get_or_add_rPr().get_or_add_rFonts(), cfg["fuente"]["nombre"])
    style.font.size = Pt(cfg["fuente"]["tamano"])
    style.font.color.rgb = BLACK
    if bold is not None:
        style.font.bold = bold
    if italic is not None:
        style.font.italic = italic


def _run_font(run: Run, cfg, *, bold=None, italic=None) -> None:
    run.font.name = cfg["fuente"]["nombre"]
    _fix_rfonts(run._r.get_or_add_rPr().get_or_add_rFonts(), cfg["fuente"]["nombre"])
    run.font.size = Pt(cfg["fuente"]["tamano"])
    run.font.color.rgb = BLACK
    if bold is not None:
        run.font.bold = bold
    if italic is not None:
        run.font.italic = italic


def _runs(p: Paragraph):
    """Todos los runs, incluidos los que están dentro de hipervínculos."""
    for r in p._p.iter(qn("w:r")):
        yield Run(r, p)


def _layout(p: Paragraph, *, align, first=0.0, left=0.0, spacing=2.0, keep_next=False,
            page_break=None) -> None:
    pf = p.paragraph_format
    pf.alignment = align
    pf.left_indent = Inches(left)
    pf.right_indent = Inches(0)
    pf.first_line_indent = Inches(first)
    pf.line_spacing = spacing
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    pf.keep_with_next = keep_next
    pf.widow_control = True
    if page_break is not None:
        pf.page_break_before = page_break


def _has_drawing(p: Paragraph) -> bool:
    return bool(p._p.xpath(".//w:drawing | .//w:pict | .//w:object"))


def _is_removable_empty(p: Paragraph) -> bool:
    if p.text.strip():
        return False
    return not p._p.xpath(
        ".//w:br | .//w:drawing | .//w:pict | .//w:object | .//w:sectPr | .//w:fldChar"
    )


def _remove(p: Paragraph) -> None:
    p._p.getparent().remove(p._p)


# --------------------------------------------------------------------------- tablas APA
_ORDEN_TBLPR = (
    "tblStyle", "tblpPr", "tblOverlap", "bidiVisual", "tblStyleRowBandSize",
    "tblStyleColBandSize", "tblW", "jc", "tblCellSpacing", "tblInd",
    "tblBorders", "shd", "tblLayout", "tblCellMar", "tblLook",
    "tblCaption", "tblDescription", "tblPrChange",
)
_ORDEN_TCPR = (
    "cnfStyle", "tcW", "gridSpan", "hMerge", "vMerge", "tcBorders", "shd",
    "noWrap", "tcMar", "textDirection", "tcFitText", "vAlign", "hideMark",
    "headers", "cellIns", "cellDel", "cellMerge", "tcPrChange",
)


def _insertar_ordenado(parent, elemento, orden) -> None:
    """Inserta ``elemento`` respetando el orden de hijos del esquema OOXML."""
    nombre = elemento.tag.split("}")[-1]
    posicion = orden.index(nombre) if nombre in orden else len(orden)
    for hijo in parent:
        hijo_nombre = hijo.tag.split("}")[-1]
        if hijo_nombre in orden and orden.index(hijo_nombre) > posicion:
            hijo.addprevious(elemento)
            return
    parent.append(elemento)


def _borde(tag: str, visible: bool):
    borde = OxmlElement(f"w:{tag}")
    borde.set(qn("w:val"), "single" if visible else "none")
    borde.set(qn("w:sz"), "8" if visible else "0")
    borde.set(qn("w:space"), "0")
    borde.set(qn("w:color"), "000000" if visible else "auto")
    return borde


def _bordes_tabla_apa(tabla) -> None:
    """Bordes APA: arriba, bajo el encabezado y abajo; sin verticales ni interiores.

    ``w:tblBorders`` apaga todos los bordes heredados del estilo y dibuja las
    líneas superior e inferior de la tabla; ``w:tcBorders`` añade la línea bajo
    la primera fila (encabezado). Es idempotente: reconstruye ambos bloques.
    """
    tbl = tabla._tbl
    tblPr = tbl.tblPr
    if tblPr is None:
        tblPr = OxmlElement("w:tblPr")
        tbl.insert(0, tblPr)
    for viejo in tblPr.findall(qn("w:tblBorders")):
        tblPr.remove(viejo)
    bordes = OxmlElement("w:tblBorders")
    for tag, visible in (("top", True), ("left", False), ("bottom", True),
                         ("right", False), ("insideH", False), ("insideV", False)):
        bordes.append(_borde(tag, visible))
    _insertar_ordenado(tblPr, bordes, _ORDEN_TBLPR)

    filas = list(tabla.rows)
    vistos: set[int] = set()
    for i, fila in enumerate(filas):
        for celda in fila.cells:
            tc = celda._tc
            if id(tc) in vistos:  # celdas combinadas: se procesan una sola vez
                continue
            vistos.add(id(tc))
            tcPr = tc.get_or_add_tcPr()
            for viejo in tcPr.findall(qn("w:tcBorders")):
                tcPr.remove(viejo)
            if i == 0 and len(filas) > 1:
                encabezado = OxmlElement("w:tcBorders")
                encabezado.append(_borde("bottom", True))
                _insertar_ordenado(tcPr, encabezado, _ORDEN_TCPR)


def _merge_run_in_heading(p: Paragraph, nxt: Paragraph, cfg, *, italic: bool) -> None:
    """Pasa un título de nivel 4 o 5 al inicio del párrafo siguiente (APA run-in).

    El título queda en negrita (y cursiva el nivel 5), termina en punto y el
    texto del párrafo continúa en la misma línea.
    """
    runs = list(_runs(p))
    last = next((r for r in reversed(runs) if r.text.strip()), None)
    if last is not None:
        text = last.text.rstrip()
        last.text = text + (" " if text.endswith(".") else ". ")
    for run in runs:
        _run_font(run, cfg, bold=True, italic=italic)
    dest = nxt._p
    insert_at = 1 if dest.pPr is not None else 0
    for child in [c for c in p._p if c.tag != qn("w:pPr")]:
        dest.insert(insert_at, child)
        insert_at += 1
    _remove(p)


def _fecha(cfg) -> str:
    valor = (cfg["portada"]["fecha"] or "").strip()
    if valor.lower() != "hoy":
        return valor
    hoy = dt.date.today()
    if cfg["idioma"] == "en":
        return f"{MESES_EN[hoy.month - 1]} {hoy.day}, {hoy.year}"
    return f"{hoy.day} de {MESES_ES[hoy.month - 1]} de {hoy.year}"


# --------------------------------------------------------------------------- página y estilos
def _setup_pages(doc, cfg) -> None:
    width, height = PAGE_SIZES[cfg["pagina"]["tamano"]]
    margin = Inches(cfg["pagina"]["margenes_pulgadas"])
    for sec in doc.sections:
        sec.page_width, sec.page_height = width, height
        sec.left_margin = sec.right_margin = sec.top_margin = sec.bottom_margin = margin
        sec.header_distance = Inches(0.5)
        sec.different_first_page_header_footer = False


def _setup_styles(doc, cfg) -> None:
    par = cfg["parrafo"]
    heading_spec = {1: (True, False), 2: (True, False), 3: (True, True),
                    4: (True, False), 5: (True, True)}
    for name in ("Normal", "Quote", "Intense Quote", "Block Text", "Caption",
                 "List Paragraph", "List Bullet", "List Number", "Header", "Footer"):
        estilo = _buscar_estilo(doc, name)
        if estilo is not None:
            _style_font(estilo, cfg,
                        italic=False if name in ("Quote", "Intense Quote", "Block Text") else None)
    try:
        normal = doc.styles["Normal"].paragraph_format
        normal.line_spacing = par["interlineado"]
        normal.space_before = Pt(0)
        normal.space_after = Pt(0)
    except KeyError:
        pass
    try:
        _style_font(doc.styles["Title"], cfg, bold=True, italic=False)
    except KeyError:
        pass
    for level, (bold, italic) in heading_spec.items():
        estilo = _buscar_estilo(doc, f"Heading {level}")
        if estilo is not None:
            _style_font(estilo, cfg, bold=bold, italic=italic)


# --------------------------------------------------------------------------- clasificación
def _classify(p: Paragraph, cfg, special_titles: set[str]) -> tuple[str, int]:
    name = (p.style.name if p.style is not None else "").strip().lower()
    text = p.text.strip()
    if name in ("title", "título", "titulo"):
        return "title", 0
    m = re.match(r"^(heading|título|titulo|encabezado)\s*(\d)$", name)
    if m:
        return "heading", max(1, min(int(m.group(2)), 5))
    if name in cfg["cita_en_bloque"]["estilos"]:
        return "quote", 0
    if name.startswith("list") or name.startswith("lista"):
        return "list", 0
    if name.startswith("toc"):
        return "indice", 0
    if name in ("caption", "leyenda", "epígrafe", "epigrafe"):
        return "caption", 0
    if text and len(text) <= 60 and _norm(text) in special_titles:
        return "heading", 1
    if not text and _has_drawing(p):
        return "figure", 0
    return "body", 0


# --------------------------------------------------------------------------- cita en bloque
_ABRE_CITA = "\"“«"
_CIERRA_CITA = "\"”»"
_CITA_FINAL = re.compile(r"^(?P<cita>\([^()]*\))?\s*(?P<fin>[.!?])?$")


def _partir_cita(texto: str) -> dict | None:
    """Separa un párrafo que empieza por comillas y cierra antes de una cita final.

    Devuelve el texto interior y las posiciones (en ``texto``) necesarias para
    quitar las comillas sin perder el formato de los runs. Devuelve ``None`` si
    el párrafo no tiene esa forma o si hay comillas en medio.
    """
    apertura = len(texto) - len(texto.lstrip())
    if apertura >= len(texto) or texto[apertura] not in _ABRE_CITA:
        return None
    posiciones = [i for i, c in enumerate(texto) if c in "\"“”«»"]
    if len(posiciones) != 2 or posiciones[0] != apertura:
        return None
    cierre = posiciones[1]
    if texto[cierre] not in _CIERRA_CITA:
        return None
    cola = texto[cierre + 1:].strip()
    coincidencia = _CITA_FINAL.fullmatch(cola)
    if coincidencia is None:
        return None
    crudo = texto[apertura + 1:cierre]
    interior = crudo.strip()
    if not interior:
        return None
    cita = coincidencia.group("cita") or ""
    fin = coincidencia.group("fin") or ""
    cita_inicio = texto.find(cita, cierre + 1) if cita else None
    if cita and cita_inicio < 0:
        return None
    fin_inicio = texto.find(fin, cierre + 1) if fin else None
    return {
        "interior": interior,
        "inicio": apertura + 1 + (len(crudo) - len(crudo.lstrip())),
        "cita": cita,
        "cita_inicio": cita_inicio,
        "fin": fin,
        "fin_inicio": fin_inicio,
    }


def _estilo_cita(doc):
    for nombre in ("Quote", "Cita", "Intense Quote", "Cita en bloque", "Block Text"):
        estilo = _buscar_estilo(doc, nombre)
        if estilo is not None:
            return estilo
    estilo = doc.styles.add_style("Quote", WD_STYLE_TYPE.PARAGRAPH)
    base = _buscar_estilo(doc, "Normal")
    if base is not None:
        estilo.base_style = base
    return estilo


def _reescribir_runs(p: Paragraph, nuevo: str, origen: list[int | None]) -> None:
    """Reescribe el texto del párrafo conservando el formato de cada carácter."""
    runs = list(_runs(p))
    if not runs:
        return
    dueno: list[int] = []
    for k, run in enumerate(runs):
        dueno.extend([k] * len(run.text))
    cubos: list[list[str]] = [[] for _ in runs]
    ultimo = 0
    for caracter, indice in zip(nuevo, origen):
        if indice is None:
            destino = ultimo
        else:
            destino = dueno[indice] if indice < len(dueno) else ultimo
            ultimo = destino
        cubos[destino].append(caracter)
    for run, caracteres in zip(runs, cubos):
        run.text = "".join(caracteres)


def _texto_cita_automatica(texto: str, minimo: int) -> tuple[str, list[int | None]] | None:
    """Devuelve el texto sin comillas y el origen de cada carácter, o ``None``."""
    datos = _partir_cita(texto)
    if datos is None or len(datos["interior"].split()) < minimo:
        return None
    interior = datos["interior"]
    nuevo: list[str] = []
    origen: list[int | None] = []

    def agregar(trozo: str, desde: int | None = None) -> None:
        for desplazamiento, caracter in enumerate(trozo):
            nuevo.append(caracter)
            origen.append(None if desde is None else desde + desplazamiento)

    if datos["cita"]:
        recorte = len(interior) - len(interior.rstrip(" ,;:"))
        cuerpo = interior[:len(interior) - recorte] if recorte else interior
        agregar(cuerpo, datos["inicio"])
        if not cuerpo.endswith((".", "!", "?", "…")):
            agregar(".", None)
        agregar(" ", None)
        agregar(datos["cita"], datos["cita_inicio"])
    else:
        agregar(interior, datos["inicio"])
        if datos["fin"] and not interior.endswith((".", "!", "?", "…")):
            agregar(datos["fin"], datos["fin_inicio"])
    return "".join(nuevo), origen


def _convertir_cita_automatica(p: Paragraph, cfg, doc) -> bool:
    if not cfg["cita_en_bloque"]["detectar_automaticamente"]:
        return False
    runs = list(_runs(p))
    if not runs:
        return False
    convertida = _texto_cita_automatica(
        "".join(run.text for run in runs),
        cfg["cita_en_bloque"]["min_palabras"],
    )
    if convertida is None:
        return False
    nuevo, origen = convertida
    _reescribir_runs(p, nuevo, origen)
    p.style = _estilo_cita(doc)
    return True


# --------------------------------------------------------------------------- encabezado
def _add_field(paragraph: Paragraph, instr: str, cfg) -> None:
    def make(kind=None, text=None, instr_text=None):
        run = paragraph.add_run()
        _run_font(run, cfg)
        if kind:
            el = OxmlElement("w:fldChar")
            el.set(qn("w:fldCharType"), kind)
            run._r.append(el)
        if instr_text:
            el = OxmlElement("w:instrText")
            el.set(qn("xml:space"), "preserve")
            el.text = instr_text
            run._r.append(el)
        if text:
            run.text = text

    make(kind="begin")
    make(instr_text=f" {instr} ")
    make(kind="separate")
    make(text="1")
    make(kind="end")


def _setup_headers(doc, cfg, running_head: str) -> None:
    profesional = cfg["tipo_documento"] == "profesional"
    for sec in doc.sections:
        header = sec.header
        header.is_linked_to_previous = False
        for extra in header.paragraphs[1:]:
            _remove(extra)
        p = header.paragraphs[0]
        for child in list(p._p):
            if child.tag != qn("w:pPr"):
                p._p.remove(child)
        if p._p.pPr is not None:
            old_tabs = p._p.pPr.find(qn("w:tabs"))
            if old_tabs is not None:
                p._p.pPr.remove(old_tabs)
        _layout(p, align=LEFT if profesional else WD_ALIGN_PARAGRAPH.RIGHT, spacing=1.0)
        if profesional:
            usable = sec.page_width - sec.left_margin - sec.right_margin
            p.paragraph_format.tab_stops.add_tab_stop(usable, WD_TAB_ALIGNMENT.RIGHT)
            run = p.add_run(running_head)
            _run_font(run, cfg)
            if cfg["encabezado"]["numero_pagina"]:
                tab = p.add_run("\t")
                _run_font(tab, cfg)
        if cfg["encabezado"]["numero_pagina"]:
            _add_field(p, "PAGE", cfg)


# --------------------------------------------------------------------------- portada
def _build_title_page(doc, cfg, title: str, anchor: Paragraph | None) -> int:
    pt = cfg["portada"]
    lines: list[tuple[str, bool]] = [("", False)] * int(pt["lineas_arriba"])
    lines.append((title, True))
    lines.append(("", False))
    campos = [pt["autor"], pt["afiliacion"]]
    if cfg["tipo_documento"] == "estudiante":
        campos += [pt["curso"], pt["docente"], _fecha(cfg)]
    for campo in campos:
        for sub in str(campo or "").split("\n"):
            if sub.strip():
                lines.append((sub.strip(), False))
    for text, bold in lines:
        p = anchor.insert_paragraph_before() if anchor is not None else doc.add_paragraph()
        if text:
            run = p.add_run(text)
            _run_font(run, cfg, bold=bold, italic=False)
        _layout(p, align=CENTER, spacing=cfg["parrafo"]["interlineado"])
    return len(lines)


# --------------------------------------------------------------------------- índices
def _etiquetas_con_marcador(doc) -> dict[str, list[tuple[int, str, str]]]:
    """Rótulos propios del documento: {tipo: [(número, marcador, título), ...]}."""
    encontrados: dict[str, dict[int, tuple[int, str, str]]] = {"tabla": {}, "figura": {}}
    for p in doc.paragraphs:
        for bs in p._p.findall(qn("w:bookmarkStart")):
            nombre = bs.get(qn("w:name")) or ""
            m = re.match(r"^_apa_(tabla|figura)_(\d+)", nombre)
            if not m:
                continue
            numero = int(m.group(2))
            partes = p.text.split("\n", 1)
            titulo = partes[1].strip() if len(partes) > 1 else ""
            encontrados[m.group(1)].setdefault(numero, (numero, nombre, titulo))
    return {tipo: [datos[n] for n in sorted(datos)] for tipo, datos in encontrados.items()}


def _ancla_indice(items, abs_titles, body_start, cuerpo_titulo):
    """Párrafo antes del cual va el índice: primer título de nivel 1 no resumen."""
    if cuerpo_titulo is not None:
        return cuerpo_titulo
    for p, kind, level in items:
        if kind == "heading" and level == 1 and _norm(p.text) not in abs_titles:
            return p
    if body_start is not None:
        return body_start
    return items[0][0] if items else None


def _hipervinculo(p: Paragraph, marcador: str, texto: str, cfg) -> None:
    """Añade un hipervínculo interno (w:hyperlink w:anchor) al párrafo."""
    hl = OxmlElement("w:hyperlink")
    hl.set(qn("w:anchor"), marcador)
    run = p.add_run(texto)
    _run_font(run, cfg)
    hl.append(run._r)
    p._p.append(hl)


def _activar_update_fields(doc) -> None:
    """Pide a Word que actualice los campos (PAGEREF) al abrir el documento."""
    settings = doc.settings.element
    if settings.find(qn("w:updateFields")) is not None:
        return
    el = OxmlElement("w:updateFields")
    el.set(qn("w:val"), "true")
    compat = settings.find(qn("w:compat"))
    if compat is not None:
        compat.addprevious(el)
    else:
        settings.append(el)


def _buscar_estilo(doc, nombre: str):
    """Estilo por nombre sin distinguir mayúsculas (los .docx de otras herramientas varían)."""
    try:
        return doc.styles[nombre]
    except KeyError:
        pass
    for estilo in doc.styles:
        if (estilo.name or "").casefold() == nombre.casefold():
            return estilo
    return None


def _estilo_indice(doc):
    estilo = _buscar_estilo(doc, "TOC 1")
    return estilo or doc.styles.add_style("TOC 1", WD_STYLE_TYPE.PARAGRAPH)


def _estilo_titulo1(doc):
    """«Heading 1»; si el documento no lo trae, lo crea con nivel de esquema 1."""
    estilo = _buscar_estilo(doc, "Heading 1")
    if estilo is not None:
        return estilo
    estilo = doc.styles.add_style("Heading 1", WD_STYLE_TYPE.PARAGRAPH)
    base = _buscar_estilo(doc, "Normal")
    if base is not None:
        estilo.base_style = base
    nivel = OxmlElement("w:outlineLvl")
    nivel.set(qn("w:val"), "0")
    estilo.element.get_or_add_pPr().append(nivel)
    return estilo


def _insertar_indice(doc, cfg, anchor, tipo: str, titulo: str, entradas) -> None:
    spacing = cfg["parrafo"]["interlineado"]
    etiqueta = "Tabla" if tipo == "tabla" else "Figura"
    estilo_titulo = _estilo_titulo1(doc)
    encabezado = (anchor.insert_paragraph_before(style=estilo_titulo)
                  if anchor is not None else doc.add_paragraph(style=estilo_titulo))
    _layout(encabezado, align=CENTER, spacing=spacing, keep_next=True, page_break=True)
    run = encabezado.add_run(titulo)
    _run_font(run, cfg, bold=True, italic=False)

    sec = doc.sections[0]
    usable = sec.page_width - sec.left_margin - sec.right_margin
    estilo = _estilo_indice(doc)
    for numero, marcador, titulo_rotulo in entradas:
        linea = (anchor.insert_paragraph_before(style=estilo)
                 if anchor is not None else doc.add_paragraph(style=estilo))
        _layout(linea, align=LEFT, spacing=spacing)
        linea.paragraph_format.tab_stops.add_tab_stop(
            usable, WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
        texto = f"{etiqueta} {numero}"
        if titulo_rotulo:
            texto += f" {titulo_rotulo}"
        _hipervinculo(linea, marcador, texto, cfg)
        tab = linea.add_run()
        _run_font(tab, cfg)
        tab.add_tab()
        _add_field(linea, f"PAGEREF {marcador} \\h", cfg)


def _marcar_titulo(p: Paragraph, marcadores: _Marcadores) -> str:
    """Pone un marcador interno al título (o reutiliza el que ya tenga)."""
    for bs in p._p.findall(qn("w:bookmarkStart")):
        nombre = bs.get(qn("w:name")) or ""
        if nombre.startswith("_apa_seccion_"):
            return nombre
    identificador = marcadores.id()
    nombre = marcadores.nombre("seccion", identificador)
    inicio = OxmlElement("w:bookmarkStart")
    inicio.set(qn("w:id"), str(identificador))
    inicio.set(qn("w:name"), nombre)
    posicion = 1 if p._p.pPr is not None else 0
    p._p.insert(posicion, inicio)
    fin = OxmlElement("w:bookmarkEnd")
    fin.set(qn("w:id"), str(identificador))
    p._p.append(fin)
    return nombre


def _insertar_indice_general(doc, cfg, items, abs_titles, ref_titles, cuerpo_titulo) -> int:
    """Inserta el índice general (contenido) antes del resumen o del primer título."""
    opciones = cfg.get("indice_general") or {}
    if not opciones.get("activar"):
        return 0
    titulo = str(opciones.get("titulo") or "").strip()
    niveles = opciones.get("niveles")
    if not titulo or not isinstance(niveles, int) or isinstance(niveles, bool) or niveles <= 0:
        return 0
    if _norm(titulo) in {_norm(p.text) for p in doc.paragraphs}:
        return 0

    excluir = abs_titles | ref_titles | {_norm(titulo)}
    entradas = [
        (p, level)
        for p, kind, level in items
        if kind == "heading"
        and 1 <= level <= niveles
        and _norm(p.text) not in excluir
        and p.text.strip()
    ]
    if not entradas:
        return 0

    ancla = next(
        (p for p, kind, _ in items
         if kind == "heading" and _norm(p.text) in abs_titles), None)
    if ancla is None and cuerpo_titulo is not None:
        ancla = cuerpo_titulo
    if ancla is None:
        ancla = next(
            (p for p, kind, level in items
             if kind == "heading" and level == 1
             and _norm(p.text) not in ref_titles and p.text.strip()), None)
    if ancla is None:
        ancla = entradas[0][0]

    spacing = cfg["parrafo"]["interlineado"]
    estilo_titulo = _estilo_titulo1(doc)
    encabezado = ancla.insert_paragraph_before(style=estilo_titulo)
    _layout(encabezado, align=CENTER, spacing=spacing, keep_next=True, page_break=True)
    run = encabezado.add_run(titulo)
    _run_font(run, cfg, bold=True, italic=False)

    sec = doc.sections[0]
    usable = sec.page_width - sec.left_margin - sec.right_margin
    estilo = _estilo_indice(doc)
    marcadores = _Marcadores(doc)
    for p, level in entradas:
        marcador = _marcar_titulo(p, marcadores)
        linea = ancla.insert_paragraph_before(style=estilo)
        _layout(linea, align=LEFT, left=0.5 * (level - 1), spacing=spacing)
        linea.paragraph_format.tab_stops.add_tab_stop(
            usable, WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
        texto = re.sub(r"\s+", " ", p.text).strip()
        _hipervinculo(linea, marcador, texto, cfg)
        tab = linea.add_run()
        _run_font(tab, cfg)
        tab.add_tab()
        _add_field(linea, f"PAGEREF {marcador} \\h", cfg)
    _activar_update_fields(doc)
    return 1


def _insertar_indices(doc, cfg, items, abs_titles, body_start, cuerpo_titulo) -> int:
    tf = cfg.get("tablas_figuras") or {}
    if not (tf.get("indice_tablas") or tf.get("indice_figuras")):
        return 0
    etiquetas = _etiquetas_con_marcador(doc)
    existentes = {_norm(p.text) for p in doc.paragraphs}
    ancla = _ancla_indice(items, abs_titles, body_start, cuerpo_titulo)
    generados = 0
    opciones = ((tf.get("indice_tablas"), "tabla", "titulo_indice_tablas"),
                (tf.get("indice_figuras"), "figura", "titulo_indice_figuras"))
    for activo, tipo, clave in opciones:
        if not activo:
            continue
        entradas = etiquetas.get(tipo) or []
        if not entradas:
            continue
        titulo = str(tf.get(clave) or "").strip()
        if not titulo or _norm(titulo) in existentes:
            continue
        _insertar_indice(doc, cfg, ancla, tipo, titulo, entradas)
        existentes.add(_norm(titulo))
        generados += 1
    if generados:
        _activar_update_fields(doc)
    return generados


# --------------------------------------------------------------------------- principal
def format_document(doc, cfg: dict, nombre: str = "documento") -> dict:
    """Formatea `doc` (python-docx Document) in situ y devuelve un resumen."""
    stats: Counter = Counter()
    stats["citas_en_bloque_automaticas"] = 0
    stats["indice_general"] = 0
    already = MARKER in (doc.core_properties.comments or "")
    abs_titles = {_norm(t) for t in cfg["resumen"]["titulos"]}
    ref_titles = {_norm(t) for t in cfg["referencias"]["titulos"]}
    special = abs_titles | ref_titles

    _setup_pages(doc, cfg)
    _setup_styles(doc, cfg)

    paragraphs = list(doc.paragraphs)
    if cfg["parrafo"]["eliminar_parrafos_vacios"]:
        kept = []
        for p in paragraphs:
            if _is_removable_empty(p):
                _remove(p)
                stats["parrafos_vacios_eliminados"] += 1
            else:
                kept.append(p)
        paragraphs = kept

    # ---- rótulos APA de tablas y figuras (antes de clasificar párrafos)
    stats.update(aplicar_rotulos(doc, cfg))
    paragraphs = list(doc.paragraphs)

    items = [(p, *_classify(p, cfg, special)) for p in paragraphs]

    # ---- título y portada
    title_item = next(((p, k, l) for p, k, l in items if k == "title"), None)
    title_text = (
        cfg["portada"]["titulo"].strip()
        or (title_item[0].text.strip() if title_item else "")
        or (doc.core_properties.title or "").strip()
        or nombre
    )
    make_title_page = cfg["portada"]["activar"] and not already
    abstract_idx = next(
        (i for i, (p, k, _) in enumerate(items)
         if k == "heading" and _norm(p.text) in abs_titles), None)

    body_start = None
    if abstract_idx is not None:
        body_start = next(
            (p for p, k, _ in items[abstract_idx + 1:] if k == "heading"), None)
    else:
        body_start = next((p for p, k, _ in items if k != "title"), None)

    cuerpo_titulo = None
    if make_title_page:
        if title_item:
            _remove(title_item[0])
            items = [it for it in items if it[0] is not title_item[0]]
            if body_start is not None and body_start._p is title_item[0]._p:
                body_start = None
        anchor = items[0][0] if items else None
        _build_title_page(doc, cfg, title_text, anchor)
        stats["portada"] = 1
        if body_start is not None:
            bt = body_start.insert_paragraph_before(title_text)
            items.insert(next(i for i, it in enumerate(items) if it[0]._p is body_start._p),
                         (bt, "title", 0))
            bt.paragraph_format.page_break_before = True
            cuerpo_titulo = bt
            stats["titulo_repetido_en_cuerpo"] = 1

    # ---- índice general (contenido)
    stats["indice_general"] = _insertar_indice_general(
        doc, cfg, items, abs_titles, ref_titles, cuerpo_titulo)

    # ---- índices de tablas y figuras
    stats["indices_generados"] = _insertar_indices(
        doc, cfg, items, abs_titles, body_start, cuerpo_titulo)

    # ---- formateo por tipo
    spacing = cfg["parrafo"]["interlineado"]
    first_indent = cfg["parrafo"]["sangria_primera_linea_pulgadas"]
    body_align = JUSTIFY if cfg["parrafo"]["justificado"] else LEFT
    hang = cfg["referencias"]["sangria_francesa_pulgadas"]
    quote_indent = cfg["cita_en_bloque"]["sangria_pulgadas"]
    mode = "body"
    refs: list[Paragraph] = []

    for idx, (p, kind, level) in enumerate(items):
        text = p.text.strip()
        nt = _norm(text)
        bold = italic = None
        page_break = None

        if kind == "title":
            _layout(p, align=CENTER, spacing=spacing, keep_next=True,
                    page_break=True if p.paragraph_format.page_break_before else None)
            bold, italic = True, False
            stats["titulo"] += 1
        elif kind == "heading":
            if nt in abs_titles:
                mode = "abstract"
                level = 1
                page_break = cfg["resumen"]["nueva_pagina"] or None
            elif nt in ref_titles:
                mode = "references"
                level = 1
                page_break = cfg["referencias"]["nueva_pagina"] or None
            else:
                mode = "body"
            if level == 1:
                _layout(p, align=CENTER, spacing=spacing, keep_next=True, page_break=page_break)
                bold, italic = True, False
            elif level == 2:
                _layout(p, align=LEFT, spacing=spacing, keep_next=True)
                bold, italic = True, False
            elif level == 3:
                _layout(p, align=LEFT, spacing=spacing, keep_next=True)
                bold, italic = True, True
            else:
                # Niveles 4 y 5: APA pide el título en la misma línea que el texto.
                if idx + 1 < len(items) and items[idx + 1][1] == "body":
                    _merge_run_in_heading(p, items[idx + 1][0], cfg, italic=level == 5)
                    stats["titulos_en_linea"] += 1
                else:
                    _layout(p, align=LEFT, left=first_indent, spacing=spacing, keep_next=True)
                    bold, italic = True, level == 5
                    if p.runs and not text.endswith("."):
                        p.runs[-1].text = p.runs[-1].text.rstrip() + "."
            stats[f"titulos_nivel_{level}"] += 1
        elif kind == "quote":
            _layout(p, align=LEFT, left=quote_indent, spacing=spacing)
            italic = False  # APA: la cita en bloque no va en cursiva ni entre comillas
            stats["citas_en_bloque"] += 1
        elif kind == "list":
            pf = p.paragraph_format
            pf.alignment = LEFT
            pf.line_spacing = spacing
            pf.space_before = Pt(0)
            pf.space_after = Pt(0)
            stats["listas"] += 1
        elif kind == "caption":
            _layout(p, align=LEFT, spacing=spacing, keep_next=True)
            stats["leyendas"] += 1
        elif kind == "indice":
            pass  # los índices se formatean al insertarlos; no se re-tocan
        elif kind == "figure":
            _layout(p, align=CENTER, spacing=1.0)
            stats["figuras"] += 1
        else:  # body
            if mode == "references":
                _layout(p, align=LEFT, left=hang, first=-hang, spacing=spacing)
                refs.append(p)
                stats["referencias"] += 1
            elif mode == "abstract":
                kw = nt.startswith("palabras clave") or nt.startswith("keywords")
                _layout(p, align=LEFT, first=first_indent if kw else 0.0, spacing=spacing)
                stats["parrafos_resumen"] += 1
            elif _convertir_cita_automatica(p, cfg, doc):
                _layout(p, align=LEFT, left=quote_indent, first=0.0, spacing=spacing)
                italic = False
                stats["citas_en_bloque"] += 1
                stats["citas_en_bloque_automaticas"] += 1
            else:
                _layout(p, align=body_align, first=first_indent, spacing=spacing)
                stats["parrafos"] += 1

        for run in _runs(p):
            _run_font(run, cfg, bold=bold, italic=italic)

    # ---- orden alfabético de referencias
    if cfg["referencias"]["ordenar_alfabeticamente"] and len(refs) > 1:
        parent = refs[0]._p.getparent()
        index = parent.index(refs[0]._p)
        ordered = sorted(refs, key=lambda r: _norm(r.text))
        for r in refs:
            parent.remove(r._p)
        for offset, r in enumerate(ordered):
            parent.insert(index + offset, r._p)
        stats["referencias_ordenadas"] = len(refs)

    # ---- tablas
    for table in doc.tables:
        stats["tablas"] += 1
        _bordes_tabla_apa(table)
        for row in table.rows:
            for cell in row.cells:
                for cp in cell.paragraphs:
                    pf = cp.paragraph_format
                    pf.alignment = LEFT
                    pf.left_indent = Inches(0)
                    pf.right_indent = Inches(0)
                    pf.first_line_indent = Inches(0)
                    pf.line_spacing = cfg["tablas"]["interlineado"]
                    pf.space_before = Pt(0)
                    pf.space_after = Pt(0)
                    for run in _runs(cp):
                        _run_font(run, cfg)

    # ---- encabezado / número de página
    short = cfg["encabezado"]["titulo_corto"].strip() or title_text.upper()
    _setup_headers(doc, cfg, short[:50].upper())

    if cfg["portada"]["autor"]:
        doc.core_properties.author = cfg["portada"]["autor"]
    doc.core_properties.title = title_text
    doc.core_properties.comments = f"{MARKER} - APA 7"
    return dict(stats)


def _overrides_from_cli(overrides: dict | None) -> dict:
    return overrides or {}


def format_file(src: str | Path, dst: str | Path, cfg: dict | None = None,
                overrides: dict | None = None) -> dict:
    """Lee .docx/.md/.txt, aplica APA 7 y guarda un .docx en `dst`."""
    src, dst = Path(src), Path(dst)
    cfg = cfg or load_config()
    suffix = src.suffix.lower()
    if suffix == ".docx":
        doc = Document(str(src))
        extra: dict = {}
    elif suffix in (".md", ".txt"):
        doc, extra = text_to_document(src)
    else:
        raise ValueError(f"Formato no soportado: {src.suffix} (usa .docx, .md o .txt)")
    # prioridad: front matter < opciones de línea de comandos
    final = deep_merge(deep_merge(cfg, extra), _overrides_from_cli(overrides))
    stats = format_document(doc, final, nombre=src.stem.replace("_", " "))
    dst.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(dst))
    return stats
