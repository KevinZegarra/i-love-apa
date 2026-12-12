"""Revisión APA 7 de un documento, sin modificarlo.

Cada regla es una función pequeña que devuelve una lista de advertencias; la
lista :data:`REGLAS` las recorre en orden y es el único punto a tocar para
añadir o quitar comprobaciones.
"""
from __future__ import annotations

import re
from datetime import date
from pathlib import Path

from .citas import _analizar, _clave_anio
from .config import load_config
from .formatter import _classify, _norm
from .indices import _cargar

_ORDEN = {"error": 0, "aviso": 1, "info": 2}
_NIVEL_ESTILO = re.compile(r"^(?:heading|título|titulo|encabezado)\s*(\d)$")
_ARTICULO = re.compile(
    r"\b(?:revista|journal)\b|\bvol\.?\s*\d+|\b\d+\s*\(\s*\d+\s*\)",
    re.IGNORECASE,
)


def _advertencia(id_: str, gravedad: str, categoria: str, mensaje: str,
                 ubicacion: str) -> dict:
    return {
        "id": id_,
        "gravedad": gravedad,
        "categoria": categoria,
        "mensaje": mensaje,
        "ubicacion": ubicacion,
    }


# --------------------------------------------------------------------------- contexto
def _contexto(doc, cfg: dict) -> dict:
    abs_titles = {_norm(t) for t in cfg["resumen"]["titulos"]}
    ref_titles = {_norm(t) for t in cfg["referencias"]["titulos"]}
    special = abs_titles | ref_titles
    parrafos = list(doc.paragraphs)
    tipos = [_classify(p, cfg, special) for p in parrafos]

    inicio_resumen = None
    inicio_refs = None
    for i, (tipo, _) in enumerate(tipos):
        if tipo != "heading":
            continue
        clave = _norm(parrafos[i].text)
        if inicio_resumen is None and clave in abs_titles:
            inicio_resumen = i
        if clave in ref_titles:
            inicio_refs = i
            break

    analisis = _analizar(doc, cfg)
    return {
        "cfg": cfg,
        "parrafos": parrafos,
        "tipos": tipos,
        "inicio_resumen": inicio_resumen,
        "inicio_refs": inicio_refs,
        "fin_cuerpo": inicio_refs if inicio_refs is not None else len(parrafos),
        "analisis": analisis,
        "referencias": analisis["referencias"],
    }


# --------------------------------------------------------------------------- referencias
def _ref_sin_anio(ctx: dict) -> list[dict]:
    return [
        _advertencia(
            "ref_sin_anio", "error", "referencias",
            f"La referencia {r['numero']} no tiene año "
            "(usa (2021), (s. f.) o (n.d.)).",
            f"Referencia {r['numero']}",
        )
        for r in ctx["referencias"]
        if not r["anio"]
    ]


def _ref_sin_doi(ctx: dict) -> list[dict]:
    advertencias = []
    for r in ctx["referencias"]:
        texto = r["texto"]
        if not _ARTICULO.search(texto):
            continue
        bajo = texto.casefold()
        if "doi" in bajo or "http" in bajo:
            continue
        advertencias.append(_advertencia(
            "ref_sin_doi", "info", "referencias",
            f"La referencia {r['numero']} parece un artículo pero no incluye "
            "DOI ni enlace.",
            f"Referencia {r['numero']}",
        ))
    return advertencias


def _ref_sin_punto_final(ctx: dict) -> list[dict]:
    advertencias = []
    for r in ctx["referencias"]:
        texto = r["texto"].rstrip()
        if not texto or texto.endswith("."):
            continue
        cola = texto.rsplit(" ", 1)[-1].casefold()
        if texto.endswith("/") or "doi.org/" in cola or cola.startswith("http"):
            continue  # un DOI o enlace no lleva punto final en APA
        advertencias.append(_advertencia(
            "ref_sin_punto_final", "aviso", "referencias",
            f"La referencia {r['numero']} no termina en punto.",
            f"Referencia {r['numero']}",
        ))
    return advertencias


def _ref_desordenada(ctx: dict) -> list[dict]:
    claves = [_norm(r["texto"]) for r in ctx["referencias"]]
    if len(claves) < 2 or claves == sorted(claves):
        return []
    return [_advertencia(
        "ref_desordenada", "aviso", "referencias",
        "La lista de referencias no está en orden alfabético.",
        "Referencias",
    )]


def _ref_duplicada(ctx: dict) -> list[dict]:
    vistos: dict[str, int] = {}
    advertencias = []
    for r in ctx["referencias"]:
        clave = _norm(r["texto"])
        if clave in vistos:
            advertencias.append(_advertencia(
                "ref_duplicada", "aviso", "referencias",
                f"La referencia {r['numero']} está duplicada "
                f"(coincide con la {vistos[clave]}).",
                f"Referencia {r['numero']}",
            ))
        else:
            vistos[clave] = r["numero"]
    return advertencias


