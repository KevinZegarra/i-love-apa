"""Pruebas de formateo de referencias APA 7 y consulta de Crossref."""

import urllib.error

import pytest

from apa7 import buscar_doi, formatear_referencia, ordenar_referencias


def _italicas(resultado):
    return [parte["texto"] for parte in resultado["partes"] if parte["cursiva"]]


def _no_italicas(resultado):
    return [parte["texto"] for parte in resultado["partes"] if not parte["cursiva"]]


# ---------------------------------------------------------------------------
# Libro
# ---------------------------------------------------------------------------

def test_libro_basico():
    resultado = formatear_referencia("libro", {
        "autores": [{"apellido": "García", "nombres": "Luis Miguel"}],
        "anio": 2021,
        "titulo": "El impacto de la inteligencia artificial",
        "edicion": 2,
        "editorial": "Pirámide",
    })
    assert resultado["texto"] == (
        "García, L. M. (2021). El impacto de la inteligencia artificial "
        "(2.ª ed.). Pirámide."
    )
    assert _italicas(resultado) == ["El impacto de la inteligencia artificial"]
    assert resultado["advertencias"] == []


def test_libro_sin_autor_sin_anio_con_doi():
    resultado = formatear_referencia("libro", {
        "titulo": "Manual de estilo APA",
        "doi": "10.1234/apa.2020",
        "editorial": "APA",
    })
    assert resultado["texto"] == (
        "Manual de estilo APA. (s. f.). APA. https://doi.org/10.1234/apa.2020"
    )
    assert _italicas(resultado) == ["Manual de estilo APA"]


def test_libro_organizacion_y_edicion():
    resultado = formatear_referencia("libro", {
        "organizacion": "Organización Mundial de la Salud",
        "anio": 2020,
        "titulo": "Directrices sobre la actividad física",
        "edicion": "2.ª ed.",
        "editorial": "OMS",
    })
    assert resultado["texto"] == (
        "Organización Mundial de la Salud. (2020). Directrices sobre la "
        "actividad física (2.ª ed.). OMS."
    )


def test_libro_solo_obligatorios():
    resultado = formatear_referencia("libro", {"titulo": "Manual de estilo"})
    assert resultado["texto"] == "Manual de estilo. (s. f.)."
    assert resultado["advertencias"] == [
        "Sin autor: el título pasa al inicio.",
        "Sin año: se usó «s. f.».",
        "Falta la editorial.",
    ]


def test_libro_sin_editorial_advertencia():
    resultado = formatear_referencia("libro", {
        "autores": [{"apellido": "García", "nombres": "Luis"}],
        "anio": 2021,
        "titulo": "Manual de estilo",
    })
    assert resultado["texto"] == "García, L. (2021). Manual de estilo."
    assert resultado["advertencias"] == ["Falta la editorial."]


# ---------------------------------------------------------------------------
# Artículo
# ---------------------------------------------------------------------------

def test_articulo_basico():
    resultado = formatear_referencia("articulo", {
        "autores": [{"apellido": "García", "nombres": "Luis Miguel"}],
        "anio": 2021,
        "titulo": "El impacto de la inteligencia artificial en la educación",
        "revista": "Revista de Educación",
        "volumen": 12,
        "numero": 3,
        "paginas": "45-60",
        "doi": "10.1234/re.2021.45",
    })
    assert resultado["texto"] == (
        "García, L. M. (2021). El impacto de la inteligencia artificial en la "
        "educación. Revista de Educación, 12(3), 45-60. "
        "https://doi.org/10.1234/re.2021.45"
    )
    assert _italicas(resultado) == ["Revista de Educación, 12"]
    assert resultado["advertencias"] == []


