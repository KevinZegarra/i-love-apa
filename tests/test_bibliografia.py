"""Pruebas de importación de bibliografías BibTeX y RIS."""

import pytest

from apa7 import formatear_referencia, importar_bibliografia


# ---------------------------------------------------------------------------
# Ejemplos de Zotero (BibTeX)
# ---------------------------------------------------------------------------

BIBTEX_ZOTERO = r"""
@article{garcia2021,
  author = {García, Luis Miguel and López, Ana},
  title = {El impacto de la {IA} en la educaci\'on},
  journal = {Revista de Educaci\'on},
  year = {2021},
  volume = {12},
  number = {3},
  pages = {45--60},
  doi = {10.1234/re.2021.45},
}

@book{garcia2020,
  author = {Luis Miguel García and Ana López},
  title = {Manual de {APA}},
  year = {2020},
  publisher = {APA},
  edition = {2},
}
"""

BIBTEX_COMPLETO = r"""
@article{garcia2021,
  author = {García, Luis Miguel and López, Ana},
  title = {El impacto de la {IA} en la educaci\'on},
  journal = {Revista de Educaci\'on},
  year = {2021},
  volume = {12},
  number = {3},
  pages = {45--60},
  doi = {10.1234/re.2021.45},
}

@book{garcia2020,
  author = {Luis Miguel García and Ana López},
  title = {Manual de {APA}},
  year = {2020},
  publisher = {APA},
  edition = {2},
}

@inproceedings{lopez2019,
  author = {López, Ana},
  title = {Aprendizaje activo},
  booktitle = {Actas del Congreso de Educaci\'on},
  year = {2019},
  pages = {10--20},
  doi = {10.1234/actas.2019},
}

@phdthesis{garcia2021tesis,
  author = {García, Luis Miguel},
  title = {El impacto de la IA},
  school = {Universidad Nacional Mayor de San Marcos},
  year = {2021},
  type = {Tesis doctoral},
}

@techreport{garcia2021informe,
  author = {García, Luis Miguel},
  title = {Informe sobre la educaci\'on},
  institution = {Ministerio de Educaci\'on},
  year = {2021},
}

@online{garcia2021web,
  author = {García, Luis Miguel},
  title = {C\'omo citar en APA},
  year = {2021},
  date = {2021-05-12},
  organization = {Normas APA},
  url = {https://normasapa.com/como-citar},
}
"""


# ---------------------------------------------------------------------------
# Ejemplos de Mendeley (RIS)
# ---------------------------------------------------------------------------

RIS_MENDELEY = """TY  - JOUR
AU  - García, Luis Miguel
AU  - López, Ana
PY  - 2021
TI  - El impacto de la IA en la educación
JO  - Revista de Educación
VL  - 12
IS  - 3
SP  - 45
EP  - 60
DO  - 10.1234/re.2021.45
ER  -
"""

RIS_COMPLETO = """TY  - JOUR
AU  - García, Luis Miguel
AU  - López, Ana
PY  - 2021
TI  - El impacto de la IA en la educación
JO  - Revista de Educación
VL  - 12
IS  - 3
SP  - 45
EP  - 60
DO  - 10.1234/re.2021.45
ER  -

TY  - BOOK
AU  - Luis Miguel García
PY  - 2020
TI  - Manual de APA
PB  - APA
ET  - 2
ER  -

TY  - THES
AU  - García, Luis Miguel
PY  - 2021
TI  - El impacto de la IA
PB  - Universidad Nacional Mayor de San Marcos
M3  - Tesis doctoral
ER  -

TY  - RPRT
AU  - García, Luis Miguel
PY  - 2021
TI  - Informe sobre la educación
PB  - Ministerio de Educación
ER  -

TY  - ELEC
AU  - García, Luis Miguel
PY  - 2021/05/12/
TI  - Cómo citar en APA
T2  - Normas APA
UR  - https://normasapa.com/como-citar
ER  -
"""


