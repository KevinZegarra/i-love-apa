"""Detección de tablas y figuras y sugerencias de título.

La interfaz usa :func:`detectar_elementos` para proponer los títulos de los
rótulos antes de formatear. No modifica el documento ni usa IA: aplica reglas
heurísticas sobre el propio archivo (.docx, .md o .txt).
"""
from __future__ import annotations

import re
import unicodedata
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn
from docx.table import Table
from docx.text.paragraph import Paragraph

from .convert import text_to_document
from .rotulos import _leer_rotulo, _marcador

MAX_SUGERENCIA = 90
MAX_INTRO = 120
_INICIOS_INTRO = (
    "a continuacion",
    "la siguiente",
    "se presenta",
    "en la tabla se observa",
    "en la figura se observa",
)
_PREFIJOS_INTRO = (
    re.compile(r"^a\s+continuaci[óo]n,?\s+se\s+presenta(?:n)?\b\s*", re.IGNORECASE),
    re.compile(
        r"^la\s+siguiente\s+(?:tabla|figura)\s+(?:muestra|presenta)(?:n)?\b\s*",
        re.IGNORECASE,
    ),
    re.compile(r"^se\s+presenta(?:n)?\b\s*", re.IGNORECASE),
    re.compile(
        r"^en\s+la\s+(?:tabla|figura)\s+se\s+observa(?:n)?\b\s*",
        re.IGNORECASE,
    ),
)
_ARTICULO_INICIAL = re.compile(
    r"^(?:el|la|los|las|un|una|unos|unas)\s+", re.IGNORECASE
)
_SIGUIENTE_INICIAL = (
    "la siguiente",
    "el siguiente",
    "los siguientes",
    "las siguientes",
)

_TITULO_STYLE = re.compile(r"^(heading|título|titulo|encabezado)\s*\d$")


# --------------------------------------------------------------------------- texto
def _clave(texto: str) -> str:
    """Minúsculas y sin tildes, para comparar frases de forma tolerante."""
    sin_tildes = unicodedata.normalize("NFKD", texto)
    sin_tildes = "".join(c for c in sin_tildes if not unicodedata.combining(c))
    return " ".join(sin_tildes.casefold().split())


def _limpiar(texto: str) -> str:
    texto = " ".join(texto.split())
    texto = texto.strip("\"'«»“”")
    return texto.rstrip(" .,;:–—-").strip()


def _sentence_case(texto: str) -> str:
    """Mayúscula inicial y el resto en minúscula (regla pedida por la interfaz)."""
    texto = _limpiar(texto)
    if not texto:
        return ""
    minusculas = texto.lower()
    for i, caracter in enumerate(minusculas):
        if caracter.isalpha():
            return minusculas[:i] + caracter.upper() + minusculas[i + 1:]
    return minusculas


def _limitar(texto: str, limite: int = MAX_SUGERENCIA) -> str:
    """Recorta sin partir palabras; nunca supera ``limite`` caracteres."""
    if len(texto) <= limite:
        return texto
    corte = texto[:limite].rstrip()
    espacio = corte.rfind(" ")
    if espacio > 0:
        corte = corte[:espacio].rstrip()
    corte = corte.rstrip(" ,;:.-")
    return corte or texto[:limite].strip()


def _sugerencia(texto: str) -> str:
    return _limitar(_sentence_case(texto))


# --------------------------------------------------------------------------- rótulos
def _titulo_de_rotulo(p: Paragraph) -> tuple[str, bool] | None:
    """``(título, True)`` si el párrafo es un rótulo de tabla/figura."""
    if _marcador(p) is not None:  # rótulo generado por nosotros (con salto de línea)
        partes = p.text.split("\n", 1)
        return (partes[1].strip() if len(partes) > 1 else ""), True
    leido = _leer_rotulo(p)
    if leido is not None:
        _, titulo = leido
        return (titulo or "").strip(), True
    return None


def _rotulo_adyacente(elemento, parent) -> tuple[str, bool]:
    for vecino in (elemento.getprevious(), elemento.getnext()):
        if vecino is None or vecino.tag != qn("w:p"):
            continue
        datos = _titulo_de_rotulo(Paragraph(vecino, parent))
        if datos is not None:
            return datos
    return "", False


# --------------------------------------------------------------------------- vecinos
def _es_titulo(p: Paragraph) -> bool:
    nombre = (p.style.name if p.style is not None else "").strip().lower()
    if nombre in ("title", "título", "titulo"):
        return True
    return bool(_TITULO_STYLE.match(nombre))


def _tiene_dibujo(p: Paragraph) -> bool:
    return bool(p._p.xpath(".//w:drawing | .//w:pict | .//w:object"))


def _parrafo_vecino(elemento, parent, *, atras: bool) -> Paragraph | None:
    """Primer párrafo con texto antes/después, saltando vacíos, rótulos y figuras."""
    actual = elemento.getprevious() if atras else elemento.getnext()
    while actual is not None and actual.tag == qn("w:p"):
        p = Paragraph(actual, parent)
        if p.text.strip() and not _tiene_dibujo(p) and _titulo_de_rotulo(p) is None:
            return p
        actual = actual.getprevious() if atras else actual.getnext()
    return None


