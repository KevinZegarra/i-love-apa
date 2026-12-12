"""Convierte Markdown / texto plano sencillo en un Document de python-docx."""
from __future__ import annotations

import re
from pathlib import Path

import yaml
from docx import Document

_INLINE = re.compile(r"(\*\*[^*\n]+\*\*|\*[^*\n]+\*)")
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


def text_to_document(path: str | Path) -> tuple[Document, dict]:
    """Devuelve (Document, overrides_de_config) a partir de un .md o .txt."""
    raw = Path(path).read_text(encoding="utf-8")
    meta, body = _split_front_matter(raw)
    doc = Document()
    buffer: list[str] = []

    def flush() -> None:
        if buffer:
            _add_inline(doc.add_paragraph(), " ".join(s.strip() for s in buffer))
            buffer.clear()

    for line in body.splitlines():
        stripped = line.strip()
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
    return doc, front_matter_to_overrides(meta)
