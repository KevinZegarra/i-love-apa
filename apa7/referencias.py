"""Formateo de referencias APA 7 y consulta de metadatos en Crossref.

El módulo usa solo la biblioteca estándar. No usa IA ni servicios externos,
salvo `buscar_doi`, que consulta la API pública de Crossref cuando no se
inyecta una función `obtener`.
"""
from __future__ import annotations

import json
import re
import unicodedata
import urllib.error
import urllib.request

# Tipos de referencia admitidos.
_TIPOS = {"libro", "articulo", "web", "tesis", "informe"}

# Conectores y abreviatura de "sin fecha" según el idioma.
_CONECTOR = {"es": "y", "en": "&"}
_SIN_FECHA = {"es": "s. f.", "en": "n.d."}

# Palabras que no deben conservar mayúscula en un título en sentence case.
_STOPWORDS = {
    "el", "la", "los", "las", "un", "una", "unos", "unas",
    "de", "del", "al", "a", "en", "y", "e", "o", "u",
    "que", "con", "por", "para", "sobre", "entre", "sin",
    "se", "su", "sus", "lo", "le", "les", "como", "mas",
    "the", "of", "and", "in", "on", "for", "to", "with",
    "a", "an", "by", "at", "from", "or",
}

# Siglas de más de cuatro letras que conviene conservar tal cual.
_ACRONIMOS = {
    "unesco", "unicef", "ieee", "nasa", "oea", "ongs", "pymes",
    "pyme", "cepal", "unesdoc",
}


def _texto(valor) -> str:
    """Convierte un valor a texto limpio; None se considera vacío."""
    return "" if valor is None else str(valor).strip()


def _clave(texto) -> str:
    """Normaliza para comparar: sin tildes, sin signos y en minúsculas."""
    normalizado = unicodedata.normalize("NFKD", _texto(texto))
    normalizado = "".join(
        caracter for caracter in normalizado
        if not unicodedata.combining(caracter)
    )
    return re.sub(r"[^\w\s]", "", normalizado, flags=re.UNICODE).casefold().strip()


def _sin_punto_final(texto) -> str:
    """Quita el punto final para no duplicarlo al construir la referencia."""
    return _texto(texto).rstrip(".").rstrip()


def _primero_limpio(*valores) -> str:
    """Devuelve el primer valor con texto útil, sin punto final."""
    for valor in valores:
        limpio = _sin_punto_final(_texto(valor))
        if limpio:
            return limpio
    return ""


def _autor_con_punto(autor: str) -> str:
    """Asegura un solo punto al final del bloque de autores."""
    return autor if autor.endswith(".") else autor + "."


# ---------------------------------------------------------------------------
# Autores
# ---------------------------------------------------------------------------

def _iniciales(nombres: str) -> str:
    """Convierte "Luis Miguel" en "L. M." y "Jean-Paul" en "J.-P."."""
    nombres = _texto(nombres)
    if not nombres:
        return ""
    iniciales = []
    for palabra in nombres.split():
        if "-" in palabra:
            partes = [parte for parte in palabra.split("-") if parte]
            if partes:
                iniciales.append(
                    "-".join(parte[0].upper() + "." for parte in partes)
                )
        else:
            iniciales.append(palabra[0].upper() + ".")
    return " ".join(iniciales)


def _formatear_autor(autor: dict) -> str:
    apellido = _texto(autor.get("apellido"))
    if not apellido:
        raise ValueError("Cada autor debe incluir 'apellido'.")
    nombres = _texto(autor.get("nombres"))
    if nombres:
        return f"{apellido}, {_iniciales(nombres)}"
    return apellido


def _validar_autores(datos: dict) -> None:
    autores = datos.get("autores")
    if autores is None:
        return
    if not isinstance(autores, list):
        raise ValueError("'autores' debe ser una lista de diccionarios.")
    for autor in autores:
        if not isinstance(autor, dict):
            raise ValueError(
                "Cada autor debe ser un diccionario con 'apellido' y 'nombres'."
            )
        if not _texto(autor.get("apellido")):
            raise ValueError("Cada autor debe incluir 'apellido'.")


