import struct
import zlib
from pathlib import Path

import pytest
from docx import Document
from docx.shared import Inches

import apa7
from apa7 import detectar_elementos
from apa7.config import load_config
from apa7.convert import text_to_document
from apa7.formatter import format_document


def _png_1x1() -> bytes:
    def chunk(tipo: bytes, datos: bytes) -> bytes:
        cuerpo = tipo + datos
        return struct.pack(">I", len(datos)) + cuerpo + struct.pack(
            ">I", zlib.crc32(cuerpo) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(b"\x00\xff\x00\x00"))
            + chunk(b"IEND", b""))


def _tabla(doc, filas):
    tabla = doc.add_table(rows=len(filas), cols=max(len(f) for f in filas))
    for i, fila in enumerate(filas):
        for j, valor in enumerate(fila):
            tabla.cell(i, j).text = valor
    return tabla


def _guardar(doc, tmp_path, nombre="doc.docx") -> Path:
    ruta = tmp_path / nombre
    doc.save(ruta)
    return ruta


def _figura(doc, tmp_path, *, alt: str | None = None):
    imagen = tmp_path / "pixel.png"
    if not imagen.exists():
        imagen.write_bytes(_png_1x1())
    doc.add_picture(str(imagen), width=Inches(1))
    if alt is not None:
        doc.paragraphs[-1]._p.xpath(".//wp:docPr")[0].set("descr", alt)


# --------------------------------------------------------------------------- .docx
def test_docx_devuelve_estructura_de_tablas_y_figuras(tmp_path):
    d = Document()
    d.add_heading("Introducción", level=1)
    _tabla(d, [["Edad", "Género"], ["20", "F"]])
    _figura(d, tmp_path, alt="Modelo de regresión")

    datos = detectar_elementos(_guardar(d, tmp_path))

    assert set(datos) == {"tablas", "figuras"}
    assert datos["tablas"][0]["numero"] == 1
    assert datos["tablas"][0]["primera_fila"] == ["Edad", "Género"]
    assert datos["figuras"][0]["numero"] == 1
    assert datos["figuras"][0]["sugerencia"] == "Modelo de regresión"


def test_regla_1_usa_el_titulo_del_rotulo(tmp_path):
    d = Document()
    d.add_paragraph("Tabla 1. Resultados de la muestra")
    _tabla(d, [["Edad", "Género"], ["20", "F"]])

    fila = detectar_elementos(_guardar(d, tmp_path))["tablas"][0]

    assert fila["titulo_actual"] == "Resultados de la muestra"
    assert fila["tiene_rotulo"] is True
    assert fila["sugerencia"] == "Resultados de la muestra"


def test_regla_1_reconoce_el_rotulo_generado_por_el_formateador(tmp_path):
    d = Document()
    d.add_heading("Introducción", level=1)
    _tabla(d, [["Edad", "Género"], ["20", "F"]])
    cfg = load_config(overrides={
        "portada": {"activar": False},
        "tablas_figuras": {"titulos_tablas": {1: "Participantes"}},
    })
    format_document(d, cfg)

    fila = detectar_elementos(_guardar(d, tmp_path))["tablas"][0]

    assert fila["titulo_actual"] == "Participantes"
    assert fila["tiene_rotulo"] is True
    assert fila["sugerencia"] == "Participantes"


@pytest.mark.parametrize(("intro", "esperado"), [
    ("A continuación se presenta la distribución de estudiantes por edad:",
     "Distribución de estudiantes por edad"),
    ("A continuación se presentan los resultados del examen:",
     "Resultados del examen"),
    ("La siguiente tabla muestra las calificaciones finales:",
     "Calificaciones finales"),
    ("La siguiente tabla presenta los promedios por curso:",
     "Promedios por curso"),
    ("Se presenta el resumen de ventas:", "Resumen de ventas"),
    ("Se presentan los datos generales:", "Datos generales"),
    ("En la tabla se observa una tendencia creciente:", "Tendencia creciente"),
    ("Datos de la encuesta:", "Datos de la encuesta"),
])
def test_regla_2_usa_el_parrafo_anterior(tmp_path, intro, esperado):
    d = Document()
    d.add_paragraph(intro)
    _tabla(d, [["A", "B"], ["1", "2"]])

    sugerencia = detectar_elementos(_guardar(d, tmp_path))["tablas"][0]["sugerencia"]

    assert sugerencia == esperado


def test_regla_2_ignora_titulos_y_textos_largos(tmp_path):
    d = Document()
    d.add_heading("Método:", level=2)  # es un título, no un párrafo introductorio
    d.add_paragraph("Texto largo que termina en dos puntos: " + "relleno " * 20)
    _tabla(d, [["Edad", "Ocupación"], ["20", "Docente"]])

    sugerencia = detectar_elementos(_guardar(d, tmp_path))["tablas"][0]["sugerencia"]

    assert sugerencia == "Datos de edad y ocupación"