def test_articulo_sin_numero_con_url():
    resultado = formatear_referencia("articulo", {
        "autores": [{"apellido": "López", "nombres": "Ana"}],
        "anio": 2019,
        "titulo": "Aprendizaje activo",
        "revista": "Educación y Sociedad",
        "volumen": 7,
        "paginas": "10-20",
        "url": "https://ejemplo.org/articulo",
    })
    assert resultado["texto"] == (
        "López, A. (2019). Aprendizaje activo. Educación y Sociedad, 7, "
        "10-20. https://ejemplo.org/articulo"
    )


def test_articulo_sin_autor_sin_paginas():
    resultado = formatear_referencia("articulo", {
        "titulo": "La evaluación formativa",
        "anio": "s. f.",
        "revista": "Revista Iberoamericana de Educación",
        "volumen": 5,
        "numero": 2,
    })
    assert resultado["texto"] == (
        "La evaluación formativa. (s. f.). Revista Iberoamericana de "
        "Educación, 5(2)."
    )


def test_articulo_solo_obligatorios():
    resultado = formatear_referencia("articulo", {
        "titulo": "Aprendizaje activo",
        "revista": "Educación y Sociedad",
    })
    assert resultado["texto"] == (
        "Aprendizaje activo. (s. f.). Educación y Sociedad."
    )
    assert resultado["advertencias"] == [
        "Sin autor: el título pasa al inicio.",
        "Sin año: se usó «s. f.».",
        "Falta el volumen.",
        "Faltan las páginas.",
        "Falta el DOI (recomendado si existe).",
    ]


def test_articulo_sin_volumen_paginas_doi_advertencias():
    resultado = formatear_referencia("articulo", {
        "autores": [{"apellido": "García", "nombres": "Luis"}],
        "anio": 2021,
        "titulo": "Aprendizaje activo",
        "revista": "Educación y Sociedad",
    })
    assert resultado["texto"] == (
        "García, L. (2021). Aprendizaje activo. Educación y Sociedad."
    )
    assert resultado["advertencias"] == [
        "Falta el volumen.",
        "Faltan las páginas.",
        "Falta el DOI (recomendado si existe).",
    ]


# ---------------------------------------------------------------------------
# Web
# ---------------------------------------------------------------------------

def test_web_basico():
    resultado = formatear_referencia("web", {
        "autores": [{"apellido": "García", "nombres": "Luis Miguel"}],
        "anio": 2021,
        "fecha": "12 de mayo",
        "titulo": "Cómo citar en APA 7",
        "sitio": "Normas APA",
        "url": "https://normasapa.com/como-citar",
    })
    assert resultado["texto"] == (
        "García, L. M. (2021, 12 de mayo). Cómo citar en APA 7. Normas APA. "
        "https://normasapa.com/como-citar"
    )
    assert _italicas(resultado) == ["Cómo citar en APA 7"]
    assert resultado["advertencias"] == []


def test_web_sin_autor_sin_fecha_con_doi():
    resultado = formatear_referencia("web", {
        "titulo": "Guía de estilo",
        "sitio": "APA",
        "doi": "10.1234/guia",
    })
    assert resultado["texto"] == (
        "Guía de estilo. (s. f.). APA. https://doi.org/10.1234/guia"
    )


def test_web_organizacion_sin_sitio():
    resultado = formatear_referencia("web", {
        "organizacion": "Organización Mundial de la Salud",
        "anio": 2020,
        "fecha": "1 de enero",
        "titulo": "Página de coronavirus",
        "url": "https://www.who.int/coronavirus",
    })
    assert resultado["texto"] == (
        "Organización Mundial de la Salud. (2020, 1 de enero). Página de "
        "coronavirus. https://www.who.int/coronavirus"
    )


def test_web_solo_obligatorios():
    resultado = formatear_referencia("web", {
        "titulo": "Cómo citar en APA 7",
        "url": "https://normasapa.com/como-citar",
    })
    assert resultado["texto"] == (
        "Cómo citar en APA 7. (s. f.). https://normasapa.com/como-citar"
    )
    assert resultado["advertencias"] == [
        "Sin autor: el título pasa al inicio.",
        "Sin fecha de publicación: se usó «s. f.».",
        "Falta el nombre del sitio web.",
    ]


