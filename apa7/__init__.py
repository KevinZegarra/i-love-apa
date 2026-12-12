"""Formateador automático APA 7 para documentos de Word."""
from .citas import analizar_citas
from .config import load_config
from .formatter import format_document, format_file
from .indices import detectar_elementos
from .revision import revisar_documento

__all__ = [
    "load_config",
    "format_document",
    "format_file",
    "detectar_elementos",
    "analizar_citas",
    "revisar_documento",
]
__version__ = "0.1.0"