def test_regla_3_tabla_usa_la_primera_fila(tmp_path):
    d = Document()
    _tabla(d, [["Edad", "Género", "Ocupación"], ["20", "F", "Docente"]])

    fila = detectar_elementos(_guardar(d, tmp_path))["tablas"][0]

    assert fila["primera_fila"] == ["Edad", "Género", "Ocupación"]
    assert fila["sugerencia"] == "Datos de edad, género y ocupación"


def test_regla_3_figura_usa_el_texto_alternativo(tmp_path):
    d = Document()
    _figura(d, tmp_path, alt="Modelo de regresión")

    figura = detectar_elementos(_guardar(d, tmp_path))["figuras"][0]

    assert figura["titulo_actual"] == ""
    assert figura["tiene_rotulo"] is False
    assert figura["sugerencia"] == "Modelo de regresión"


def test_regla_3_figura_usa_el_parrafo_adyacente(tmp_path):
    d = Document()
    d.add_paragraph("Diagrama del proceso")
    _figura(d, tmp_path)

    sugerencia = detectar_elementos(_guardar(d, tmp_path))["figuras"][0]["sugerencia"]

    assert sugerencia == "Diagrama del proceso"


def test_regla_4_fallback_sin_datos(tmp_path):
    d = Document()
    _tabla(d, [["", ""]])
    _figura(d, tmp_path)

    datos = detectar_elementos(_guardar(d, tmp_path))

    assert datos["tablas"][0]["sugerencia"] == "Tabla 1"
    assert datos["tablas"][0]["primera_fila"] == []
    assert datos["figuras"][0]["sugerencia"] == "Figura 1"


def test_sugerencia_en_sentence_case_y_maximo_90(tmp_path):
    d = Document()
    d.add_paragraph("Tabla 1. RESULTADOS GENERALES DEL ESTUDIO")
    _tabla(d, [["A", "B"], ["1", "2"]])
    d2 = Document()
    _tabla(d2, [[
        "Una columna con un encabezado bastante largo que no cabe",
        "Otra columna igual de larga para forzar el recorte",
    ]])

    con_rotulo = detectar_elementos(_guardar(d, tmp_path))["tablas"][0]
    largo = detectar_elementos(_guardar(d2, tmp_path, "largo.docx"))["tablas"][0]

    assert con_rotulo["sugerencia"] == "Resultados generales del estudio"
    assert 0 < len(largo["sugerencia"]) <= 90


# --------------------------------------------------------------------------- .md / .txt
def test_markdown_convierte_tablas_de_barras(tmp_path):
    ruta = tmp_path / "doc.md"
    ruta.write_text(
        "# Introducción\n\n"
        "La siguiente tabla muestra los datos:\n\n"
        "| Edad | Género | Ocupación |\n"
        "|---|---|---|\n"
        "| 20 | F | Docente |\n",
        encoding="utf-8",
    )

    doc, _ = text_to_document(ruta)
    datos = detectar_elementos(ruta)

    assert len(doc.tables) == 1
    assert len(doc.tables[0].rows) == 2
    assert doc.tables[0].cell(1, 0).text == "20"
    tabla = datos["tablas"][0]
    assert tabla["primera_fila"] == ["Edad", "Género", "Ocupación"]
    assert tabla["sugerencia"] == "Datos"


def test_markdown_reconoce_rotulo_y_fallback(tmp_path):
    ruta = tmp_path / "doc.md"
    ruta.write_text(
        "Tabla 1. Participantes\n\n"
        "| Edad | Género |\n"
        "|---|---|\n"
        "| 20 | F |\n\n"
        "| | |\n"
        "|---|---|\n"
        "| | |\n",
        encoding="utf-8",
    )

    datos = detectar_elementos(ruta)

    assert datos["tablas"][0]["titulo_actual"] == "Participantes"
    assert datos["tablas"][0]["tiene_rotulo"] is True
    assert datos["tablas"][0]["sugerencia"] == "Participantes"
    assert datos["tablas"][1]["sugerencia"] == "Tabla 2"


def test_txt_sin_elementos(tmp_path):
    ruta = tmp_path / "doc.txt"
    ruta.write_text("Solo texto, sin tablas ni figuras.\n", encoding="utf-8")

    assert detectar_elementos(ruta) == {"tablas": [], "figuras": []}


def test_extension_no_admitida(tmp_path):
    ruta = tmp_path / "doc.pdf"
    ruta.write_bytes(b"%PDF-1.4")

    with pytest.raises(ValueError, match=r"\.docx, \.md o \.txt"):
        detectar_elementos(ruta)


def test_detectar_elementos_se_exporta_en_el_paquete():
    assert apa7.detectar_elementos is detectar_elementos