def test_web_sin_sitio_advertencia():
    resultado = formatear_referencia("web", {
        "autores": [{"apellido": "García", "nombres": "Luis"}],
        "anio": 2021,
        "titulo": "Cómo citar en APA 7",
        "url": "https://normasapa.com/como-citar",
    })
    assert resultado["texto"] == (
        "García, L. (2021). Cómo citar en APA 7. "
        "https://normasapa.com/como-citar"
    )
    assert resultado["advertencias"] == ["Falta el nombre del sitio web."]


def test_web_sin_fecha_advertencia():
    resultado = formatear_referencia("web", {
        "autores": [{"apellido": "García", "nombres": "Luis"}],
        "titulo": "Cómo citar en APA 7",
        "sitio": "Normas APA",
        "url": "https://normasapa.com/como-citar",
    })
    assert resultado["texto"] == (
        "García, L. (s. f.). Cómo citar en APA 7. Normas APA. "
        "https://normasapa.com/como-citar"
    )
    assert resultado["advertencias"] == [
        "Sin fecha de publicación: se usó «s. f.»."
    ]


# ---------------------------------------------------------------------------
# Tesis
# ---------------------------------------------------------------------------

def test_tesis_basica():
    resultado = formatear_referencia("tesis", {
        "autores": [{"apellido": "García", "nombres": "Luis Miguel"}],
        "anio": 2021,
        "titulo": "El impacto de la inteligencia artificial en la educación",
        "grado": "Tesis de licenciatura",
        "institucion": "Universidad Nacional Mayor de San Marcos",
        "url": "https://repositorio.unmsm.edu.pe/tesis",
    })
    assert resultado["texto"] == (
        "García, L. M. (2021). El impacto de la inteligencia artificial en la "
        "educación [Tesis de licenciatura, Universidad Nacional Mayor de San "
        "Marcos]. https://repositorio.unmsm.edu.pe/tesis"
    )
    assert _italicas(resultado) == [
        "El impacto de la inteligencia artificial en la educación"
    ]
    assert resultado["advertencias"] == []


def test_tesis_sin_autor_sin_anio_con_doi():
    resultado = formatear_referencia("tesis", {
        "titulo": "Modelos de aprendizaje",
        "grado": "Tesis doctoral",
        "institucion": "Universidad de Lima",
        "doi": "10.1234/tesis.2020",
    })
    assert resultado["texto"] == (
        "Modelos de aprendizaje. (s. f.). [Tesis doctoral, Universidad de "
        "Lima]. https://doi.org/10.1234/tesis.2020"
    )


def test_tesis_sin_url():
    resultado = formatear_referencia("tesis", {
        "autores": [{"apellido": "López", "nombres": "Ana"}],
        "anio": 2019,
        "titulo": "Aprendizaje activo",
        "grado": "Tesis de maestría",
        "institucion": "Pontificia Universidad Católica del Perú",
    })
    assert resultado["texto"] == (
        "López, A. (2019). Aprendizaje activo [Tesis de maestría, Pontificia "
        "Universidad Católica del Perú]."
    )


def test_tesis_solo_obligatorios():
    resultado = formatear_referencia("tesis", {
        "titulo": "Aprendizaje activo",
        "institucion": "Universidad de Lima",
    })
    assert resultado["texto"] == (
        "Aprendizaje activo. (s. f.). [Universidad de Lima]."
    )
    assert resultado["advertencias"] == [
        "Sin autor: el título pasa al inicio.",
        "Sin año: se usó «s. f.».",
        "Falta el grado (p. ej., Tesis de licenciatura).",
    ]


