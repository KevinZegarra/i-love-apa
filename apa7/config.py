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
    "indice_general": {"activar": False, "titulo": "Contenido", "niveles": 3},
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
        "detectar_automaticamente": True,
        "min_palabras": 40,
    },
    "tablas": {"interlineado": 1.0},
    "tablas_figuras": {
        "rotulos": True,  # rótulo APA a las tablas/figuras que no lo tengan
        "indice_tablas": False,
        "indice_figuras": False,
        "titulos_tablas": {},  # {1: "Título", 2: "Otro"} por orden de aparición
        "titulos_figuras": {},
        "autonombrar": True,  # sin título propio: solo "Tabla N" / "Figura N"
        "titulo_indice_tablas": "Índice de tablas",
        "titulo_indice_figuras": "Índice de figuras",
    },
    "revision": {
        "resumen_min_palabras": 150,
        "resumen_max_palabras": 250,
        "parrafo_max_palabras": 350,
        "cita_larga_palabras": 40,
    },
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


def _normalizar_titulos(titulos, clave: str) -> dict[int, str]:
    """Convierte las claves (int o str) a int y comprueba que el título sea texto."""
    normalizados: dict[int, str] = {}
    for numero, titulo in (titulos or {}).items():
        try:
            valor = int(numero)
        except (TypeError, ValueError):
            raise ValueError(
                f"{clave} debe usar números como clave (se recibió {numero!r})"
            ) from None
        if valor < 1:
            raise ValueError(f"{clave} debe usar números positivos (se recibió {valor})")
        if not isinstance(titulo, str):
            raise ValueError(f"{clave}[{valor}] debe ser texto")
        normalizados[valor] = titulo
    return normalizados


def _normalizar_tablas_figuras(cfg: dict) -> None:
    tf = cfg["tablas_figuras"]
    for clave in ("titulos_tablas", "titulos_figuras"):
        tf[clave] = _normalizar_titulos(tf.get(clave), f"tablas_figuras.{clave}")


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
    ig = cfg["indice_general"]
    if not isinstance(ig.get("activar"), bool):
        raise ValueError("indice_general.activar debe ser true o false")
    titulo = ig.get("titulo")
    if not isinstance(titulo, str) or not titulo.strip():
        raise ValueError("indice_general.titulo no puede estar vacío")
    niveles = ig.get("niveles")
    if not isinstance(niveles, int) or isinstance(niveles, bool):
        raise ValueError("indice_general.niveles debe ser un entero")
    if niveles <= 0:
        raise ValueError("indice_general.niveles debe ser mayor que cero")
    tf = cfg["tablas_figuras"]
    for clave in ("rotulos", "indice_tablas", "indice_figuras", "autonombrar"):
        if not isinstance(tf.get(clave), bool):
            raise ValueError(f"tablas_figuras.{clave} debe ser true o false")
    _normalizar_tablas_figuras(cfg)
    for clave in ("titulo_indice_tablas", "titulo_indice_figuras"):
        valor = tf.get(clave)
        if not isinstance(valor, str) or not valor.strip():
            raise ValueError(f"tablas_figuras.{clave} no puede estar vacío")

    rev = cfg["revision"]
    for clave in (
        "resumen_min_palabras",
        "resumen_max_palabras",
        "parrafo_max_palabras",
        "cita_larga_palabras",
    ):
        valor = rev.get(clave)
        if not isinstance(valor, int) or isinstance(valor, bool):
            raise ValueError(f"revision.{clave} debe ser un entero")
        if valor <= 0:
            raise ValueError(f"revision.{clave} debe ser mayor que cero")
    if rev["resumen_min_palabras"] >= rev["resumen_max_palabras"]:
        raise ValueError(
            "revision.resumen_min_palabras debe ser menor que "
            "revision.resumen_max_palabras"
        )

    cita = cfg["cita_en_bloque"]
    if not isinstance(cita.get("detectar_automaticamente"), bool):
        raise ValueError(
            "cita_en_bloque.detectar_automaticamente debe ser true o false"
        )
    minimo = cita.get("min_palabras")
    if not isinstance(minimo, int) or isinstance(minimo, bool):
        raise ValueError("cita_en_bloque.min_palabras debe ser un entero")
    if minimo <= 0:
        raise ValueError("cita_en_bloque.min_palabras debe ser mayor que cero")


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
