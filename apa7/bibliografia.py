"""Importación de bibliografías BibTeX y RIS al formato de datos APA 7.

El módulo usa solo la biblioteca estándar. Convierte cada entrada en un
diccionario ``{"tipo": ..., "datos": {...}}`` compatible con
``apa7.referencias.formatear_referencia``. Las entradas que no se pueden
interpretar se devuelven con la clave ``"error"`` en lugar de detener la
importación.
"""
from __future__ import annotations

import re
import unicodedata

# Tipos BibTeX admitidos y su equivalente en el núcleo.
_TIPOS_BIBTEX = {
    "article": "articulo",
    "book": "libro",
    "inproceedings": "articulo",
    "phdthesis": "tesis",
    "mastersthesis": "tesis",
    "techreport": "informe",
    "misc": "web",
    "online": "web",
}

# Tipos RIS admitidos y su equivalente en el núcleo.
_TIPOS_RIS = {
    "JOUR": "articulo",
    "BOOK": "libro",
    "CPAPER": "articulo",
    "CONF": "articulo",
    "THES": "tesis",
    "RPRT": "informe",
    "ELEC": "web",
    "WEB": "web",
    "ONLINE": "web",
    "MISC": "web",
    "GEN": "web",
}

# Entradas BibTeX que no son referencias bibliográficas.
_IGNORAR_BIBTEX = {"comment", "preamble", "string"}

_MESES = [
    "enero", "febrero", "marzo", "abril", "mayo", "junio",
    "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
]

# Partículas que forman parte de un apellido compuesto.
_PARTICULAS = {
    "de", "del", "la", "las", "los", "van", "von",
    "da", "dos", "der", "den", "y", "e",
}


# ---------------------------------------------------------------------------
# Limpieza de LaTeX
# ---------------------------------------------------------------------------

_ACENTOS = {
    "'": "\u0301",
    "`": "\u0300",
    "^": "\u0302",
    '"': "\u0308",
    "~": "\u0303",
    "=": "\u0304",
    ".": "\u0307",
}

_LETRAS = {
    "ss": "ß",
    "ae": "æ",
    "AE": "Æ",
    "oe": "œ",
    "OE": "Œ",
    "aa": "å",
    "AA": "Å",
    "o": "ø",
    "O": "Ø",
    "l": "ł",
    "L": "Ł",
}

_ESPECIALES = {
    "&": "&",
    "%": "%",
    "$": "$",
    "#": "#",
    "_": "_",
    "textasciitilde": "~",
    "textbackslash": "\\",
    "textendash": "–",
    "textemdash": "—",
}


def _limpiar_latex(texto) -> str:
    """Convierte acentos LaTeX básicos y quita llaves de agrupación."""
    if not texto:
        return ""
    texto = str(texto)

    # Llaves escapadas: se protegen para que no las elimine el paso final.
    texto = texto.replace(r"\{", "\uE000").replace(r"\}", "\uE001")

    # \i y \j sin punto, para que los acentos puedan aplicarse después.
    texto = re.sub(r"\\([ij])\b", lambda m: m.group(1), texto)

    # Acentos: \'a, \'{a}, {\'a}, \~n, \"u, etc.
    texto = re.sub(
        r"\\(['`^\"~=.])\s*\{?([A-Za-z])\}?",
        lambda m: m.group(2) + _ACENTOS[m.group(1)],
        texto,
    )

    # Cedilla: \c{c}.
    texto = re.sub(
        r"\\c\s*\{?([A-Za-z])\}?",
        lambda m: m.group(1) + "\u0327",
        texto,
    )

    # Letras especiales: \ss, \ae, \oe, \aa, \o, \l...
    texto = re.sub(
        r"\\(ss|ae|AE|oe|OE|aa|AA|o|O|l|L)\b",
        lambda m: _LETRAS[m.group(1)],
        texto,
    )

    # ~ sin escape es un espacio no separable en BibTeX.
    texto = texto.replace("~", " ")

    # Caracteres escapados.
    texto = re.sub(
        r"\\(textasciitilde|textbackslash|textendash|textemdash|&|%|\$|#|_)",
        lambda m: _ESPECIALES[m.group(1)],
        texto,
    )

    texto = texto.replace("{", "").replace("}", "")
    texto = texto.replace("\uE000", "{").replace("\uE001", "}")
    texto = unicodedata.normalize("NFC", texto)
    return re.sub(r"\s+", " ", texto).strip()


