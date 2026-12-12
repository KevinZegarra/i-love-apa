"""Análisis de citas y referencias de un documento APA 7.

El módulo es de solo lectura: abre el archivo (.docx, .md o .txt), extrae las
citas del cuerpo y las entradas de la lista de referencias, y las compara con
reglas heurísticas. No modifica el archivo ni usa IA.
"""
from __future__ import annotations

import re
import unicodedata
from pathlib import Path

from .config import load_config
from .formatter import _classify, _norm
from .indices import _cargar

# Un año puede ser 2021, 2021a, "s. f." o "n.d.".
_ANIO = r"(?:\d{4}[a-z]?|s\.\s*f\.|n\.\s*d\.)"
# Localizador opcional tras el año: ", p. 45", ", pp. 45-47", ", párr. 3".
_LOCALIZADOR = r"(?:,\s*(?:p{1,2}\.\s*|p[áa]rr\.\s*)\d+(?:\s*[-–]\s*\d+)?)?"

_PARENTESIS = re.compile(r"\(([^()]*)\)")
_SEGMENTO_CITA = re.compile(
    r"^(?P<autor>.+?),\s*(?P<anio>" + _ANIO + r")" + _LOCALIZADOR + r"\s*$",
    re.IGNORECASE | re.DOTALL,
)
_ANIO_NARRATIVO = re.compile(
    r"\((?P<anio>" + _ANIO + r")" + _LOCALIZADOR + r"\)", re.IGNORECASE
)
_ANIO_REFERENCIA = re.compile(r"\((?P<anio>" + _ANIO + r")\)", re.IGNORECASE)

# Conectores que pueden anteceder a la cita narrativa ("Según García (2021)").
_CONECTOR_INICIAL = re.compile(
    r"^(?:v[ée]ase(?:n)?|ver|cf\.|por\s+ejemplo|e\.g\.|i\.e\.)\s+", re.IGNORECASE
)
_CONECTORES_MAYUSCULA = {"segun", "conforme", "como", "according"}

# Palabras que forman parte de un nombre de autor y no lo delimitan.
_PARTICULAS = {
    "y", "e", "and", "&", "de", "del", "la", "las", "los", "el",
    "van", "von", "da", "dos", "der", "den", "et", "al",
}

# Autores que en realidad son referencias a elementos del documento.
_AUTORES_NO = {
    "n", "p", "pp", "pag", "pagina", "figura", "tabla", "ecuacion",
    "ver", "vease", "nota",
}


# --------------------------------------------------------------------------- texto
def _sin_tildes(texto: str) -> str:
    t = unicodedata.normalize("NFKD", texto)
    return "".join(c for c in t if not unicodedata.combining(c))


def _clave_autor(texto: str) -> str:
    """Minúsculas, sin tildes ni signos; "&" y "and" equivalen a "y"."""
    t = _sin_tildes(texto).casefold()
    t = re.sub(r"\band\b", " y ", t)
    t = t.replace("&", " y ")
    t = re.sub(r"[^\w\s]", " ", t)
    return " ".join(t.split())


def _clave_anio(anio: str) -> tuple[str, str]:
    """Devuelve ``(año base, letra)``; "s. f." y "n.d." equivalen a sin fecha."""
    t = _sin_tildes(anio).casefold().replace(" ", "")
    if t in {"s.f.", "sf", "n.d.", "nd"}:
        return ("sin fecha", "")
    m = re.fullmatch(r"(\d{4})([a-z]?)", t)
    if m:
        return (m.group(1), m.group(2))
    return (t, "")


def _anio_compatible(anio_cita: str, anio_ref: str) -> bool:
    """Compara años; la letra de la cita solo cuenta si la cita la trae."""
    base_cita, letra_cita = _clave_anio(anio_cita)
    base_ref, letra_ref = _clave_anio(anio_ref)
    if not base_cita or base_cita != base_ref:
        return False
    if letra_cita:
        return letra_cita == letra_ref
    return True