def _unir_autores(autores: list[str], idioma: str) -> str:
    conector = _CONECTOR[idioma]
    cantidad = len(autores)
    if cantidad == 1:
        return autores[0]
    if cantidad == 2:
        return f"{autores[0]} {conector} {autores[1]}"
    if cantidad <= 20:
        if idioma == "en":
            return ", ".join(autores[:-1]) + f", {conector} {autores[-1]}"
        return ", ".join(autores[:-1]) + f" {conector} {autores[-1]}"
    primeros = ", ".join(autores[:19])
    return f"{primeros}, ... {autores[-1]}"


def _formatear_autores(datos: dict, idioma: str) -> str:
    autores = datos.get("autores") or []
    formateados = [_formatear_autor(autor) for autor in autores]
    if formateados:
        return _unir_autores(formateados, idioma)
    return _texto(datos.get("organizacion"))


# ---------------------------------------------------------------------------
# Año, edición y localizador
# ---------------------------------------------------------------------------

def _formatear_anio(datos: dict, idioma: str, web: bool = False) -> str:
    anio = _texto(datos.get("anio"))
    if anio:
        anio = anio.strip("()").strip()
        if anio.endswith("."):
            anio = anio[:-1]
        if _clave(anio) in {"s f", "nd", "n d", "sin fecha"}:
            anio = ""
    if not anio:
        return f"({_SIN_FECHA[idioma]})"
    fecha = _texto(datos.get("fecha")) if web else ""
    if fecha:
        return f"({anio}, {fecha})"
    return f"({anio})"


def _sin_anio(datos: dict) -> bool:
    """Indica si la referencia mostrará ``s. f.`` por falta de año."""
    anio = _texto(datos.get("anio"))
    if not anio:
        return True
    anio = anio.strip("()").strip()
    if anio.endswith("."):
        anio = anio[:-1]
    return _clave(anio) in {"s f", "nd", "n d", "sin fecha"}


def _ordinal_en(numero: int) -> str:
    if 10 <= numero % 100 <= 20:
        return "th"
    return {1: "st", 2: "nd", 3: "rd"}.get(numero % 10, "th")


def _edicion(valor, idioma: str) -> str:
    """Devuelve "(2.ª ed.)" o "(2nd ed.)" según el idioma."""
    if valor is None:
        return ""
    texto = _texto(valor).strip("()").strip().rstrip(".")
    if not texto:
        return ""
    patron = re.fullmatch(
        r"(\d+)(?:\.?ª|\.?a|st|nd|rd|th)?(?:\s*(?:ed\.?|edici[oó]n))?",
        texto,
        re.IGNORECASE,
    )
    if patron:
        numero = int(patron.group(1))
        if idioma == "en":
            return f"({numero}{_ordinal_en(numero)} ed.)"
        return f"({numero}.ª ed.)"
    if texto.casefold().startswith("ed."):
        return f"({texto})"
    return f"({texto})"


def _normalizar_doi(valor) -> str:
    doi = _texto(valor)
    if not doi:
        return ""
    doi = re.sub(
        r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)",
        "",
        doi,
        flags=re.IGNORECASE,
    )
    return doi.strip()


def _localizador(datos: dict) -> str:
    doi = _normalizar_doi(datos.get("doi"))
    if doi:
        return f"https://doi.org/{doi}"
    return _texto(datos.get("url"))


# ---------------------------------------------------------------------------
# Sentence case
# ---------------------------------------------------------------------------