def _ref_anio_invalido(ctx: dict) -> list[dict]:
    actual = date.today().year
    advertencias = []
    for r in ctx["referencias"]:
        base, _ = _clave_anio(r["anio"])
        if not re.fullmatch(r"\d{4}", base):
            continue
        valor = int(base)
        if valor < 1800 or valor > actual:
            advertencias.append(_advertencia(
                "ref_anio_invalido", "aviso", "referencias",
                f"La referencia {r['numero']} tiene un año fuera de rango: {base}.",
                f"Referencia {r['numero']}",
            ))
    return advertencias


# --------------------------------------------------------------------------- citas
def _cita_sin_referencia(ctx: dict) -> list[dict]:
    return [
        _advertencia(
            "cita_sin_referencia", "error", "citas",
            f"La cita «{c['texto']}» no tiene referencia en la lista.",
            f"Párrafo {c['parrafo']}",
        )
        for c in ctx["analisis"]["citas_sin_referencia"]
    ]


def _ref_sin_cita(ctx: dict) -> list[dict]:
    return [
        _advertencia(
            "ref_sin_cita", "aviso", "citas",
            f"La referencia {r['numero']} no se cita en el texto.",
            f"Referencia {r['numero']}",
        )
        for r in ctx["analisis"]["referencias_sin_cita"]
    ]


# --------------------------------------------------------------------------- estructura
def _falta_resumen(ctx: dict) -> list[dict]:
    if ctx["inicio_resumen"] is not None:
        return []
    return [_advertencia(
        "falta_resumen", "info", "estructura",
        "El documento no tiene sección de resumen (Resumen/Abstract).",
        "Documento",
    )]


def _falta_referencias(ctx: dict) -> list[dict]:
    if ctx["inicio_refs"] is not None:
        return []
    return [_advertencia(
        "falta_referencias", "aviso", "estructura",
        "El documento no tiene sección de referencias.",
        "Documento",
    )]


def _siguiente_titulo(ctx: dict, inicio: int) -> int:
    for i in range(inicio + 1, len(ctx["parrafos"])):
        if ctx["tipos"][i][0] == "heading":
            return i
    return len(ctx["parrafos"])


def _resumen_longitud(ctx: dict) -> list[dict]:
    inicio = ctx["inicio_resumen"]
    if inicio is None:
        return []
    fin = _siguiente_titulo(ctx, inicio)
    palabras = 0
    for i in range(inicio + 1, fin):
        tipo, _ = ctx["tipos"][i]
        if tipo != "body":
            continue
        texto = " ".join(ctx["parrafos"][i].text.split())
        if not texto:
            continue
        clave = _norm(texto)
        if clave.startswith("palabras clave") or clave.startswith("keywords"):
            continue
        palabras += len(texto.split())
    minimo = ctx["cfg"]["revision"]["resumen_min_palabras"]
    maximo = ctx["cfg"]["revision"]["resumen_max_palabras"]
    if minimo <= palabras <= maximo:
        return []
    return [_advertencia(
        "resumen_longitud", "aviso", "estructura",
        f"El resumen tiene {palabras} palabras "
        f"(se esperan entre {minimo} y {maximo}).",
        "Resumen",
    )]


def _nivel_estilo(p) -> int | None:
    nombre = (p.style.name if p.style is not None else "").strip().lower()
    coincidencia = _NIVEL_ESTILO.match(nombre)
    return int(coincidencia.group(1)) if coincidencia else None


def _titulos_saltados(ctx: dict) -> list[dict]:
    anterior = None
    advertencias = []
    for i, parrafo in enumerate(ctx["parrafos"]):
        nivel = _nivel_estilo(parrafo)
        if nivel is None:
            continue
        if anterior is not None and nivel > anterior + 1:
            advertencias.append(_advertencia(
                "titulos_saltados", "aviso", "estructura",
                f"El título «{parrafo.text.strip()}» salta del nivel "
                f"{anterior} al {nivel}.",
                f"Párrafo {i + 1}",
            ))
        anterior = nivel
    return advertencias


# --------------------------------------------------------------------------- redacción
def _estilos_bloque(cfg: dict) -> set[str]:
    return {e.strip().casefold() for e in cfg["cita_en_bloque"]["estilos"]}