# ---------------------------------------------------------------------------
# Autores
# ---------------------------------------------------------------------------

def _parse_autor(parte: str) -> dict | None:
    """Convierte "Apellido, Nombre" o "Nombre Apellido" en datos de autor."""
    parte = (parte or "").strip()
    if not parte:
        return None
    if "," in parte:
        apellido, nombres = parte.split(",", 1)
        apellido = _limpiar_latex(apellido)
        nombres = _limpiar_latex(nombres)
        if not apellido and not nombres:
            return None
        return {"apellido": apellido, "nombres": nombres}

    palabras = _limpiar_latex(parte).split()
    if not palabras:
        return None
    if len(palabras) == 1:
        return {"apellido": palabras[0], "nombres": ""}

    # "Juan de la Cruz" -> apellido "de la Cruz", nombres "Juan".
    indice = len(palabras) - 1
    while indice > 0 and palabras[indice - 1].casefold() in _PARTICULAS:
        indice -= 1
    return {
        "apellido": " ".join(palabras[indice:]),
        "nombres": " ".join(palabras[:indice]),
    }


def _dividir_autores_bibtex(valor: str) -> list[str]:
    """Separa por " and " solo fuera de llaves (autores corporativos)."""
    partes: list[str] = []
    nivel = 0
    inicio = 0
    indice = 0
    while indice < len(valor):
        caracter = valor[indice]
        if caracter == "{":
            nivel += 1
        elif caracter == "}":
            nivel = max(0, nivel - 1)
        elif nivel == 0 and valor[indice:indice + 5].casefold() == " and ":
            partes.append(valor[inicio:indice].strip())
            indice += 5
            inicio = indice
            continue
        indice += 1
    partes.append(valor[inicio:].strip())
    return [parte for parte in partes if parte]


def _autores_bibtex(valor: str) -> tuple[list[dict], str]:
    """Devuelve (autores, organización) para el campo author/editor."""
    if not valor:
        return [], ""
    autores: list[dict] = []
    organizaciones: list[str] = []
    for parte in _dividir_autores_bibtex(valor):
        if parte.startswith("{") and parte.endswith("}"):
            interior = parte[1:-1].strip()
            # Un nombre con coma sigue siendo una persona, aunque venga
            # protegido con llaves dobles.
            if "," in interior:
                autor = _parse_autor(interior)
                if autor:
                    autores.append(autor)
                continue
            nombre = _limpiar_latex(interior)
            if nombre:
                organizaciones.append(nombre)
            continue
        autor = _parse_autor(parte)
        if autor:
            autores.append(autor)
    if not autores and len(organizaciones) == 1:
        return [], organizaciones[0]
    for nombre in organizaciones:
        autores.append({"apellido": nombre, "nombres": ""})
    return autores, ""


# ---------------------------------------------------------------------------
# Fechas y páginas
# ---------------------------------------------------------------------------

def _anio_fecha_valor(valor: str) -> tuple[str, str]:
    """Extrae el año y, si hay fecha ISO/RIS, el día y mes en español."""
    valor = _limpiar_latex(valor)
    if not valor:
        return "", ""
    coincidencia = re.search(r"(\d{4}[a-z]?)", valor, re.IGNORECASE)
    anio = coincidencia.group(1) if coincidencia else valor
    fecha = ""
    fecha_iso = re.match(r"^\s*(\d{4})[-/](\d{1,2})[-/](\d{1,2})", valor)
    if fecha_iso:
        mes = int(fecha_iso.group(2))
        dia = int(fecha_iso.group(3))
        if 1 <= mes <= 12 and 1 <= dia <= 31:
            fecha = f"{dia} de {_MESES[mes - 1]}"
    return anio, fecha