def _propios(datos: dict) -> set[str]:
    """Nombres propios conocidos para no bajarlos de mayúscula."""
    nombres: set[str] = set()
    for autor in datos.get("autores") or []:
        if not isinstance(autor, dict):
            continue
        apellido = _texto(autor.get("apellido"))
        for palabra in re.findall(r"[^\W\d_]+", apellido, re.UNICODE):
            if palabra.casefold() not in _STOPWORDS:
                nombres.add(palabra.casefold())
    for clave in ("organizacion", "editorial", "institucion", "sitio"):
        valor = _texto(datos.get(clave))
        for palabra in re.findall(r"[^\W\d_]+", valor, re.UNICODE):
            if palabra.casefold() not in _STOPWORDS:
                nombres.add(palabra.casefold())
    return nombres


def _core_sentence(core: str, primero: bool, propios: set[str]) -> str:
    clave = core.casefold()
    if clave in propios:
        return core
    if not core.isupper() and any(caracter.isupper() for caracter in core[1:]):
        return core
    if core.isupper() and len(core) > 1 and clave not in _STOPWORDS:
        if len(core) <= 4 or clave in _ACRONIMOS:
            return core
    if (
        clave not in _STOPWORDS
        and core[0].isupper()
        and any(caracter in "ÁÉÍÓÚÜÑáéíóúüñ" for caracter in core)
    ):
        return core
    if primero:
        return core[:1].upper() + core[1:].lower()
    return core.lower()


def _token_sentence(token: str, primero: bool, propios: set[str]) -> str:
    coincidencia = re.search(r"[^\W\d_]+", token, re.UNICODE)
    if not coincidencia:
        return token
    core = coincidencia.group()
    inicio, fin = coincidencia.span()
    return token[:inicio] + _core_sentence(core, primero, propios) + token[fin:]


def _sentence_case(texto, propios: set[str] | None = None) -> str:
    texto = re.sub(r"\s+", " ", _texto(texto))
    if not texto:
        return ""
    propios = propios or set()
    return " ".join(
        _token_sentence(token, indice == 0, propios)
        for indice, token in enumerate(texto.split(" "))
    )


def _titulo(datos: dict) -> str:
    titulo = _sentence_case(datos.get("titulo"), _propios(datos))
    titulo = titulo.rstrip()
    if titulo.endswith("."):
        titulo = titulo[:-1].rstrip()
    return titulo


# ---------------------------------------------------------------------------
# Construcción de referencias
# ---------------------------------------------------------------------------

def _agregar(partes: list[dict], texto: str, cursiva: bool) -> None:
    if not texto:
        return
    if partes and partes[-1]["cursiva"] == cursiva:
        partes[-1]["texto"] += texto
    else:
        partes.append({"texto": texto, "cursiva": cursiva})


def _resultado(partes: list[dict]) -> dict:
    limpias: list[dict] = []
    for parte in partes:
        _agregar(limpias, parte["texto"], parte["cursiva"])
    return {
        "texto": "".join(parte["texto"] for parte in limpias),
        "partes": limpias,
    }


def _libro(datos: dict, idioma: str) -> list[dict]:
    autor = _formatear_autores(datos, idioma)
    anio = _formatear_anio(datos, idioma)
    titulo = _titulo(datos)
    edicion = _edicion(datos.get("edicion"), idioma)
    editorial = _primero_limpio(datos.get("editorial"), datos.get("organizacion"))
    partes: list[dict] = []
    if autor:
        _agregar(partes, f"{_autor_con_punto(autor)} ", False)
        _agregar(partes, f"{anio}. ", False)
        _agregar(partes, titulo, True)
        if edicion:
            _agregar(partes, f" {edicion}", False)
        _agregar(partes, ".", False)
        if editorial:
            _agregar(partes, f" {editorial}.", False)
    else:
        _agregar(partes, titulo, True)
        if edicion:
            _agregar(partes, f" {edicion}", False)
        _agregar(partes, f". {anio}.", False)
        if editorial:
            _agregar(partes, f" {editorial}.", False)
    localizador = _localizador(datos)
    if localizador:
        _agregar(partes, f" {localizador}", False)
    return partes