def test_tesis_sin_grado_advertencia():
    resultado = formatear_referencia("tesis", {
        "autores": [{"apellido": "García", "nombres": "Luis"}],
        "anio": 2021,
        "titulo": "Aprendizaje activo",
        "institucion": "Universidad de Lima",
    })
    assert resultado["texto"] == (
        "García, L. (2021). Aprendizaje activo [Universidad de Lima]."
    )
    assert resultado["advertencias"] == [
        "Falta el grado (p. ej., Tesis de licenciatura)."
    ]


# ---------------------------------------------------------------------------
# Informe
# ---------------------------------------------------------------------------

def test_informe_basico():
    resultado = formatear_referencia("informe", {
        "autores": [{"apellido": "García", "nombres": "Luis Miguel"}],
        "anio": 2021,
        "titulo": "Informe sobre la educación en el Perú",
        "institucion": "Ministerio de Educación",
    })
    assert resultado["texto"] == (
        "García, L. M. (2021). Informe sobre la educación en el Perú. "
        "Ministerio de Educación."
    )
    assert _italicas(resultado) == ["Informe sobre la educación en el Perú"]
    assert resultado["advertencias"] == []


def test_informe_organizacion_sin_anio_con_doi():
    resultado = formatear_referencia("informe", {
        "organizacion": "Organización Mundial de la Salud",
        "titulo": "Informe mundial sobre la salud",
        "editorial": "OMS",
        "doi": "10.1234/informe.2020",
    })
    assert resultado["texto"] == (
        "Organización Mundial de la Salud. (s. f.). Informe mundial sobre la "
        "salud. OMS. https://doi.org/10.1234/informe.2020"
    )


def test_informe_sin_autor_con_url():
    resultado = formatear_referencia("informe", {
        "anio": 2020,
        "titulo": "Estado de la educación",
        "editorial": "UNESCO",
        "url": "https://unesdoc.unesco.org/educacion",
    })
    assert resultado["texto"] == (
        "Estado de la educación. (2020). UNESCO. "
        "https://unesdoc.unesco.org/educacion"
    )


def test_informe_solo_obligatorios():
    resultado = formatear_referencia("informe", {"titulo": "Informe anual"})
    assert resultado["texto"] == "Informe anual. (s. f.)."
    assert resultado["advertencias"] == [
        "Sin autor: el título pasa al inicio.",
        "Sin año: se usó «s. f.».",
        "Falta el organismo o editorial.",
    ]


def test_informe_sin_organismo_advertencia():
    resultado = formatear_referencia("informe", {
        "autores": [{"apellido": "García", "nombres": "Luis"}],
        "anio": 2021,
        "titulo": "Informe anual",
    })
    assert resultado["texto"] == "García, L. (2021). Informe anual."
    assert resultado["advertencias"] == [
        "Falta el organismo o editorial."
    ]


# ---------------------------------------------------------------------------
# Autores
# ---------------------------------------------------------------------------

def test_un_autor():
    resultado = formatear_referencia("libro", {
        "autores": [{"apellido": "García", "nombres": "Luis Miguel"}],
        "anio": 2021,
        "titulo": "Título",
        "editorial": "Editorial",
    })
    assert resultado["texto"] == "García, L. M. (2021). Título. Editorial."


def test_dos_autores_es():
    resultado = formatear_referencia("libro", {
        "autores": [
            {"apellido": "García", "nombres": "Luis Miguel"},
            {"apellido": "López", "nombres": "Ana Beatriz"},
        ],
        "anio": 2021,
        "titulo": "Título",
        "editorial": "Editorial",
    })
    assert resultado["texto"] == (
        "García, L. M. y López, A. B. (2021). Título. Editorial."
    )


def test_dos_autores_en():
    resultado = formatear_referencia("libro", {
        "autores": [
            {"apellido": "García", "nombres": "Luis Miguel"},
            {"apellido": "López", "nombres": "Ana Beatriz"},
        ],
        "anio": 2021,
        "titulo": "Title",
        "editorial": "Publisher",
    }, idioma="en")
    assert resultado["texto"] == (
        "García, L. M. & López, A. B. (2021). Title. Publisher."
    )