def _anio_fecha_bibtex(campos: dict) -> tuple[str, str]:
    anio_crudo = _limpiar_latex(campos.get("year", ""))
    fecha_cruda = _limpiar_latex(campos.get("date", ""))
    if anio_crudo and fecha_cruda:
        anio, _ = _anio_fecha_valor(anio_crudo)
        _, fecha = _anio_fecha_valor(fecha_cruda)
        return anio, fecha
    if anio_crudo:
        return _anio_fecha_valor(anio_crudo)
    return _anio_fecha_valor(fecha_cruda)


def _limpiar_paginas(valor) -> str:
    texto = _limpiar_latex(valor)
    texto = texto.replace("--", "-")
    texto = re.sub(r"\s*-\s*", "-", texto)
    return texto.strip()


def _extraer_url(valor: str) -> str:
    if not valor:
        return ""
    coincidencia = re.search(r"\\url\s*\{([^{}]*)\}", valor)
    if coincidencia:
        return _limpiar_latex(coincidencia.group(1))
    coincidencia = re.search(r"https?://[^\s{}]+", valor)
    if coincidencia:
        return coincidencia.group(0).rstrip(".,;")
    return ""


# ---------------------------------------------------------------------------
# BibTeX
# ---------------------------------------------------------------------------

def _leer_grupo(texto: str, inicio: int) -> tuple[str | None, int]:
    """Lee un grupo balanceado que empieza en texto[inicio] == '{'."""
    nivel = 0
    indice = inicio
    while indice < len(texto):
        caracter = texto[indice]
        if caracter == "{":
            nivel += 1
        elif caracter == "}":
            nivel -= 1
            if nivel == 0:
                return texto[inicio + 1:indice], indice + 1
        indice += 1
    return None, len(texto)


def _iterar_entradas_bibtex(texto: str):
    """Genera (tipo, cuerpo, error) para cada entrada BibTeX encontrada."""
    patron = re.compile(r"@\s*([A-Za-z]+)\s*\{", re.IGNORECASE)
    indice = 0
    while True:
        coincidencia = patron.search(texto, indice)
        if not coincidencia:
            break
        tipo = coincidencia.group(1)
        inicio = coincidencia.end() - 1
        cuerpo, fin = _leer_grupo(texto, inicio)
        if cuerpo is None:
            yield tipo, None, "Entrada BibTeX sin llave de cierre."
            break
        yield tipo, cuerpo, None
        indice = fin


def _leer_valor_bibtex(cuerpo: str, inicio: int) -> tuple[str, int]:
    """Lee un valor de campo: {..}, ".." o un valor sin delimitadores."""
    if inicio >= len(cuerpo):
        return "", inicio
    caracter = cuerpo[inicio]
    if caracter == "{":
        contenido, fin = _leer_grupo(cuerpo, inicio)
        return (contenido if contenido is not None else cuerpo[inicio + 1:]), fin
    if caracter == '"':
        indice = inicio + 1
        while indice < len(cuerpo):
            if cuerpo[indice] == '"' and cuerpo[indice - 1] != "\\":
                return cuerpo[inicio + 1:indice], indice + 1
            indice += 1
        return cuerpo[inicio + 1:], len(cuerpo)
    indice = inicio
    while indice < len(cuerpo) and cuerpo[indice] != ",":
        indice += 1
    return cuerpo[inicio:indice].strip(), indice