# ---------------------------------------------------------------------------
# BibTeX
# ---------------------------------------------------------------------------

def test_bibtex_article_zotero():
    elementos = importar_bibliografia(BIBTEX_ZOTERO)
    assert len(elementos) == 2
    elemento = elementos[0]
    assert elemento["tipo"] == "articulo"
    assert "error" not in elemento
    assert elemento["datos"] == {
        "autores": [
            {"apellido": "García", "nombres": "Luis Miguel"},
            {"apellido": "López", "nombres": "Ana"},
        ],
        "titulo": "El impacto de la IA en la educación",
        "anio": "2021",
        "revista": "Revista de Educación",
        "volumen": "12",
        "numero": "3",
        "paginas": "45-60",
        "doi": "10.1234/re.2021.45",
    }


def test_bibtex_article_integracion_formatear_referencia():
    elemento = importar_bibliografia(BIBTEX_ZOTERO)[0]
    resultado = formatear_referencia(elemento["tipo"], elemento["datos"])
    assert resultado["texto"] == (
        "García, L. M. y López, A. (2021). El impacto de la IA en la "
        "educación. Revista de Educación, 12(3), 45-60. "
        "https://doi.org/10.1234/re.2021.45"
    )


def test_bibtex_book_mendeley():
    libro = importar_bibliografia(BIBTEX_ZOTERO)[1]
    assert libro["tipo"] == "libro"
    assert libro["datos"] == {
        "autores": [
            {"apellido": "García", "nombres": "Luis Miguel"},
            {"apellido": "López", "nombres": "Ana"},
        ],
        "titulo": "Manual de APA",
        "anio": "2020",
        "editorial": "APA",
        "edicion": "2",
    }


def test_bibtex_book_integracion_formatear_referencia():
    elemento = importar_bibliografia(BIBTEX_ZOTERO)[1]
    resultado = formatear_referencia(elemento["tipo"], elemento["datos"])
    assert resultado["texto"] == (
        "García, L. M. y López, A. (2020). Manual de APA (2.ª ed.). APA."
    )


def test_bibtex_tipos_completos():
    elementos = importar_bibliografia(BIBTEX_COMPLETO)
    assert [elemento["tipo"] for elemento in elementos] == [
        "articulo",
        "libro",
        "articulo",
        "tesis",
        "informe",
        "web",
    ]
    assert all("error" not in elemento for elemento in elementos)
    for elemento in elementos:
        resultado = formatear_referencia(elemento["tipo"], elemento["datos"])
        assert resultado["texto"]


def test_bibtex_inproceedings_como_articulo():
    inproceedings = importar_bibliografia(BIBTEX_COMPLETO)[2]
    assert inproceedings["tipo"] == "articulo"
    assert inproceedings["datos"]["revista"] == "Actas del Congreso de Educación"
    assert inproceedings["datos"]["paginas"] == "10-20"


def test_bibtex_phdthesis():
    tesis = importar_bibliografia(BIBTEX_COMPLETO)[3]
    assert tesis["tipo"] == "tesis"
    assert tesis["datos"]["grado"] == "Tesis doctoral"
    assert tesis["datos"]["institucion"] == (
        "Universidad Nacional Mayor de San Marcos"
    )


def test_bibtex_mastersthesis_grado_por_defecto():
    bib = r"""
    @mastersthesis{tesis,
      author = {García, Luis},
      title = {Una tesis},
      school = {Universidad},
      year = {2020},
    }
    """
    elemento = importar_bibliografia(bib)[0]
    assert elemento["tipo"] == "tesis"
    assert elemento["datos"]["grado"] == "Tesis de maestría"


def test_bibtex_techreport():
    informe = importar_bibliografia(BIBTEX_COMPLETO)[4]
    assert informe["tipo"] == "informe"
    assert informe["datos"]["institucion"] == "Ministerio de Educación"