def test_tres_autores_es():
    resultado = formatear_referencia("libro", {
        "autores": [
            {"apellido": "García", "nombres": "Luis Miguel"},
            {"apellido": "López", "nombres": "Ana Beatriz"},
            {"apellido": "Ruiz", "nombres": "Carlos Daniel"},
        ],
        "anio": 2021,
        "titulo": "Título",
        "editorial": "Editorial",
    })
    assert resultado["texto"] == (
        "García, L. M., López, A. B. y Ruiz, C. D. (2021). Título. Editorial."
    )


def test_tres_autores_en():
    resultado = formatear_referencia("libro", {
        "autores": [
            {"apellido": "García", "nombres": "Luis Miguel"},
            {"apellido": "López", "nombres": "Ana Beatriz"},
            {"apellido": "Ruiz", "nombres": "Carlos Daniel"},
        ],
        "anio": 2021,
        "titulo": "Title",
        "editorial": "Publisher",
    }, idioma="en")
    assert resultado["texto"] == (
        "García, L. M., López, A. B., & Ruiz, C. D. (2021). Title. Publisher."
    )


def test_veintiun_autores():
    autores = [
        {"apellido": f"Autor{numero}", "nombres": "Ana"}
        for numero in range(1, 22)
    ]
    resultado = formatear_referencia("libro", {
        "autores": autores,
        "anio": 2020,
        "titulo": "Título de prueba",
        "editorial": "Editorial",
    })
    primeros = ", ".join(f"Autor{numero}, A." for numero in range(1, 20))
    esperado = (
        f"{primeros}, ... Autor21, A. (2020). Título de prueba. Editorial."
    )
    assert resultado["texto"] == esperado


def test_sin_autor_titulo_al_inicio():
    resultado = formatear_referencia("libro", {
        "titulo": "Título sin autor",
        "anio": 2021,
        "editorial": "Editorial",
    })
    assert resultado["texto"] == "Título sin autor. (2021). Editorial."


def test_sin_anio():
    resultado = formatear_referencia("libro", {
        "autores": [{"apellido": "García", "nombres": "Luis"}],
        "titulo": "Título",
        "editorial": "Editorial",
    })
    assert resultado["texto"] == "García, L. (s. f.). Título. Editorial."


def test_sin_anio_en():
    resultado = formatear_referencia("libro", {
        "autores": [{"apellido": "García", "nombres": "Luis"}],
        "titulo": "Title",
        "editorial": "Publisher",
    }, idioma="en")
    assert resultado["texto"] == "García, L. (n.d.). Title. Publisher."


def test_organizacion_como_autor():
    resultado = formatear_referencia("libro", {
        "organizacion": "OMS",
        "anio": 2020,
        "titulo": "Informe",
        "editorial": "OMS",
    })
    assert resultado["texto"] == "OMS. (2020). Informe. OMS."


def test_sin_autor_advertencia():
    resultado = formatear_referencia("libro", {
        "anio": 2021,
        "titulo": "Manual de estilo",
        "editorial": "APA",
    })
    assert resultado["texto"] == "Manual de estilo. (2021). APA."
    assert resultado["advertencias"] == [
        "Sin autor: el título pasa al inicio."
    ]


def test_sin_anio_advertencia():
    resultado = formatear_referencia("libro", {
        "autores": [{"apellido": "García", "nombres": "Luis"}],
        "titulo": "Manual de estilo",
        "editorial": "APA",
    })
    assert resultado["texto"] == "García, L. (s. f.). Manual de estilo. APA."
    assert resultado["advertencias"] == ["Sin año: se usó «s. f.»."]