def _parse_campos_bibtex(cuerpo: str) -> dict[str, str]:
    """Convierte el contenido de una entrada en un diccionario de campos."""
    # La clave de cita es lo que aparece antes de la primera coma.
    cuerpo = re.sub(r"^\s*[^,]*,\s*", "", cuerpo, count=1)
    campos: dict[str, str] = {}
    indice = 0
    largo = len(cuerpo)
    while indice < largo:
        while indice < largo and cuerpo[indice] in " \t\r\n,":
            indice += 1
        if indice >= largo:
            break
        inicio_clave = indice
        while indice < largo and cuerpo[indice] not in "=,":
            indice += 1
        if indice >= largo or cuerpo[indice] != "=":
            while indice < largo and cuerpo[indice] != ",":
                indice += 1
            indice += 1
            continue
        clave = cuerpo[inicio_clave:indice].strip().lower()
        indice += 1
        while indice < largo and cuerpo[indice].isspace():
            indice += 1
        valor, indice = _leer_valor_bibtex(cuerpo, indice)
        if clave:
            campos[clave] = valor
        while indice < largo and cuerpo[indice] != ",":
            indice += 1
        if indice < largo:
            indice += 1
    return campos


def _datos_bibtex(campos: dict, tipo_original: str) -> tuple[str, dict, str | None]:
    tipo_original = (tipo_original or "").strip().casefold()
    datos: dict = {}

    autores, organizacion = _autores_bibtex(
        campos.get("author") or campos.get("editor") or ""
    )
    if autores:
        datos["autores"] = autores
    elif organizacion:
        datos["organizacion"] = organizacion

    titulo = _limpiar_latex(campos.get("title", ""))
    if titulo:
        datos["titulo"] = titulo

    anio, fecha = _anio_fecha_bibtex(campos)
    if anio:
        datos["anio"] = anio
    if fecha:
        datos["fecha"] = fecha

    edicion = _limpiar_latex(campos.get("edition", ""))
    if edicion:
        datos["edicion"] = edicion

    doi = _limpiar_latex(campos.get("doi", ""))
    if doi:
        datos["doi"] = doi

    url = _limpiar_latex(campos.get("url", ""))
    if not url:
        url = _extraer_url(campos.get("howpublished", ""))
    if url:
        datos["url"] = url

    tipo = _TIPOS_BIBTEX.get(tipo_original)
    if tipo is None:
        return (
            tipo_original,
            datos,
            f"Tipo de entrada BibTeX no soportado: @{tipo_original}.",
        )

    if tipo == "articulo":
        revista = _limpiar_latex(
            campos.get("journal")
            or campos.get("journaltitle")
            or campos.get("booktitle")
            or ""
        )
        if revista:
            datos["revista"] = revista
        for clave, campo in (("volume", "volumen"), ("number", "numero")):
            valor = _limpiar_latex(campos.get(clave, ""))
            if valor:
                datos[campo] = valor
        paginas = _limpiar_paginas(campos.get("pages", ""))
        if paginas:
            datos["paginas"] = paginas
    elif tipo == "libro":
        editorial = _limpiar_latex(
            campos.get("publisher") or campos.get("organization") or ""
        )
        if editorial:
            datos["editorial"] = editorial
    elif tipo == "tesis":
        grado = _limpiar_latex(campos.get("type", ""))
        if not grado:
            grado = (
                "Tesis doctoral"
                if tipo_original == "phdthesis"
                else "Tesis de maestría"
            )
        datos["grado"] = grado
        institucion = _limpiar_latex(
            campos.get("school") or campos.get("institution") or ""
        )
        if institucion:
            datos["institucion"] = institucion
    elif tipo == "informe":
        editorial = _limpiar_latex(campos.get("publisher", ""))
        if editorial:
            datos["editorial"] = editorial
        institucion = _limpiar_latex(campos.get("institution", ""))
        if institucion:
            datos["institucion"] = institucion
    elif tipo == "web":
        sitio = _limpiar_latex(
            campos.get("organization") or campos.get("publisher") or ""
        )
        if sitio:
            datos["sitio"] = sitio

    if not titulo:
        return tipo, datos, "La entrada BibTeX no tiene título."
    return tipo, datos, None


