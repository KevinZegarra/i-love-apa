"""Pruebas de `revisar_documento`: una por regla y un documento limpio."""

import pytest
from docx import Document

from apa7 import load_config, revisar_documento

REF_LIMPIA = "García, A. (2021). Título del libro."


def _palabras(n: int, base: str = "contenido") -> str:
    return " ".join([base] * n)


def _md(tmp_path, texto: str):
    ruta = tmp_path / "documento.md"
    ruta.write_text(texto, encoding="utf-8")
    return ruta


def _limpio(
    tmp_path,
    *,
    resumen: int = 160,
    incluir_resumen: bool = True,
    incluir_referencias: bool = True,
    intro: str = "El estudio revisa el tema (García, 2021).",
    nivel_metodo: int = 2,
    extra: str = "",
    referencias=None,
):
    """Documento sin advertencias; cada prueba cambia solo lo necesario."""
    partes = []
    if incluir_resumen:
        partes.append("# Resumen\n\n" + _palabras(resumen) + ".")
    partes.append("# Introducción\n\n" + intro)
    partes.append("#" * nivel_metodo + " Método\n\nSe aplicó un diseño descriptivo.")
    if extra:
        partes.append(extra)
    if incluir_referencias:
        refs = [REF_LIMPIA] if referencias is None else referencias
        partes.append("# Referencias\n\n" + "\n\n".join(refs))
    return _md(tmp_path, "\n\n".join(partes))


def _ids(datos) -> list[str]:
    return [a["id"] for a in datos["advertencias"]]


def test_documento_limpio(tmp_path):
    datos = revisar_documento(_limpio(tmp_path))
    assert datos["advertencias"] == []
    assert datos["resumen"] == {"errores": 0, "avisos": 0, "informativos": 0}


def test_ref_sin_anio(tmp_path):
    ruta = _limpio(
        tmp_path,
        referencias=[REF_LIMPIA, "López, B. Título sin año."],
    )
    ids = _ids(revisar_documento(ruta))
    # La referencia sin año no puede coincidir con ninguna cita: además queda sin cita.
    assert set(ids) == {"ref_sin_anio", "ref_sin_cita"}
    assert ids.count("ref_sin_anio") == 1


def test_ref_sin_doi(tmp_path):
    ruta = _limpio(
        tmp_path,
        extra="Se amplía el marco (Pérez, 2020).",
        referencias=[
            REF_LIMPIA,
            "Pérez, C. (2020). Artículo de Revista de prueba. "
            "Revista de Estudios, 12(3), 45-67.",
        ],
    )
    assert _ids(revisar_documento(ruta)) == ["ref_sin_doi"]


def test_ref_sin_punto_final(tmp_path):
    ruta = _limpio(tmp_path, referencias=["García, A. (2021). Título del libro"])
    assert _ids(revisar_documento(ruta)) == ["ref_sin_punto_final"]


def test_ref_desordenada(tmp_path):
    ruta = _limpio(
        tmp_path,
        extra="También se cita (Álvarez, 2020).",
        referencias=[REF_LIMPIA, "Álvarez, B. (2020). Otro libro."],
    )
    assert _ids(revisar_documento(ruta)) == ["ref_desordenada"]


def test_ref_duplicada(tmp_path):
    ruta = _limpio(tmp_path, referencias=[REF_LIMPIA, REF_LIMPIA])
    assert _ids(revisar_documento(ruta)) == ["ref_duplicada"]


def test_ref_anio_invalido(tmp_path):
    ruta = _limpio(
        tmp_path,
        intro="El estudio revisa el tema (García, 1700).",
        referencias=["García, A. (1700). Título del libro."],
    )
    assert _ids(revisar_documento(ruta)) == ["ref_anio_invalido"]


def test_cita_sin_referencia(tmp_path):
    ruta = _limpio(tmp_path, extra="Se cita a (López, 2020).")
    assert _ids(revisar_documento(ruta)) == ["cita_sin_referencia"]


def test_ref_sin_cita(tmp_path):
    ruta = _limpio(
        tmp_path,
        referencias=[REF_LIMPIA, "López, B. (2020). Otro libro."],
    )
    assert _ids(revisar_documento(ruta)) == ["ref_sin_cita"]


def test_falta_resumen(tmp_path):
    ruta = _limpio(tmp_path, incluir_resumen=False)
    assert _ids(revisar_documento(ruta)) == ["falta_resumen"]


def test_falta_referencias(tmp_path):
    ruta = _limpio(
        tmp_path,
        incluir_referencias=False,
        intro="El estudio revisa el tema.",
    )
    assert _ids(revisar_documento(ruta)) == ["falta_referencias"]


@pytest.mark.parametrize("palabras", [100, 300])
def test_resumen_longitud(tmp_path, palabras):
    ruta = _limpio(tmp_path, resumen=palabras)
    datos = revisar_documento(ruta)
    assert _ids(datos) == ["resumen_longitud"]
    assert f"{palabras} palabras" in datos["advertencias"][0]["mensaje"]


