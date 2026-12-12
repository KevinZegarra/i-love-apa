"""Formateador automático APA 7 para documentos de Word."""
from .config import load_config
from .formatter import format_document, format_file

__all__ = ["load_config", "format_document", "format_file"]
__version__ = "0.1.0"