def test_iniciales_compuestas():
    resultado = formatear_referencia("libro", {
        "autores": [{"apellido": "García", "nombres": "Jean-Paul"}],
        "anio": 2021,
        "titulo": "Título",
        "editorial": "Editorial",
    })
    assert resultado["texto"].startswith("García, J.-P. (2021).")


# ---------------------------------------------------------------------------
# Partes e idempotencia de la estructura
# ---------------------------------------------------------------------------

def test_partes_concatenan_el_texto():
    resultado = formatear_referencia("articulo", {
        "autores": [{"apellido": "García", "nombres": "Luis Miguel"}],
        "anio": 2021,
        "titulo": "Título",
        "revista": "Revista",
        "volumen": 1,
        "numero": 2,
        "paginas": "3-4",
        "doi": "10.1234/x",
    })
    assert "".join(parte["texto"] for parte in resultado["partes"]) == resultado["texto"]
    assert all(parte["texto"] for parte in resultado["partes"])


def test_partes_italicas_web():
    resultado = formatear_referencia("web", {
        "titulo": "Título de la página",
        "sitio": "Sitio",
        "url": "https://ejemplo.org",
    })
    assert _italicas(resultado) == ["Título de la página"]
    assert _no_italicas(resultado) == [". (s. f.). Sitio. https://ejemplo.org"]


# ---------------------------------------------------------------------------
# Errores de validación
# ---------------------------------------------------------------------------

def test_error_sin_titulo():
    with pytest.raises(ValueError, match="titulo"):
        formatear_referencia("libro", {"editorial": "Editorial"})


def test_error_tipo_invalido():
    with pytest.raises(ValueError, match="Tipo de referencia"):
        formatear_referencia("otro", {"titulo": "X"})


def test_error_idioma_invalido():
    with pytest.raises(ValueError, match="idioma"):
        formatear_referencia(
            "libro", {"titulo": "X", "editorial": "Y"}, idioma="fr"
        )


def test_error_articulo_sin_revista():
    with pytest.raises(ValueError, match="revista"):
        formatear_referencia("articulo", {"titulo": "X"})


def test_error_web_sin_url():
    with pytest.raises(ValueError, match="url o doi"):
        formatear_referencia("web", {"titulo": "X"})


def test_error_tesis_sin_institucion():
    with pytest.raises(ValueError, match="institucion"):
        formatear_referencia("tesis", {
            "titulo": "X",
            "grado": "Tesis doctoral",
        })


def test_error_informe_sin_titulo():
    with pytest.raises(ValueError, match="titulo"):
        formatear_referencia("informe", {})


def test_error_autor_sin_apellido():
    with pytest.raises(ValueError, match="apellido"):
        formatear_referencia("libro", {
            "autores": [{"nombres": "Luis"}],
            "titulo": "X",
            "editorial": "Y",
        })


def test_error_autores_no_es_lista():
    with pytest.raises(ValueError, match="lista"):
        formatear_referencia("libro", {
            "autores": "García",
            "titulo": "X",
            "editorial": "Y",
        })


# ---------------------------------------------------------------------------
# Orden alfabético
# ---------------------------------------------------------------------------

def test_ordenar_referencias_sin_tildes_y_mc_antes_de_me():
    entradas = [
        "Mejía, A. (2020).",
        "Álvarez, C. (2018).",
        "McDonald, B. (2019).",
        "Zapata, D. (2021).",
    ]
    salida = ordenar_referencias(entradas)
    assert salida == [
        "Álvarez, C. (2018).",
        "McDonald, B. (2019).",
        "Mejía, A. (2020).",
        "Zapata, D. (2021).",
    ]
    assert entradas == [
        "Mejía, A. (2020).",
        "Álvarez, C. (2018).",
        "McDonald, B. (2019).",
        "Zapata, D. (2021).",
    ]


def test_ordenar_referencias_devuelve_lista_nueva():
    entradas = ["B", "A"]
    salida = ordenar_referencias(entradas)
    assert salida == ["A", "B"]
    assert salida is not entradas


