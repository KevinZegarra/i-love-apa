"""Funciones de apoyo para conectar Streamlit con el núcleo APA 7."""
from __future__ import annotations

import tempfile
from pathlib import Path

from apa7.config import load_config
from apa7.formatter import format_file

SUPPORTED_EXTENSIONS = ("docx", "md", "txt")
ROOT_DIR = Path(__file__).resolve().parent.parent
PERFILES_DIR = ROOT_DIR / "perfiles"

STAT_LABELS = {
    "portada": "Portada generada",
    "titulo": "Títulos principales",
    "titulo_repetido_en_cuerpo": "Título repetido en cuerpo",
    "parrafos": "Párrafos de cuerpo",
    "parrafos_resumen": "Párrafos de resumen",
    "parrafos_vacios_eliminados": "Párrafos vacíos eliminados",
    "citas_en_bloque": "Citas en bloque",
    "listas": "Elementos de lista",
    "leyendas": "Leyendas de tabla/figura",
    "figuras": "Figuras",
    "referencias": "Referencias",
    "referencias_ordenadas": "Referencias ordenadas",
    "tablas": "Tablas formateadas",
}


def list_profiles(perfiles_dir: Path | None = None) -> dict[str, Path | None]:
    """Devuelve un mapa {etiqueta_visible: ruta_yaml_o_None} con los perfiles disponibles."""
    directory = perfiles_dir if perfiles_dir is not None else PERFILES_DIR
    profiles: dict[str, Path | None] = {"Por defecto (APA 7 base)": None}
    if directory.is_dir():
        for yaml_path in sorted(directory.glob("*.yaml")):
            nombre = yaml_path.stem.replace("_", " ").capitalize()
            profiles[f"{nombre} ({yaml_path.name})"] = yaml_path
    return profiles


def load_profile_config(profile_path: Path | None) -> dict:
    """Carga la configuración base usando únicamente `apa7.config.load_config`."""
    return load_config(profile_path)


def build_overrides(
    *,
    tipo_documento: str,
    idioma: str,
    fuente_nombre: str,
    fuente_tamano: float,
    pagina_tamano: str,
    justificado: bool,
    ordenar_referencias: bool,
    portada_activar: bool,
    portada_titulo: str,
    portada_autor: str,
    portada_afiliacion: str,
    portada_curso: str,
    portada_docente: str,
    portada_fecha: str,
    titulo_corto: str,
    base_cfg: dict | None = None,
) -> dict:
    """Construye el diccionario `overrides` compatible con `format_file`."""
    portada_over: dict[str, object] = {
        "activar": bool(portada_activar),
        "autor": portada_autor.strip(),
        "afiliacion": portada_afiliacion.strip(),
        "curso": portada_curso.strip(),
        "docente": portada_docente.strip(),
        "fecha": portada_fecha.strip(),
    }
    titulo_limpio = portada_titulo.strip()
    base_titulo = (base_cfg or {}).get("portada", {}).get("titulo", "")
    if titulo_limpio or base_titulo:
        portada_over["titulo"] = titulo_limpio

    return {
        "tipo_documento": tipo_documento,
        "idioma": idioma,
        "fuente": {
            "nombre": fuente_nombre,
            "tamano": float(fuente_tamano),
        },
        "pagina": {
            "tamano": pagina_tamano,
        },
        "parrafo": {
            "justificado": bool(justificado),
        },
        "portada": portada_over,
        "encabezado": {
            "titulo_corto": titulo_corto.strip(),
        },
        "referencias": {
            "ordenar_alfabeticamente": bool(ordenar_referencias),
        },
    }


def format_uploaded_bytes(
    file_name: str,
    file_bytes: bytes,
    cfg: dict,
    overrides: dict,
) -> tuple[bytes, str, dict]:
    """Guarda temporalmente el archivo subido, aplica `format_file` y retorna bytes y resumen."""
    safe_name = Path(file_name).name
    if not safe_name:
        raise ValueError("El nombre del archivo subido no es válido.")

    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir)
        src = tmp_path / safe_name
        src.write_bytes(file_bytes)
        dst = tmp_path / f"{src.stem}_APA7.docx"
        stats = format_file(src, dst, cfg=cfg, overrides=overrides)
        return dst.read_bytes(), dst.name, stats


def format_stats_rows(stats: dict) -> list[tuple[str, int]]:
    """Convierte el diccionario de estadísticas en filas legibles en español."""
    rows: list[tuple[str, int]] = []
    for key, value in sorted(stats.items()):
        if key.startswith("titulos_nivel_"):
            label = f"Títulos nivel {key.removeprefix('titulos_nivel_')}"
        else:
            label = STAT_LABELS.get(key, key.replace("_", " ").capitalize())
        rows.append((label, int(value)))
    return rows