def test_bibtex_online_web_con_fecha():
    web = importar_bibliografia(BIBTEX_COMPLETO)[5]
    assert web["tipo"] == "web"
    assert web["datos"]["sitio"] == "Normas APA"
    assert web["datos"]["url"] == "https://normasapa.com/como-citar"
    assert web["datos"]["fecha"] == "12 de mayo"


def test_bibtex_acentos_latex_y_llaves():
    bib = r"""
    @misc{acentos,
      title = {Garc{\'i}a, {\~n}and{\'u} y {\ss}},
      url = {https://ejemplo.org},
      year = {2021},
    }
    """
    elemento = importar_bibliografia(bib)[0]
    assert elemento["datos"]["titulo"] == "García, ñandú y ß"


def test_bibtex_formatos_de_autor():
    bib = r"""
    @book{autores,
      author = {García, Luis Miguel and Ana López and Juan de la Cruz},
      title = {Autores},
      year = {2021},
      publisher = {Editorial},
    }
    """
    datos = importar_bibliografia(bib)[0]["datos"]
    assert datos["autores"] == [
        {"apellido": "García", "nombres": "Luis Miguel"},
        {"apellido": "López", "nombres": "Ana"},
        {"apellido": "de la Cruz", "nombres": "Juan"},
    ]


def test_bibtex_autor_corporativo():
    bib = r"""
    @book{oms,
      author = {{Organización Mundial de la Salud}},
      title = {Directrices},
      year = {2020},
      publisher = {OMS},
    }
    """
    elemento = importar_bibliografia(bib)[0]
    assert "autores" not in elemento["datos"]
    assert elemento["datos"]["organizacion"] == (
        "Organización Mundial de la Salud"
    )


def test_bibtex_persona_con_llaves_dobles():
    bib = r"""
    @book{persona,
      author = {{García, Luis Miguel}},
      title = {Libro},
      year = {2021},
      publisher = {Editorial},
    }
    """
    datos = importar_bibliografia(bib)[0]["datos"]
    assert datos["autores"] == [
        {"apellido": "García", "nombres": "Luis Miguel"}
    ]
    assert "organizacion" not in datos


def test_bibtex_autor_corporativo_con_and_interno():
    bib = r"""
    @book{org,
      author = {{Research and Development Council}},
      title = {Informe},
      year = {2021},
      publisher = {RDC},
    }
    """
    datos = importar_bibliografia(bib)[0]["datos"]
    assert datos["organizacion"] == "Research and Development Council"


def test_bibtex_url_desde_howpublished():
    bib = r"""
    @misc{web,
      author = {García, Luis},
      title = {Recurso},
      year = {2021},
      howpublished = {\url{https://ejemplo.org/recurso}},
    }
    """
    datos = importar_bibliografia(bib)[0]["datos"]
    assert datos["url"] == "https://ejemplo.org/recurso"


def test_bibtex_editor_como_autor():
    bib = r"""
    @book{editado,
      editor = {García, Luis},
      title = {Libro editado},
      year = {2021},
      publisher = {Editorial},
    }
    """
    datos = importar_bibliografia(bib)[0]["datos"]
    assert datos["autores"] == [
        {"apellido": "García", "nombres": "Luis"}
    ]


def test_bibtex_online_solo_date():
    bib = r"""
    @online{web,
      author = {García, Luis},
      title = {Recurso},
      date = {2021-05-12},
      url = {https://ejemplo.org},
    }
    """
    datos = importar_bibliografia(bib)[0]["datos"]
    assert datos["anio"] == "2021"
    assert datos["fecha"] == "12 de mayo"


def test_bibtex_tipo_mayusculas():
    bib = r"""
    @Article{mayus,
      author = {García, Luis},
      title = {Mayúsculas},
      journal = {Revista},
      year = {2021},
    }
    """
    assert importar_bibliografia(bib)[0]["tipo"] == "articulo"