# ---------------------------------------------------------------------------
# Crossref
# ---------------------------------------------------------------------------

def test_buscar_doi_articulo():
    def obtener(url):
        assert url == "https://api.crossref.org/works/10.1234/re.2021.45"
        return {
            "status": "ok",
            "message": {
                "type": "journal-article",
                "title": ["El impacto de la IA"],
                "author": [
                    {"given": "Luis Miguel", "family": "García"},
                    {"given": "Ana", "family": "López"},
                ],
                "issued": {"date-parts": [[2021]]},
                "container-title": ["Revista de Educación"],
                "volume": "12",
                "issue": "3",
                "page": "45-60",
                "DOI": "10.1234/re.2021.45",
                "publisher": "Editorial",
            },
        }

    datos = buscar_doi("10.1234/re.2021.45", obtener=obtener)
    assert datos == {
        "tipo": "articulo",
        "titulo": "El impacto de la IA",
        "autores": [
            {"apellido": "García", "nombres": "Luis Miguel"},
            {"apellido": "López", "nombres": "Ana"},
        ],
        "anio": "2021",
        "doi": "10.1234/re.2021.45",
        "revista": "Revista de Educación",
        "volumen": "12",
        "numero": "3",
        "paginas": "45-60",
    }
    referencia = formatear_referencia(datos["tipo"], datos)
    assert referencia["texto"] == (
        "García, L. M. y López, A. (2021). El impacto de la IA. Revista de "
        "Educación, 12(3), 45-60. https://doi.org/10.1234/re.2021.45"
    )


def test_buscar_doi_libro():
    def obtener(url):
        assert url == "https://api.crossref.org/works/10.1234/libro"
        return {
            "message": {
                "type": "book",
                "title": ["Manual de APA"],
                "author": [{"given": "Luis", "family": "García"}],
                "issued": {"date-parts": [[2020]]},
                "publisher": "APA",
                "DOI": "10.1234/libro",
                "edition-number": "2",
            }
        }

    datos = buscar_doi("https://doi.org/10.1234/libro", obtener=obtener)
    assert datos == {
        "tipo": "libro",
        "titulo": "Manual de APA",
        "autores": [{"apellido": "García", "nombres": "Luis"}],
        "anio": "2020",
        "doi": "10.1234/libro",
        "editorial": "APA",
        "edicion": "2",
    }
    referencia = formatear_referencia("libro", datos)
    assert referencia["texto"] == (
        "García, L. (2020). Manual de APA (2.ª ed.). APA. "
        "https://doi.org/10.1234/libro"
    )


def test_buscar_doi_error_404():
    def obtener(url):
        raise urllib.error.HTTPError(url, 404, "Not Found", None, None)

    with pytest.raises(ValueError, match="404"):
        buscar_doi("10.1234/no-existe", obtener=obtener)


def test_buscar_doi_error_de_red():
    def obtener(url):
        raise urllib.error.URLError("sin conexión")

    with pytest.raises(ValueError, match="Error de red"):
        buscar_doi("10.1234/red", obtener=obtener)


def test_buscar_doi_sin_titulo():
    def obtener(url):
        return {
            "message": {
                "type": "journal-article",
                "DOI": "10.1234/sin-titulo",
            }
        }

    with pytest.raises(ValueError, match="título"):
        buscar_doi("10.1234/sin-titulo", obtener=obtener)


def test_buscar_doi_sin_revista():
    def obtener(url):
        return {
            "message": {
                "type": "journal-article",
                "title": ["X"],
                "DOI": "10.1234/x",
            }
        }

    with pytest.raises(ValueError, match="revista"):
        buscar_doi("10.1234/x", obtener=obtener)


def test_buscar_doi_vacio():
    with pytest.raises(ValueError, match="DOI"):
        buscar_doi("", obtener=lambda url: {})