def _primer_autor_cita(autor: str) -> str:
    """Primer autor de una cita: corta en "y", "&", "and", "et al." o coma."""
    t = autor.strip()
    corte = re.search(
        r"(?:\s+et\s+al\.?)"
        r"|(?:\s+y\s+)"
        r"|(?:\s+e\s+(?=[A-ZÁÉÍÓÚÑ]))"
        r"|(?:\s+and\s+)"
        r"|(?:\s*&\s*)"
        r"|,",
        t,
    )
    if corte:
        t = t[: corte.start()]
    return t.strip(" ,;.")


def _primer_autor_referencia(autor: str) -> str:
    """Primer apellido; si no hay coma, se conserva el nombre completo (organismo)."""
    t = autor.strip().strip(".,;")
    if "," in t:
        t = t.split(",", 1)[0]
    return t.strip()


# --------------------------------------------------------------------------- citas
def _autor_plausible(autor: str) -> bool:
    a = autor.strip()
    if not a or "=" in a or re.search(r"\d", a):
        return False
    if not re.search(r"[^\W\d_]", a):
        return False
    return bool(_clave_autor(a)) and _clave_autor(a) not in _AUTORES_NO


def _sin_conector(texto: str) -> str:
    return _CONECTOR_INICIAL.sub("", texto, count=1).strip()


def _citas_entre_parentesis(texto: str):
    for grupo in _PARENTESIS.finditer(texto):
        contenido = grupo.group(1)
        if "=" in contenido:  # fórmulas como (n = 30)
            continue
        for segmento in re.finditer(r"[^;]+", contenido):
            candidato = segmento.group().strip()
            if not candidato:
                continue
            coincidencia = _SEGMENTO_CITA.match(candidato)
            if not coincidencia:
                continue
            autor = _sin_conector(coincidencia.group("autor"))
            if not _autor_plausible(autor):
                continue
            yield {
                "texto": f"({candidato})",
                "autor": autor,
                "anio": " ".join(coincidencia.group("anio").split()),
                "_pos": grupo.start(1) + segmento.start(),
            }


def _nucleo(token: str) -> str:
    return _sin_tildes(token.strip("()[]{}.,;:!?\"'«»“”—-")).casefold()


def _inicia_mayuscula(token: str) -> bool:
    nucleo = token.strip("()[]{}.,;:!?\"'«»“”—-")
    return bool(nucleo) and nucleo[0].isalpha() and nucleo[0].isupper()


def _autor_antes(texto: str) -> tuple[str, int] | None:
    """Frase de autor inmediatamente antes de un "(año)" narrativo."""
    tokens = list(re.finditer(r"\S+", texto))
    i = len(tokens) - 1
    seleccion: list[re.Match] = []
    while i >= 0:
        token = tokens[i].group()
        nucleo = _nucleo(token)
        if nucleo and (nucleo in _PARTICULAS or _inicia_mayuscula(token)):
            seleccion.insert(0, tokens[i])
            i -= 1
            continue
        break
    while seleccion:
        token = seleccion[0].group()
        nucleo = _nucleo(token)
        if (nucleo in _PARTICULAS and not _inicia_mayuscula(token)) or (
            nucleo in _CONECTORES_MAYUSCULA
        ):
            seleccion.pop(0)
        else:
            break
    if not seleccion:
        return None
    autor = " ".join(t.group() for t in seleccion).strip(" ,;")
    if not _autor_plausible(autor):
        return None
    return autor, seleccion[0].start()


def _citas_narrativas(texto: str):
    for coincidencia in _ANIO_NARRATIVO.finditer(texto):
        datos = _autor_antes(texto[: coincidencia.start()])
        if datos is None:
            continue
        autor, inicio = datos
        yield {
            "texto": texto[inicio: coincidencia.end()],
            "autor": autor,
            "anio": " ".join(coincidencia.group("anio").split()),
            "_pos": inicio,
        }


def _citas_en_texto(texto: str) -> list[dict]:
    encontradas = list(_citas_entre_parentesis(texto)) + list(_citas_narrativas(texto))
    encontradas.sort(key=lambda c: c["_pos"])
    return encontradas