def _articulo(datos: dict, idioma: str) -> list[dict]:
    autor = _formatear_autores(datos, idioma)
    anio = _formatear_anio(datos, idioma)
    titulo = _titulo(datos)
    revista = _texto(datos.get("revista"))
    volumen = _texto(datos.get("volumen"))
    numero = _texto(datos.get("numero"))
    paginas = _texto(datos.get("paginas"))
    partes: list[dict] = []
    if autor:
        _agregar(partes, f"{_autor_con_punto(autor)} ", False)
        _agregar(partes, f"{anio}. ", False)
        _agregar(partes, titulo, False)
        _agregar(partes, ". ", False)
    else:
        _agregar(partes, titulo, False)
        _agregar(partes, f". {anio}. ", False)
    fuente = revista
    if volumen:
        fuente += f", {volumen}"
    _agregar(partes, fuente, True)
    resto = ""
    if numero:
        resto += f"({numero})"
    if paginas:
        resto += f", {paginas}"
    resto += "."
    _agregar(partes, resto, False)
    localizador = _localizador(datos)
    if localizador:
        _agregar(partes, f" {localizador}", False)
    return partes


def _web(datos: dict, idioma: str) -> list[dict]:
    autor = _formatear_autores(datos, idioma)
    anio = _formatear_anio(datos, idioma, web=True)
    titulo = _titulo(datos)
    sitio = _primero_limpio(datos.get("sitio"))
    partes: list[dict] = []
    if autor:
        _agregar(partes, f"{_autor_con_punto(autor)} ", False)
        _agregar(partes, f"{anio}. ", False)
        _agregar(partes, titulo, True)
        _agregar(partes, ".", False)
        if sitio:
            _agregar(partes, f" {sitio}.", False)
    else:
        _agregar(partes, titulo, True)
        _agregar(partes, f". {anio}.", False)
        if sitio:
            _agregar(partes, f" {sitio}.", False)
    localizador = _localizador(datos)
    if localizador:
        _agregar(partes, f" {localizador}", False)
    return partes


def _tesis(datos: dict, idioma: str) -> list[dict]:
    autor = _formatear_autores(datos, idioma)
    anio = _formatear_anio(datos, idioma)
    titulo = _titulo(datos)
    grado = _sin_punto_final(_texto(datos.get("grado")).strip("[]").strip())
    institucion = _primero_limpio(datos.get("institucion"), datos.get("organizacion"))
    if grado and institucion:
        descripcion = f"{grado}, {institucion}"
    else:
        descripcion = grado or institucion
    partes: list[dict] = []
    if autor:
        _agregar(partes, f"{_autor_con_punto(autor)} ", False)
        _agregar(partes, f"{anio}. ", False)
        _agregar(partes, titulo, True)
        if descripcion:
            _agregar(partes, f" [{descripcion}].", False)
    else:
        _agregar(partes, titulo, True)
        _agregar(partes, f". {anio}.", False)
        if descripcion:
            _agregar(partes, f" [{descripcion}].", False)
    localizador = _localizador(datos)
    if localizador:
        _agregar(partes, f" {localizador}", False)
    return partes


def _informe(datos: dict, idioma: str) -> list[dict]:
    autor = _formatear_autores(datos, idioma)
    anio = _formatear_anio(datos, idioma)
    titulo = _titulo(datos)
    editorial = _primero_limpio(
        datos.get("editorial"),
        datos.get("institucion"),
        datos.get("organizacion"),
    )
    partes: list[dict] = []
    if autor:
        _agregar(partes, f"{_autor_con_punto(autor)} ", False)
        _agregar(partes, f"{anio}. ", False)
        _agregar(partes, titulo, True)
        _agregar(partes, ".", False)
        if editorial:
            _agregar(partes, f" {editorial}.", False)
    else:
        _agregar(partes, titulo, True)
        _agregar(partes, f". {anio}.", False)
        if editorial:
            _agregar(partes, f" {editorial}.", False)
    localizador = _localizador(datos)
    if localizador:
        _agregar(partes, f" {localizador}", False)
    return partes