def test_bibtex_tipo_desconocido_devuelve_error():
    bib = r"""
    @software{soft,
      title = {Programa},
      year = {2021},
    }
    """
    elemento = importar_bibliografia(bib)[0]
    assert "error" in elemento
    assert elemento["tipo"] == "software"
    assert elemento["datos"]["titulo"] == "Programa"


def test_bibtex_sin_titulo_devuelve_error():
    bib = r"""
    @article{sinTitulo,
      author = {García, Luis},
      journal = {Revista},
      year = {2021},
    }
    """
    elemento = importar_bibliografia(bib)[0]
    assert "error" in elemento
    assert elemento["tipo"] == "articulo"
    assert elemento["datos"]["revista"] == "Revista"


def test_bibtex_sin_campos_devuelve_error():
    elemento = importar_bibliografia(r"@article{vacio}", formato="bibtex")[0]
    assert "error" in elemento
    assert elemento["tipo"] == "article"


def test_bibtex_llave_sin_cerrar_devuelve_error():
    elemento = importar_bibliografia(
        r"@article{roto, title = {X}", formato="bibtex"
    )[0]
    assert "error" in elemento
    assert elemento["tipo"] == "article"


def test_bibtex_ignora_comment():
    assert importar_bibliografia(
        r"@comment{esto no es una referencia}", formato="bibtex"
    ) == []


# ---------------------------------------------------------------------------
# RIS
# ---------------------------------------------------------------------------

def test_ris_article_mendeley():
    elementos = importar_bibliografia(RIS_MENDELEY)
    assert len(elementos) == 1
    elemento = elementos[0]
    assert elemento["tipo"] == "articulo"
    assert "error" not in elemento
    assert elemento["datos"] == {
        "autores": [
            {"apellido": "García", "nombres": "Luis Miguel"},
            {"apellido": "López", "nombres": "Ana"},
        ],
        "titulo": "El impacto de la IA en la educación",
        "anio": "2021",
        "revista": "Revista de Educación",
        "volumen": "12",
        "numero": "3",
        "paginas": "45-60",
        "doi": "10.1234/re.2021.45",
    }


def test_ris_article_integracion_formatear_referencia():
    elemento = importar_bibliografia(RIS_MENDELEY)[0]
    resultado = formatear_referencia(elemento["tipo"], elemento["datos"])
    assert resultado["texto"] == (
        "García, L. M. y López, A. (2021). El impacto de la IA en la "
        "educación. Revista de Educación, 12(3), 45-60. "
        "https://doi.org/10.1234/re.2021.45"
    )


def test_ris_tipos_completos():
    elementos = importar_bibliografia(RIS_COMPLETO)
    assert [elemento["tipo"] for elemento in elementos] == [
        "articulo",
        "libro",
        "tesis",
        "informe",
        "web",
    ]
    assert all("error" not in elemento for elemento in elementos)
    for elemento in elementos:
        resultado = formatear_referencia(elemento["tipo"], elemento["datos"])
        assert resultado["texto"]


def test_ris_book():
    libro = importar_bibliografia(RIS_COMPLETO)[1]
    assert libro["tipo"] == "libro"
    assert libro["datos"]["editorial"] == "APA"
    assert libro["datos"]["edicion"] == "2"
    assert libro["datos"]["autores"] == [
        {"apellido": "García", "nombres": "Luis Miguel"}
    ]


def test_ris_thesis():
    tesis = importar_bibliografia(RIS_COMPLETO)[2]
    assert tesis["tipo"] == "tesis"
    assert tesis["datos"]["grado"] == "Tesis doctoral"
    assert tesis["datos"]["institucion"] == (
        "Universidad Nacional Mayor de San Marcos"
    )


def test_ris_report():
    informe = importar_bibliografia(RIS_COMPLETO)[3]
    assert informe["tipo"] == "informe"
    assert informe["datos"]["editorial"] == "Ministerio de Educación"