def _quitar_intro(texto: str) -> str:
    """Quita la frase que introduce el elemento y un artículo inicial sobrante."""
    for patron in _PREFIJOS_INTRO:
        recortado = patron.sub("", texto, count=1)
        if recortado != texto:
            texto = recortado
            break
    texto = texto.strip()
    if texto and not _clave(texto).startswith(_SIGUIENTE_INICIAL):
        texto = _ARTICULO_INICIAL.sub("", texto, count=1).strip()
    return texto


def _candidato_intro(p: Paragraph | None) -> str:
    """Regla 2: párrafo corto que introduce el elemento."""
    if p is None or _es_titulo(p):
        return ""
    texto = " ".join(p.text.split())
    if not texto or len(texto) > MAX_INTRO:
        return ""
    if texto.endswith(":") or _clave(texto).startswith(_INICIOS_INTRO):
        return _sugerencia(_quitar_intro(texto))
    return ""


# --------------------------------------------------------------------------- heurísticas
def _primera_fila(tabla: Table) -> list[str]:
    if not tabla.rows:
        return []
    return [c.text.strip() for c in tabla.rows[0].cells if c.text.strip()]


def _sugerencia_fila(celdas: list[str]) -> str:
    if not celdas:
        return ""
    if len(celdas) == 1:
        base = celdas[0]
    else:
        base = ", ".join(celdas[:-1]) + " y " + celdas[-1]
    return _sugerencia(f"Datos de {base}")


def _texto_alternativo(p: Paragraph) -> str:
    """Texto alternativo de la imagen (``wp:docPr/@descr``)."""
    for docpr in p._p.xpath(".//wp:docPr"):
        descr = (docpr.get("descr") or "").strip()
        if descr:
            return descr
    return ""


def _sugerencia_adyacente(anterior: Paragraph | None, siguiente: Paragraph | None) -> str:
    for p in (anterior, siguiente):
        if p is None or _es_titulo(p):
            continue
        texto = " ".join(p.text.split())
        if texto and len(texto) <= MAX_INTRO:
            return _sugerencia(texto)
    return ""


# --------------------------------------------------------------------------- API
def _cargar(ruta: Path):
    sufijo = ruta.suffix.lower()
    if sufijo == ".docx":
        return Document(str(ruta))
    if sufijo in (".md", ".txt"):
        return text_to_document(ruta)[0]
    raise ValueError("Formato no admitido: usa .docx, .md o .txt")


def detectar_elementos(ruta: str | Path) -> dict:
    """Detecta tablas y figuras y propone un título para cada rótulo.

    ``ruta`` puede ser ``.docx``, ``.md`` o ``.txt``. Devuelve::

        {"tablas": [{"numero", "titulo_actual", "tiene_rotulo",
                     "primera_fila", "sugerencia"}],
         "figuras": [{"numero", "titulo_actual", "tiene_rotulo", "sugerencia"}]}

    ``numero`` es el orden de aparición (1, 2, ...), igual que la numeración
    que aplica el formateador. ``titulo_actual`` conserva el título existente y
    ``sugerencia`` siempre es un texto no vacío de 90 caracteres como máximo.
    """
    doc = _cargar(Path(ruta))

    tablas: list[dict] = []
    for numero, tabla in enumerate(doc.tables, start=1):
        parent = tabla._parent
        titulo_actual, tiene_rotulo = _rotulo_adyacente(tabla._tbl, parent)
        primera = _primera_fila(tabla)
        anterior = _parrafo_vecino(tabla._tbl, parent, atras=True)
        sugerencia = (
            _sugerencia(titulo_actual)
            or _candidato_intro(anterior)
            or _sugerencia_fila(primera)
            or _sugerencia(f"Tabla {numero}")
        )
        tablas.append({
            "numero": numero,
            "titulo_actual": " ".join(titulo_actual.split()),
            "tiene_rotulo": tiene_rotulo,
            "primera_fila": primera,
            "sugerencia": sugerencia,
        })

    figuras: list[dict] = []
    parrafos_figura = [p for p in doc.paragraphs if _tiene_dibujo(p)]
    for numero, p in enumerate(parrafos_figura, start=1):
        parent = p._parent
        titulo_actual, tiene_rotulo = _rotulo_adyacente(p._p, parent)
        anterior = _parrafo_vecino(p._p, parent, atras=True)
        siguiente = _parrafo_vecino(p._p, parent, atras=False)
        sugerencia = (
            _sugerencia(titulo_actual)
            or _candidato_intro(anterior)
            or _sugerencia(_texto_alternativo(p))
            or _sugerencia_adyacente(anterior, siguiente)
            or _sugerencia(f"Figura {numero}")
        )
        figuras.append({
            "numero": numero,
            "titulo_actual": " ".join(titulo_actual.split()),
            "tiene_rotulo": tiene_rotulo,
            "sugerencia": sugerencia,
        })

    return {"tablas": tablas, "figuras": figuras}