_CONSTRUCTORES = {
    "libro": _libro,
    "articulo": _articulo,
    "web": _web,
    "tesis": _tesis,
    "informe": _informe,
}


def _advertencias(clave_tipo: str, datos: dict) -> list[str]:
    """Avisos en español por datos recomendados que falten."""
    avisos: list[str] = []
    if not (datos.get("autores") or _texto(datos.get("organizacion"))):
        avisos.append("Sin autor: el título pasa al inicio.")
    if _sin_anio(datos):
        if clave_tipo == "web":
            avisos.append("Sin fecha de publicación: se usó «s. f.».")
        else:
            avisos.append("Sin año: se usó «s. f.».")
    if clave_tipo == "libro":
        if not _primero_limpio(datos.get("editorial"), datos.get("organizacion")):
            avisos.append("Falta la editorial.")
    elif clave_tipo == "articulo":
        if not _texto(datos.get("volumen")):
            avisos.append("Falta el volumen.")
        if not _texto(datos.get("paginas")):
            avisos.append("Faltan las páginas.")
        if not _normalizar_doi(datos.get("doi")):
            avisos.append("Falta el DOI (recomendado si existe).")
    elif clave_tipo == "web":
        if not _primero_limpio(datos.get("sitio")):
            avisos.append("Falta el nombre del sitio web.")
    elif clave_tipo == "tesis":
        grado = _sin_punto_final(_texto(datos.get("grado")).strip("[]").strip())
        if not grado:
            avisos.append("Falta el grado (p. ej., Tesis de licenciatura).")
    elif clave_tipo == "informe":
        organismo = _primero_limpio(
            datos.get("editorial"),
            datos.get("institucion"),
            datos.get("organizacion"),
        )
        if not organismo:
            avisos.append("Falta el organismo o editorial.")
    return avisos


def formatear_referencia(tipo: str, datos: dict, idioma: str = "es") -> dict:
    """Construye una referencia APA 7 a partir de datos estructurados.

    Devuelve ``{"texto": str, "partes": [{"texto": str, "cursiva": bool}],
    "advertencias": list[str]}``. ``advertencias`` reúne avisos en español
    por datos recomendados que falten; queda vacía cuando no falta nada.
    Los campos obligatorios son ``titulo`` para libro e informe,
    ``titulo`` y ``revista`` para artículo, ``titulo`` y ``url`` o ``doi``
    para web, y ``titulo`` e ``institucion`` para tesis. Autor y año nunca
    son obligatorios. Lanza ``ValueError`` con un mensaje en español si
    faltan campos obligatorios o si el tipo o el idioma no son válidos.
    """
    if not isinstance(datos, dict):
        raise ValueError("Los datos de la referencia deben ser un diccionario.")
    clave_tipo = _clave(tipo)
    if clave_tipo not in _TIPOS:
        raise ValueError(
            f"Tipo de referencia no válido: {tipo!r}. "
            f"Use uno de: {', '.join(sorted(_TIPOS))}."
        )
    idioma = _clave(idioma) or "es"
    if idioma not in _CONECTOR:
        raise ValueError("El idioma debe ser 'es' o 'en'.")

    if not _texto(datos.get("titulo")):
        raise ValueError(f"Faltan campos obligatorios para {clave_tipo}: titulo.")

    if clave_tipo == "articulo":
        if not _texto(datos.get("revista")):
            raise ValueError(
                "Faltan campos obligatorios para articulo: revista."
            )
    elif clave_tipo == "web":
        if not _normalizar_doi(datos.get("doi")) and not _texto(datos.get("url")):
            raise ValueError(
                "Faltan campos obligatorios para web: url o doi."
            )
    elif clave_tipo == "tesis":
        if not _primero_limpio(datos.get("institucion"), datos.get("organizacion")):
            raise ValueError(
                "Faltan campos obligatorios para tesis: institucion."
            )

    _validar_autores(datos)
    partes = _CONSTRUCTORES[clave_tipo](datos, idioma)
    resultado = _resultado(partes)
    resultado["advertencias"] = _advertencias(clave_tipo, datos)
    return resultado