def test_ris_web_con_fecha():
    web = importar_bibliografia(RIS_COMPLETO)[4]
    assert web["tipo"] == "web"
    assert web["datos"]["sitio"] == "Normas APA"
    assert web["datos"]["url"] == "https://normasapa.com/como-citar"
    assert web["datos"]["fecha"] == "12 de mayo"


def test_ris_alias_y1_t1_jf_a1():
    ris = """TY  - JOUR
A1  - García, Luis Miguel
Y1  - 2019
T1  - Aprendizaje activo
JF  - Educación y Sociedad
VL  - 7
SP  - 10
EP  - 20
ER  -
"""
    datos = importar_bibliografia(ris)[0]["datos"]
    assert datos["anio"] == "2019"
    assert datos["titulo"] == "Aprendizaje activo"
    assert datos["revista"] == "Educación y Sociedad"
    assert datos["autores"] == [
        {"apellido": "García", "nombres": "Luis Miguel"}
    ]


def test_ris_varios_registros_sin_er():
    ris = """TY  - JOUR
TI  - Uno
JO  - Revista
ER  -
TY  - BOOK
TI  - Dos
PB  - Editorial
TY  - JOUR
TI  - Tres
JO  - Otra
ER  -
"""
    elementos = importar_bibliografia(ris)
    assert [elemento["datos"]["titulo"] for elemento in elementos] == [
        "Uno",
        "Dos",
        "Tres",
    ]


def test_ris_tipo_desconocido_devuelve_error():
    ris = """TY  - FOO
TI  - Algo
ER  -
"""
    elemento = importar_bibliografia(ris)[0]
    assert "error" in elemento
    assert elemento["tipo"] == "FOO"
    assert elemento["datos"]["titulo"] == "Algo"


def test_ris_sin_titulo_devuelve_error():
    ris = """TY  - JOUR
JO  - Revista
ER  -
"""
    elemento = importar_bibliografia(ris)[0]
    assert "error" in elemento
    assert elemento["tipo"] == "articulo"
    assert elemento["datos"]["revista"] == "Revista"


def test_ris_tesis_grado_por_defecto():
    ris = """TY  - THES
TI  - Una tesis
PB  - Universidad
ER  -
"""
    datos = importar_bibliografia(ris)[0]["datos"]
    assert datos["grado"] == "Tesis"


# ---------------------------------------------------------------------------
# Detección de formato y errores de entrada
# ---------------------------------------------------------------------------

def test_detecta_bibtex_sin_formato():
    assert importar_bibliografia(BIBTEX_ZOTERO)[0]["tipo"] == "articulo"


def test_detecta_ris_sin_formato():
    assert importar_bibliografia(RIS_MENDELEY)[0]["tipo"] == "articulo"


def test_formato_explicito_acepta_alias():
    assert importar_bibliografia(
        BIBTEX_ZOTERO, formato="bib"
    )[0]["tipo"] == "articulo"
    assert importar_bibliografia(
        RIS_MENDELEY, formato="RIS"
    )[0]["tipo"] == "articulo"


def test_formato_con_punto():
    assert importar_bibliografia(
        BIBTEX_ZOTERO, formato=".bib"
    )[0]["tipo"] == "articulo"


def test_formato_invalido():
    with pytest.raises(ValueError, match="Formato"):
        importar_bibliografia("x", formato="csv")


def test_texto_sin_formato():
    with pytest.raises(ValueError, match="detectar"):
        importar_bibliografia("esto no es una bibliografía")


def test_texto_no_string():
    with pytest.raises(ValueError, match="cadena"):
        importar_bibliografia(123)


def test_texto_vacio_con_formato_devuelve_lista_vacia():
    assert importar_bibliografia("", formato="bibtex") == []
    assert importar_bibliografia("", formato="ris") == []


def test_acepta_bom_utf8():
    assert importar_bibliografia(
        "\ufeff" + BIBTEX_ZOTERO
    )[0]["tipo"] == "articulo"
    assert importar_bibliografia(
        "\ufeff" + RIS_MENDELEY
    )[0]["tipo"] == "articulo"
