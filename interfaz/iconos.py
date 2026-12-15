"""Iconos de las herramientas: una sola familia de trazos (24 px, línea de 1.75)."""
from __future__ import annotations

_FILE = '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6"/>'

_TRAZOS = {
    "completo": _FILE + '<path d="M16 13H8M16 17H8M10 9H8"/>',
    "sin_portada": _FILE,
    "tipo": '<path d="M22 10 12 5 2 10l10 5 10-5z"/><path d="M6 12v5c3 3 9 3 12 0v-5"/>',
    "markdown": '<path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z"/>',
    "personalizar": '<path d="M4 21v-7M4 10V3M12 21v-9M12 8V3M20 21v-5M20 12V3M1 14h6M9 8h6M17 16h6"/>',
    "pdf": _FILE + '<path d="M12 18v-6M9 15l3 3 3-3"/>',
    "revisor": '<circle cx="11" cy="11" r="7"/><path d="m21 21-4.3-4.3"/><path d="m8 11 2 2 4-4"/>',
    "citas": '<path d="M10 13a5 5 0 0 0 7.5.5l3-3a5 5 0 0 0-7-7l-1.7 1.7"/>'
             '<path d="M14 11a5 5 0 0 0-7.5-.5l-3 3a5 5 0 0 0 7 7l1.7-1.7"/>',
    "pegar": '<rect x="8" y="2" width="8" height="4" rx="1"/>'
             '<path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/>',
    "lote": '<path d="M15 2H8a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h9a2 2 0 0 0 2-2V6z"/><path d="M15 2v4h4"/>'
            '<path d="M4 7v13a2 2 0 0 0 2 2h9"/>',
    "referencias": '<path d="M2 4h6a4 4 0 0 1 4 4v13a3 3 0 0 0-3-3H2z"/><path d="M22 4h-6a4 4 0 0 0-4 4v13a3 3 0 0 1 3-3h7z"/>',
}


def icono_svg(herramienta_id: str, fallback: str = "") -> str:
    """SVG en línea del icono de la herramienta (o el texto de respaldo si no existe)."""
    trazos = _TRAZOS.get(herramienta_id)
    if trazos is None:
        return fallback
    return ('<svg viewBox="0 0 24 24" width="26" height="26" fill="none" stroke="currentColor" '
            f'stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{trazos}</svg>')