def test_titulos_saltados(tmp_path):
    ruta = _limpio(tmp_path, nivel_metodo=3)
    assert _ids(revisar_documento(ruta)) == ["titulos_saltados"]


def test_cita_larga_sin_bloque(tmp_path):
    cita = '"' + _palabras(45, "palabra") + " (García, 2021)" + '"'
    ruta = _limpio(tmp_path, extra=cita)
    assert _ids(revisar_documento(ruta)) == ["cita_larga_sin_bloque"]


def _cita_entre_comillas(palabras: int, abre: str = '"', cierra: str = '"',
                         final: str = "") -> str:
    return f"{abre}{_palabras(palabras, 'palabra')}{cierra}{final}"


@pytest.mark.parametrize("abre,cierra", [('"', '"'), ("“", "”")])
@pytest.mark.parametrize("final", ["", ".", " (García, 2021, p. 14)."])
@pytest.mark.parametrize("palabras,avisa", [(39, False), (40, True), (50, True)])
def test_cita_larga_con_cierre_y_cita_final(tmp_path, abre, cierra, final,
                                            palabras, avisa):
    texto = _cita_entre_comillas(palabras, abre, cierra, final)
    ids = _ids(revisar_documento(_limpio(tmp_path, extra=texto)))
    assert ("cita_larga_sin_bloque" in ids) is avisa


def test_cita_con_comillas_en_medio_no_avisa(tmp_path):
    texto = f"“{_palabras(45, 'palabra')} \"otra\"” (García, 2021, p. 14)."
    ids = _ids(revisar_documento(_limpio(tmp_path, extra=texto)))
    assert "cita_larga_sin_bloque" not in ids


def test_frase_corta_entre_comillas_en_cuerpo_no_avisa(tmp_path):
    ruta = _limpio(
        tmp_path,
        extra='El autor usa la frase "frase breve" como ejemplo.',
    )
    assert _ids(revisar_documento(ruta)) == []


def test_comillas_al_inicio_con_texto_fuera_no_avisa(tmp_path):
    ruta = _limpio(tmp_path, extra='"frase breve" es un ejemplo.')
    assert _ids(revisar_documento(ruta)) == []


def test_cita_larga_en_estilo_quote_no_avisa(tmp_path):
    doc = Document()
    doc.add_paragraph(f"“{_palabras(45, 'palabra')}”", style="Quote")
    doc.add_paragraph("Referencias")
    doc.add_paragraph(REF_LIMPIA)
    ruta = tmp_path / "cita.docx"
    doc.save(ruta)
    ids = _ids(revisar_documento(ruta))
    assert "cita_larga_sin_bloque" not in ids


def test_parrafo_muy_largo(tmp_path):
    ruta = _limpio(tmp_path, extra=_palabras(351, "palabra") + ".")
    assert _ids(revisar_documento(ruta)) == ["parrafo_muy_largo"]


def test_ampersand_en_espanol(tmp_path):
    ruta = _limpio(
        tmp_path,
        extra="Se cita (García & López, 2021).",
        referencias=[
            REF_LIMPIA,
            "García, A. y López, B. (2021). Trabajo conjunto.",
        ],
    )
    assert _ids(revisar_documento(ruta)) == ["ampersand_en_espanol"]


def test_espacios_dobles(tmp_path):
    ruta = _limpio(tmp_path, extra="Este párrafo  tiene espacios dobles.")
    assert _ids(revisar_documento(ruta)) == ["espacios_dobles"]


def test_ordena_por_gravedad_y_cuenta(tmp_path):
    ruta = _limpio(
        tmp_path,
        extra="Se cita (López, 2020).  Texto con espacios dobles.",
        referencias=["García, A. (2021). Título del libro", "Ruiz, C. (2019). Otro libro."],
    )
    datos = revisar_documento(ruta)
    orden = {"error": 0, "aviso": 1, "info": 2}
    gravedades = [a["gravedad"] for a in datos["advertencias"]]
    assert gravedades == sorted(gravedades, key=orden.get)
    assert datos["resumen"] == {"errores": 1, "avisos": 2, "informativos": 1}


def test_analiza_docx(tmp_path):
    doc = Document()
    doc.add_paragraph("Hola.")
    ruta = tmp_path / "documento.docx"
    doc.save(ruta)
    datos = revisar_documento(ruta)
    assert _ids(datos) == ["falta_referencias", "falta_resumen"]
    assert datos["resumen"] == {"errores": 0, "avisos": 1, "informativos": 1}


def test_config_revision_defaults():
    cfg = load_config()
    assert cfg["revision"] == {
        "resumen_min_palabras": 150,
        "resumen_max_palabras": 250,
        "parrafo_max_palabras": 350,
        "cita_larga_palabras": 40,
    }


@pytest.mark.parametrize(
    "over",
    [
        {"revision": {"resumen_min_palabras": 0}},
        {"revision": {"resumen_max_palabras": "250"}},
        {"revision": {"parrafo_max_palabras": -1}},
        {"revision": {"resumen_min_palabras": 260}},
    ],
)
def test_config_revision_invalida(over):
    with pytest.raises(ValueError):
        load_config(overrides=over)