# --------------------------------------------------------------------------- referencias
def _datos_referencia(texto: str) -> tuple[str, str]:
    coincidencia = _ANIO_REFERENCIA.search(texto)
    if not coincidencia:
        return _primer_autor_referencia(texto), ""
    autor = _primer_autor_referencia(texto[: coincidencia.start()])
    return autor, " ".join(coincidencia.group("anio").split())


def _comparar(citas: list[dict], referencias: list[dict]) -> dict:
    claves = [_clave_autor(r["autor"]) for r in referencias]
    sin_referencia: list[dict] = []
    usadas: set[int] = set()
    for cita in citas:
        clave = _clave_autor(_primer_autor_cita(cita["autor"]))
        candidatas = [
            r
            for r, ref_clave in zip(referencias, claves)
            if ref_clave == clave and _anio_compatible(cita["anio"], r["anio"])
        ]
        if not candidatas:
            sin_referencia.append(cita)
            continue
        letra = _clave_anio(cita["anio"])[1]
        if letra:  # la cita distingue la letra: una sola referencia
            usadas.add(candidatas[0]["numero"])
        else:  # sin letra: cualquiera de ese año satisface la cita
            usadas.update(r["numero"] for r in candidatas)
    sin_cita = [
        {"numero": r["numero"], "texto": r["texto"]}
        for r in referencias
        if r["numero"] not in usadas
    ]
    return {
        "citas": citas,
        "referencias": referencias,
        "citas_sin_referencia": sin_referencia,
        "referencias_sin_cita": sin_cita,
    }


# --------------------------------------------------------------------------- API
def _analizar(doc, cfg: dict) -> dict:
    abs_titles = {_norm(t) for t in cfg["resumen"]["titulos"]}
    ref_titles = {_norm(t) for t in cfg["referencias"]["titulos"]}
    special = abs_titles | ref_titles
    parrafos = list(doc.paragraphs)

    inicio_refs = None
    for i, parrafo in enumerate(parrafos):
        tipo, _ = _classify(parrafo, cfg, special)
        if tipo == "heading" and _norm(parrafo.text) in ref_titles:
            inicio_refs = i
            break

    fin_cuerpo = inicio_refs if inicio_refs is not None else len(parrafos)
    citas: list[dict] = []
    for numero, parrafo in enumerate(parrafos[:fin_cuerpo], start=1):
        texto = parrafo.text
        if not texto.strip():
            continue
        for cita in _citas_en_texto(texto):
            cita["parrafo"] = numero
            citas.append(cita)
    citas.sort(key=lambda c: c["_pos"])
    for cita in citas:
        del cita["_pos"]

    referencias: list[dict] = []
    if inicio_refs is not None:
        numero = 0
        for parrafo in parrafos[inicio_refs + 1:]:
            tipo, _ = _classify(parrafo, cfg, special)
            if tipo == "heading":
                break
            if tipo != "body":
                continue
            texto = " ".join(parrafo.text.split())
            if not texto:
                continue
            numero += 1
            autor, anio = _datos_referencia(texto)
            referencias.append({
                "numero": numero,
                "texto": texto,
                "autor": autor,
                "anio": anio,
            })

    return _comparar(citas, referencias)


def analizar_citas(ruta: str | Path) -> dict:
    """Compara las citas del cuerpo con la lista de referencias.

    ``ruta`` puede ser ``.docx``, ``.md`` o ``.txt`` y no se modifica. El cuerpo
    termina en el título de referencias (Referencias, Bibliografía, References…).
    Devuelve::

        {"citas": [{"texto", "autor", "anio", "parrafo"}],
         "referencias": [{"numero", "texto", "autor", "anio"}],
         "citas_sin_referencia": [{"texto", "autor", "anio", "parrafo"}],
         "referencias_sin_cita": [{"numero", "texto"}]}

    ``parrafo`` es el número de párrafo del documento (1 = primero) y
    ``numero`` el orden de la referencia. La comparación normaliza tildes,
    mayúsculas y los conectores "&"/"y"/"and", y usa el primer autor más el año
    (con su letra, si la cita la trae). "et al." coincide con el primer autor.
    """
    doc = _cargar(Path(ruta))
    return _analizar(doc, load_config())