# ---------------------------------------------------------------------------
# Orden alfabético
# ---------------------------------------------------------------------------

def _clave_orden(texto: str) -> str:
    normalizado = unicodedata.normalize("NFKD", _texto(texto))
    normalizado = "".join(
        caracter for caracter in normalizado
        if not unicodedata.combining(caracter)
    )
    return normalizado.casefold().strip()


def ordenar_referencias(referencias: list[str]) -> list[str]:
    """Devuelve una copia ordenada alfabéticamente, sin tildes.

    El orden es estable y no modifica la lista original. "Mc" queda antes de
    "Me" porque se compara letra por letra tras normalizar.
    """
    if not isinstance(referencias, (list, tuple)):
        raise ValueError("Las referencias deben ser una lista de textos.")
    return sorted((_texto(referencia) for referencia in referencias), key=_clave_orden)


# ---------------------------------------------------------------------------
# Crossref
# ---------------------------------------------------------------------------

def _obtener_json(url: str) -> dict:
    """Descarga y decodifica la respuesta JSON de Crossref."""
    try:
        with urllib.request.urlopen(url, timeout=10) as respuesta:
            contenido = respuesta.read().decode("utf-8")
    except urllib.error.HTTPError as error:
        if error.code == 404:
            raise ValueError(
                f"No se encontró el DOI en Crossref (404): {url}"
            ) from error
        raise ValueError(
            f"Error HTTP {error.code} al consultar Crossref."
        ) from error
    except urllib.error.URLError as error:
        raise ValueError(
            f"Error de red al consultar Crossref: {error.reason}"
        ) from error
    except TimeoutError as error:
        raise ValueError(
            "Tiempo de espera agotado al consultar Crossref."
        ) from error
    except OSError as error:
        raise ValueError(
            f"Error de red al consultar Crossref: {error}"
        ) from error
    try:
        return json.loads(contenido)
    except json.JSONDecodeError as error:
        raise ValueError(
            "Respuesta inválida de Crossref: JSON no válido."
        ) from error


def _texto_lista(valor) -> str:
    if isinstance(valor, (list, tuple)):
        return _texto(valor[0]) if valor else ""
    return _texto(valor)


def _anio_crossref(mensaje: dict) -> str:
    for clave in ("issued", "published-print", "published-online", "created"):
        fecha = mensaje.get(clave)
        if not isinstance(fecha, dict):
            continue
        partes = fecha.get("date-parts")
        if (
            isinstance(partes, list)
            and partes
            and isinstance(partes[0], list)
            and partes[0]
        ):
            anio = partes[0][0]
            if anio:
                return str(anio)
    return ""


def _autores_crossref(mensaje: dict) -> list[dict]:
    autores: list[dict] = []
    for autor in mensaje.get("author") or []:
        if not isinstance(autor, dict):
            continue
        apellido = _texto(autor.get("family"))
        nombres = _texto(autor.get("given"))
        if not apellido and autor.get("name"):
            apellido = _texto(autor.get("name"))
            nombres = ""
        if apellido:
            autores.append({"apellido": apellido, "nombres": nombres})
    return autores


