"""Formateador automático APA 7 para documentos de Word."""
from .bibliografia import importar_bibliografia
from .citas import analizar_citas
from .config import load_config
from .formatter import format_document, format_file
from .indices import detectar_elementos
from .referencias import buscar_doi, formatear_referencia, ordenar_referencias
from .revision import revisar_documento

__all__ = [
    "load_config",
    "format_document",
    "format_file",
    "detectar_elementos",
    "analizar_citas",
    "revisar_documento",
    "formatear_referencia",
    "ordenar_referencias",
    "buscar_doi",
    "importar_bibliografia",
]
__version__ = "0.1.0"
