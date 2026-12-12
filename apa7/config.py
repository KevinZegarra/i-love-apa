"""Configuración por defecto del formateador APA 7 y carga de perfiles YAML."""
from __future__ import annotations

import copy
from pathlib import Path

import yaml

DEFAULTS: dict = {
    # "estudiante": sin encabezado corto, solo número de página.
    # "profesional": encabezado corto (running head) + número de página.
    "tipo_documento": "estudiante",
    "idioma": "es",  # es | en (afecta el formato de la fecha "hoy")
    "fuente": {"nombre": "Times New Roman", "tamano": 12},
    "pagina": {"tamano": "carta", "margenes_pulgadas": 1.0},  # carta | a4
    "parrafo": {
        "interlineado": 2.0,
        "sangria_primera_linea_pulgadas": 0.5,
        "justificado": False,  # APA 7 pide alineación a la izquierda
        "eliminar_parrafos_vacios": True,
    },
    "portada": {
        "activar": True,
        "lineas_arriba": 3,
        "titulo": "",
        "autor": "",
        "afiliacion": "",  # puede llevar varias líneas separadas por \n
        "curso": "",
        "docente": "",
        "fecha": "",  # texto libre o "hoy"
    },
    "encabezado": {"numero_pagina": True, "titulo_corto": ""},
    "resumen": {"titulos": ["resumen", "abstract"], "nueva_pagina": True},
    "referencias": {
        "titulos": [
            "referencias",
            "referencias bibliográficas",
            "bibliografía",
            "references",
        ],
        "ordenar_alfabeticamente": True,
        "nueva_pagina": True,
        "sangria_francesa_pulgadas": 0.5,
    },
    "cita_en_bloque": {
        "estilos": ["quote", "block text", "cita", "cita en bloque", "intense quote"],
        "sangria_pulgadas": 0.5,
    },
    "tablas": {"interlineado": 1.0},
}

FUENTES_APA = {
    "Times New Roman": 12,
    "Calibri": 11,
    "Arial": 11,
    "Georgia": 11,
    "Lucida Sans Unicode": 10,
    "Computer Modern": 10,
}


def deep_merge(base: dict, over: dict | None) -> dict:
    out = copy.deepcopy(base)
    for key, value in (over or {}).items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = deep_merge(out[key], value)
        else:
            out[key] = value
    return out


def validate(cfg: dict) -> None:
    if cfg["tipo_documento"] not in ("estudiante", "profesional"):
        raise ValueError("tipo_documento debe ser 'estudiante' o 'profesional'")
    if cfg["pagina"]["tamano"] not in ("carta", "a4"):
        raise ValueError("pagina.tamano debe ser 'carta' o 'a4'")
    if cfg["parrafo"]["interlineado"] <= 0:
        raise ValueError("parrafo.interlineado debe ser mayor que 0")
    if cfg["fuente"]["tamano"] <= 0:
        raise ValueError("fuente.tamano debe ser mayor que 0")
    if cfg["idioma"] not in ("es", "en"):
        raise ValueError("idioma debe ser 'es' o 'en'")


def load_config(path: str | Path | None = None, overrides: dict | None = None) -> dict:
    """DEFAULTS <- archivo YAML <- overrides (línea de comandos / front matter)."""
    cfg = copy.deepcopy(DEFAULTS)
    if path:
        data = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
        cfg = deep_merge(cfg, data)
    if overrides:
        cfg = deep_merge(cfg, overrides)
    validate(cfg)
    return cfg