def _cita_larga_sin_bloque(ctx: dict) -> list[dict]:
    minimo = ctx["cfg"]["revision"]["cita_larga_palabras"]
    bloque = _estilos_bloque(ctx["cfg"])
    advertencias = []
    for i in range(ctx["fin_cuerpo"]):
        tipo, _ = ctx["tipos"][i]
        parrafo = ctx["parrafos"][i]
        estilo = (
            parrafo.style.name if parrafo.style is not None else ""
        ).strip().casefold()
        if tipo != "body" or estilo in bloque:
            continue
        texto = parrafo.text.strip()
        if len(texto) < 2:
            continue
        entre_comillas = (
            (texto[0] in "\"“" and texto[-1] in "\"”")
            or (texto[0] == "'" and texto[-1] == "'")
        )
        if not entre_comillas:
            continue
        palabras = len(texto[1:-1].split())
        if palabras >= minimo:
            advertencias.append(_advertencia(
                "cita_larga_sin_bloque", "aviso", "redaccion",
                f"La cita entre comillas del párrafo {i + 1} tiene "
                f"{palabras} palabras; usa cita en bloque ({minimo} o más).",
                f"Párrafo {i + 1}",
            ))
    return advertencias


def _parrafo_muy_largo(ctx: dict) -> list[dict]:
    maximo = ctx["cfg"]["revision"]["parrafo_max_palabras"]
    advertencias = []
    for i in range(ctx["fin_cuerpo"]):
        tipo, _ = ctx["tipos"][i]
        if tipo != "body":
            continue
        palabras = len(ctx["parrafos"][i].text.split())
        if palabras > maximo:
            advertencias.append(_advertencia(
                "parrafo_muy_largo", "info", "redaccion",
                f"El párrafo {i + 1} tiene {palabras} palabras "
                f"(máximo {maximo}).",
                f"Párrafo {i + 1}",
            ))
    return advertencias


def _ampersand_en_espanol(ctx: dict) -> list[dict]:
    if ctx["cfg"]["idioma"] != "es":
        return []
    return [
        _advertencia(
            "ampersand_en_espanol", "info", "redaccion",
            f"La cita «{c['texto']}» usa «&» en un documento en español; "
            "usa «y».",
            f"Párrafo {c['parrafo']}",
        )
        for c in ctx["analisis"]["citas"]
        if "&" in c["texto"]
    ]


def _espacios_dobles(ctx: dict) -> list[dict]:
    advertencias = []
    for i in range(ctx["fin_cuerpo"]):
        tipo, _ = ctx["tipos"][i]
        if tipo != "body":
            continue
        if "  " in ctx["parrafos"][i].text:
            advertencias.append(_advertencia(
                "espacios_dobles", "info", "redaccion",
                f"El párrafo {i + 1} tiene espacios dobles.",
                f"Párrafo {i + 1}",
            ))
    return advertencias


# --------------------------------------------------------------------------- API
REGLAS = [
    _ref_sin_anio,
    _ref_sin_doi,
    _ref_sin_punto_final,
    _ref_desordenada,
    _ref_duplicada,
    _ref_anio_invalido,
    _cita_sin_referencia,
    _ref_sin_cita,
    _falta_resumen,
    _falta_referencias,
    _resumen_longitud,
    _titulos_saltados,
    _cita_larga_sin_bloque,
    _parrafo_muy_largo,
    _ampersand_en_espanol,
    _espacios_dobles,
]


def revisar_documento(ruta: str | Path, cfg: dict | None = None) -> dict:
    """Revisa un documento APA 7 sin modificarlo y devuelve advertencias.

    ``ruta`` puede ser ``.docx``, ``.md`` o ``.txt``. ``cfg`` es una
    configuración ya cargada (por omisión, los valores por defecto). Devuelve::

        {"advertencias": [{"id", "gravedad", "categoria", "mensaje",
                           "ubicacion"}],
         "resumen": {"errores", "avisos", "informativos"}}

    ``gravedad`` es ``"error"``, ``"aviso"`` o ``"info"``; ``categoria`` es
    ``"referencias"``, ``"citas"``, ``"estructura"`` o ``"redaccion"``. Las
    advertencias salen ordenadas de mayor a menor gravedad.
    """
    cfg = cfg if cfg is not None else load_config()
    doc = _cargar(Path(ruta))
    ctx = _contexto(doc, cfg)

    advertencias: list[dict] = []
    for regla in REGLAS:
        advertencias.extend(regla(ctx))
    advertencias.sort(key=lambda a: _ORDEN[a["gravedad"]])

    resumen = {
        "errores": sum(a["gravedad"] == "error" for a in advertencias),
        "avisos": sum(a["gravedad"] == "aviso" for a in advertencias),
        "informativos": sum(a["gravedad"] == "info" for a in advertencias),
    }
    return {"advertencias": advertencias, "resumen": resumen}