# ---------------------------------------------------------------------------
# RIS
# ---------------------------------------------------------------------------

def _entradas_ris(texto: str) -> list[dict]:
    """Agrupa las líneas RIS en registros, usando TY y ER como delimitadores."""
    registros: list[dict] = []
    actual: dict = {}
    for linea in texto.splitlines():
        coincidencia = re.match(r"^\s*([A-Z][A-Z0-9])\s+-\s?(.*)$", linea)
        if not coincidencia:
            continue
        etiqueta = coincidencia.group(1)
        valor = coincidencia.group(2).strip()
        if etiqueta == "TY":
            if "TY" in actual:
                registros.append(actual)
            actual = {"TY": valor}
        elif etiqueta == "ER":
            if "TY" in actual:
                registros.append(actual)
            actual = {}
        elif "TY" in actual:
            actual.setdefault(etiqueta, []).append(valor)
    if "TY" in actual:
        registros.append(actual)
    return registros


def _primer(registro: dict, *etiquetas: str) -> str:
    for etiqueta in etiquetas:
        valor = registro.get(etiqueta)
        if isinstance(valor, list):
            for item in valor:
                if str(item).strip():
                    return str(item).strip()
        elif valor is not None and str(valor).strip():
            return str(valor).strip()
    return ""


def _todos(registro: dict, *etiquetas: str) -> list[str]:
    valores: list[str] = []
    for etiqueta in etiquetas:
        valor = registro.get(etiqueta)
        if isinstance(valor, list):
            valores.extend(
                str(item).strip() for item in valor if str(item).strip()
            )
        elif valor is not None and str(valor).strip():
            valores.append(str(valor).strip())
    return valores


def _datos_ris(registro: dict) -> tuple[str, dict, str | None]:
    etiqueta_tipo = _primer(registro, "TY").upper()
    tipo = _TIPOS_RIS.get(etiqueta_tipo)
    datos: dict = {}

    autores = []
    for valor in _todos(registro, "AU", "A1"):
        autor = _parse_autor(valor)
        if autor:
            autores.append(autor)
    if autores:
        datos["autores"] = autores

    titulo = _limpiar_latex(_primer(registro, "TI", "T1"))
    if titulo:
        datos["titulo"] = titulo

    anio, fecha = _anio_fecha_valor(_primer(registro, "PY", "Y1"))
    if anio:
        datos["anio"] = anio
    if fecha:
        datos["fecha"] = fecha

    edicion = _limpiar_latex(_primer(registro, "ET"))
    if edicion:
        datos["edicion"] = edicion

    doi = _limpiar_latex(_primer(registro, "DO"))
    if doi:
        datos["doi"] = doi

    url = _limpiar_latex(_primer(registro, "UR"))
    if url:
        datos["url"] = url

    if tipo is None:
        return (
            etiqueta_tipo,
            datos,
            f"Tipo de registro RIS no soportado: {etiqueta_tipo or '(sin TY)'}.",
        )

    if tipo == "articulo":
        revista = _limpiar_latex(_primer(registro, "JO", "JF", "T2"))
        if revista:
            datos["revista"] = revista
        for etiqueta, campo in (("VL", "volumen"), ("IS", "numero")):
            valor = _limpiar_latex(_primer(registro, etiqueta))
            if valor:
                datos[campo] = valor
        inicio = _limpiar_latex(_primer(registro, "SP"))
        fin = _limpiar_latex(_primer(registro, "EP"))
        if inicio and fin:
            datos["paginas"] = f"{inicio}-{fin}"
        elif inicio:
            datos["paginas"] = inicio
    elif tipo == "libro":
        editorial = _limpiar_latex(_primer(registro, "PB"))
        if editorial:
            datos["editorial"] = editorial
    elif tipo == "tesis":
        grado = _limpiar_latex(_primer(registro, "M3"))
        if not grado:
            grado = "Tesis"
        datos["grado"] = grado
        institucion = _limpiar_latex(_primer(registro, "PB"))
        if institucion:
            datos["institucion"] = institucion
    elif tipo == "informe":
        editorial = _limpiar_latex(_primer(registro, "PB"))
        if editorial:
            datos["editorial"] = editorial
        else:
            institucion = _limpiar_latex(_primer(registro, "T2"))
            if institucion:
                datos["institucion"] = institucion
    elif tipo == "web":
        sitio = _limpiar_latex(_primer(registro, "PB", "T2"))
        if sitio:
            datos["sitio"] = sitio

    if not titulo:
        return tipo, datos, "El registro RIS no tiene título."
    return tipo, datos, None


