"""Convierte Markdown / texto plano sencillo en un Document de python-docx."""
from __future__ import annotations

import re
from pathlib import Path

import yaml
from docx import Document

_INLINE = re.compile(r"(\*\*[^*\n]+\*\*|\*[^*\n]+\*)")
_SEPARADOR_TABLA = re.compile(
    r"^\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?\s*$"
)
_FRONT_KEYS = {
    "titulo": ("portada", "titulo"),
    "autor": ("portada", "autor"),
    "afiliacion": ("portada", "afiliacion"),
    "curso": ("portada", "curso"),
    "docente": ("portada", "docente"),
    "fecha": ("portada", "fecha"),
    "titulo_corto": ("encabezado", "titulo_corto"),
}


def _add_inline(par, text: str) -> None:
    for part in _INLINE.split(text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**") and len(part) > 4:
            par.add_run(part[2:-2]).bold = True
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            par.add_run(part[1:-1]).italic = True
        else:
            par.add_run(part)


def _split_front_matter(text: str) -> tuple[dict, str]:
    if not text.startswith("---"):
        return {}, text
    match = re.match(r"^---\s*\n(.*?)\n---\s*\n?", text, flags=re.S)
    if not match:
        return {}, text
    data = yaml.safe_load(match.group(1)) or {}
    return (data if isinstance(data, dict) else {}), text[match.end():]


def front_matter_to_overrides(meta: dict) -> dict:
    out: dict = {}
    for key, value in meta.items():
        if key in _FRONT_KEYS and value is not None:
            section, field = _FRONT_KEYS[key]
            out.setdefault(section, {})[field] = str(value)
    return out


def _es_fila_tabla(texto: str) -> bool:
    return len(texto) > 2 and texto.startswith("|") and texto.endswith("|")


def _celdas(texto: str) -> list[str]:
    return [c.strip() for c in texto.strip("|").split("|")]


def text_to_document(path: str | Path) -> tuple[Document, dict]:
    """Devuelve (Document, overrides_de_config) a partir de un .md o .txt.

    Las tablas Markdown con barras (``| a | b |``) se convierten en tablas de
    Word; la primera fila es el encabezado y la línea ``|---|---|`` se omite.
    """
    raw = Path(path).read_text(encoding="utf-8")
    meta, body = _split_front_matter(raw)
    doc = Document()
    buffer: list[str] = []
    tabla: list[list[str]] = []

    def flush() -> None:
        if buffer:
            _add_inline(doc.add_paragraph(), " ".join(s.strip() for s in buffer))
            buffer.clear()

    def flush_tabla() -> None:
        if not tabla:
            return
        columnas = max(len(fila) for fila in tabla)
        nueva = doc.add_table(rows=len(tabla), cols=columnas)
        for i, fila in enumerate(tabla):
            for j in range(columnas):
                texto = fila[j] if j < len(fila) else ""
                _add_inline(nueva.cell(i, j).paragraphs[0], texto)
        tabla.clear()

    for line in body.splitlines():
        stripped = line.strip()
        if _es_fila_tabla(stripped):
            if tabla and _SEPARADOR_TABLA.match(stripped):
                continue
            flush()
            tabla.append(_celdas(stripped))
            continue
        if tabla:
            flush_tabla()
        if not stripped:
            flush()
            continue
        heading = re.match(r"^(#{1,5})\s+(.*)$", stripped)
        bullet = re.match(r"^[-*+]\s+(.*)$", stripped)
        number = re.match(r"^\d+[.)]\s+(.*)$", stripped)
        quote = re.match(r"^>\s?(.*)$", stripped)
        if heading:
            flush()
            doc.add_heading(heading.group(2).strip(), level=len(heading.group(1)))
        elif bullet:
            flush()
            _add_inline(doc.add_paragraph(style="List Bullet"), bullet.group(1))
        elif number:
            flush()
            _add_inline(doc.add_paragraph(style="List Number"), number.group(1))
        elif quote:
            flush()
            _add_inline(doc.add_paragraph(style="Quote"), quote.group(1))
        else:
            buffer.append(stripped)
    flush()
    flush_tabla()
    return doc, front_matter_to_overrides(meta)