def _datos_crossref(mensaje: dict, doi: str) -> dict:
    tipo_crossref = _texto(mensaje.get("type")).casefold()
    tipo = "libro"
    if tipo_crossref in {
        "journal-article", "proceedings-article", "posted-content", "article",
    }:
        tipo = "articulo"
    elif tipo_crossref in {
        "book", "monograph", "edited-book", "reference-book",
    }:
        tipo = "libro"
    elif _texto_lista(mensaje.get("container-title")):
        tipo = "articulo"

    titulo = _texto_lista(mensaje.get("title"))
    if not titulo:
        raise ValueError(
            f"No se encontró un título para el DOI {doi} en Crossref."
        )
    autores = _autores_crossref(mensaje)
    anio = _anio_crossref(mensaje)
    datos: dict = {"tipo": tipo, "titulo": titulo}
    if autores:
        datos["autores"] = autores
    if anio:
        datos["anio"] = anio
    if doi:
        datos["doi"] = doi

    if tipo == "articulo":
        revista = _texto_lista(mensaje.get("container-title"))
        if not revista:
            raise ValueError(
                f"No se encontró el nombre de la revista para el DOI {doi} en Crossref."
            )
        datos["revista"] = revista
        for clave, campo in (
            ("volume", "volumen"),
            ("issue", "numero"),
            ("page", "paginas"),
        ):
            valor = _texto(mensaje.get(clave))
            if valor:
                datos[campo] = valor
    else:
        editorial = _texto(mensaje.get("publisher"))
        if editorial:
            datos["editorial"] = editorial
        edicion = (
            _texto(mensaje.get("edition-number"))
            or _texto(mensaje.get("edition"))
        )
        if edicion:
            datos["edicion"] = edicion
        # Algunos libros de Crossref traen la editorial como institución.
        if not editorial and _texto(mensaje.get("institution")):
            datos["institucion"] = _texto(mensaje.get("institution"))
    return datos


def buscar_doi(doi: str, obtener=None) -> dict:
    """Consulta Crossref y devuelve datos para ``articulo`` o ``libro``.

    ``obtener`` permite inyectar una función ``url -> dict`` para las pruebas;
    si es ``None`` se usa ``urllib`` con un tiempo de espera de 10 segundos.
    Los errores de red, un DOI inexistente o una respuesta incompleta se
    convierten en ``ValueError`` con un mensaje claro en español.
    """
    doi_normalizado = _normalizar_doi(doi)
    if not doi_normalizado:
        raise ValueError("El DOI no puede estar vacío.")
    url = f"https://api.crossref.org/works/{doi_normalizado}"
    try:
        if obtener is None:
            respuesta = _obtener_json(url)
        else:
            respuesta = obtener(url)
    except ValueError:
        raise
    except urllib.error.HTTPError as error:
        if error.code == 404:
            raise ValueError(
                f"No se encontró el DOI {doi_normalizado} en Crossref (404)."
            ) from error
        raise ValueError(
            f"Error HTTP {error.code} al consultar Crossref para el DOI "
            f"{doi_normalizado}."
        ) from error
    except urllib.error.URLError as error:
        raise ValueError(
            f"Error de red al consultar Crossref para el DOI "
            f"{doi_normalizado}: {error.reason}"
        ) from error
    except TimeoutError as error:
        raise ValueError(
            f"Tiempo de espera agotado al consultar Crossref para el DOI "
            f"{doi_normalizado}."
        ) from error
    except Exception as error:
        raise ValueError(
            f"Error al consultar Crossref para el DOI {doi_normalizado}: {error}"
        ) from error

    if not isinstance(respuesta, dict):
        raise ValueError("Respuesta inválida de Crossref: se esperaba un diccionario.")
    if str(respuesta.get("status", "")).casefold() == "error":
        raise ValueError(
            f"Crossref devolvió un error para el DOI {doi_normalizado}."
        )
    mensaje = respuesta.get("message") if "message" in respuesta else respuesta
    if not isinstance(mensaje, dict) or not mensaje:
        raise ValueError(
            f"No se encontró información para el DOI {doi_normalizado} en Crossref."
        )
    titulo = _texto_lista(mensaje.get("title"))
    if not titulo:
        raise ValueError(
            f"No se encontró un título para el DOI {doi_normalizado} en Crossref."
        )
    return _datos_crossref(mensaje, doi_normalizado)