# ---------------------------------------------------------------------------
# API pública
# ---------------------------------------------------------------------------

def _normalizar_formato(formato) -> str | None:
    if formato is None:
        return None
    valor = str(formato).strip().casefold().lstrip(".")
    if valor in {"bibtex", "bib"}:
        return "bibtex"
    if valor == "ris":
        return "ris"
    raise ValueError(
        f"Formato de bibliografía no válido: {formato!r}. "
        "Use 'bibtex' o 'ris'."
    )


def _detectar_formato(texto: str) -> str | None:
    if re.search(r"@\s*[A-Za-z]+\s*\{", texto):
        return "bibtex"
    if re.search(r"(?m)^\s*TY\s+-\s*", texto):
        return "ris"
    return None


def _entrada_error(mensaje: str, tipo: str = "", datos: dict | None = None) -> dict:
    return {
        "tipo": (tipo or "").casefold(),
        "datos": datos or {},
        "error": mensaje,
    }


def _importar_bibtex(texto: str) -> list[dict]:
    resultados: list[dict] = []
    for tipo_original, cuerpo, error_lectura in _iterar_entradas_bibtex(texto):
        if (tipo_original or "").casefold() in _IGNORAR_BIBTEX:
            continue
        if error_lectura:
            resultados.append(_entrada_error(error_lectura, tipo_original))
            continue
        campos = _parse_campos_bibtex(cuerpo or "")
        if not campos:
            resultados.append(_entrada_error(
                "No se pudieron leer campos de la entrada BibTeX.",
                tipo_original,
            ))
            continue
        tipo, datos, error = _datos_bibtex(campos, tipo_original)
        elemento = {"tipo": tipo, "datos": datos}
        if error:
            elemento["error"] = error
        resultados.append(elemento)
    return resultados


def _importar_ris(texto: str) -> list[dict]:
    resultados: list[dict] = []
    for registro in _entradas_ris(texto):
        tipo, datos, error = _datos_ris(registro)
        elemento = {"tipo": tipo, "datos": datos}
        if error:
            elemento["error"] = error
        resultados.append(elemento)
    return resultados


def importar_bibliografia(texto: str, formato: str | None = None) -> list[dict]:
    """Importa una bibliografía BibTeX o RIS.

    Devuelve una lista de ``{"tipo": str, "datos": dict}`` compatible con
    ``formatear_referencia``. Si una entrada no se puede interpretar, el
    elemento incluye además la clave ``"error"`` con un mensaje en español.
    Si ``formato`` es ``None``, se detecta por el contenido.
    """
    if not isinstance(texto, str):
        raise ValueError("El texto de la bibliografía debe ser una cadena.")
    texto = texto.lstrip("\ufeff")
    formato_normalizado = _normalizar_formato(formato)
    if formato_normalizado is None:
        formato_normalizado = _detectar_formato(texto)
    if formato_normalizado is None:
        raise ValueError(
            "No se pudo detectar el formato de la bibliografía; "
            "use 'bibtex' o 'ris'."
        )
    if formato_normalizado == "bibtex":
        return _importar_bibtex(texto)
    return _importar_ris(texto)
