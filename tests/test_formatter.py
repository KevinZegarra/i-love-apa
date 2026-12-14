import struct
import zlib
from pathlib import Path

import pytest
from docx import Document
from docx.enum.text import (
    WD_ALIGN_PARAGRAPH,
    WD_TAB_ALIGNMENT,
    WD_TAB_LEADER,
)
from docx.shared import Inches
from docx.oxml.ns import qn

from apa7.config import load_config
from apa7.formatter import format_document, format_file

EJEMPLO = Path(__file__).resolve().parent.parent / "ejemplos" / "ejemplo.md"


def _doc():
    d = Document()
    d.add_paragraph("Mi título de prueba", style="Title")
    d.add_paragraph("", style="Normal")
    d.add_heading("Introducción", level=1)
    d.add_paragraph("Texto del cuerpo " * 10)
    d.add_heading("Método", level=2)
    d.add_paragraph("Más texto " * 10)
    d.add_paragraph("Referencias")
    d.add_paragraph("Zeta, A. (2020). Título Z.")
    d.add_paragraph("Álvarez, B. (2019). Título A.")
    d.add_paragraph("Mora, C. (2021). Título M.")
    return d


def _cfg(**over):
    return load_config(overrides=over or None)


def _png_1x1() -> bytes:
    """PNG válido de 1x1 píxel para probar figuras sin depender de Pillow."""
    def chunk(tipo: bytes, datos: bytes) -> bytes:
        cuerpo = tipo + datos
        return struct.pack(">I", len(datos)) + cuerpo + struct.pack(
            ">I", zlib.crc32(cuerpo) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(b"\x00\xff\x00\x00"))
            + chunk(b"IEND", b""))


def test_fuente_y_interlineado():
    d = _doc()
    format_document(d, _cfg(portada={"activar": False}))
    body = next(p for p in d.paragraphs if p.text.startswith("Texto del cuerpo"))
    assert body.runs[0].font.name == "Times New Roman"
    assert body.runs[0].font.size.pt == 12
    assert body.paragraph_format.line_spacing == 2.0
    assert body.paragraph_format.first_line_indent == Inches(0.5)
    assert body.paragraph_format.space_after.pt == 0


def test_margenes_carta():
    d = _doc()
    format_document(d, _cfg())
    s = d.sections[0]
    assert s.left_margin == Inches(1) and s.top_margin == Inches(1)
    assert s.page_width == Inches(8.5)


def test_titulos_niveles():
    d = _doc()
    format_document(d, _cfg(portada={"activar": False}))
    h1 = next(p for p in d.paragraphs if p.text == "Introducción")
    h2 = next(p for p in d.paragraphs if p.text == "Método")
    assert h1.alignment == 1 and h1.runs[0].bold is True
    assert h2.alignment == 0 and h2.runs[0].bold is True


def test_titulos_nivel_4_y_5_en_linea():
    d = Document()
    d.add_paragraph("Mi título de prueba", style="Title")
    d.add_heading("Nivel cuatro", level=4)
    d.add_paragraph("Texto que sigue al nivel cuatro.")
    d.add_heading("Nivel cinco", level=5)
    d.add_paragraph("Texto que sigue al nivel cinco.")
    stats = format_document(d, _cfg(portada={"activar": False}))
    p4 = next(p for p in d.paragraphs if p.text.startswith("Nivel cuatro"))
    p5 = next(p for p in d.paragraphs if p.text.startswith("Nivel cinco"))
    # el título y el texto comparten párrafo, con punto y espacio entre ambos
    assert p4.text == "Nivel cuatro. Texto que sigue al nivel cuatro."
    assert p5.text == "Nivel cinco. Texto que sigue al nivel cinco."
    assert all(p.text not in ("Nivel cuatro", "Nivel cinco") for p in d.paragraphs)
    # nivel 4 en negrita y nivel 5 en negrita cursiva (run-in heading)
    assert p4.runs[0].bold is True and p4.runs[0].italic is False
    assert p5.runs[0].bold is True and p5.runs[0].italic is True
    # el párrafo se comporta como cuerpo: sangría de primera línea e izquierda
    assert p4.paragraph_format.first_line_indent == Inches(0.5)
    assert p5.paragraph_format.first_line_indent == Inches(0.5)
    assert p4.alignment == 0 and p5.alignment == 0
    assert stats["titulos_nivel_4"] == 1 and stats["titulos_nivel_5"] == 1
    assert stats["titulos_en_linea"] == 2


def test_referencias_sangria_francesa_y_orden():
    d = _doc()
    stats = format_document(d, _cfg(portada={"activar": False}))
    refs = [p for p in d.paragraphs if "(20" in p.text]
    assert [p.text.split(",")[0] for p in refs] == ["Álvarez", "Mora", "Zeta"]
    for p in refs:
        assert p.paragraph_format.left_indent == Inches(0.5)
        assert p.paragraph_format.first_line_indent == Inches(-0.5)
    assert stats["referencias_ordenadas"] == 3


def test_encabezado_titulo_se_detecta_por_texto():
    d = _doc()
    format_document(d, _cfg(portada={"activar": False}))
    ref_h = next(p for p in d.paragraphs if p.text == "Referencias")
    assert ref_h.paragraph_format.page_break_before is True
    assert ref_h.alignment == 1


def test_portada_estudiante():
    d = _doc()
    cfg = _cfg(portada={"autor": "Ana Pérez", "curso": "Ética", "fecha": "1 de enero de 2027"})
    stats = format_document(d, cfg)
    textos = [p.text for p in d.paragraphs]
    assert stats["portada"] == 1
    assert textos.count("Mi título de prueba") == 2  # portada + primera página
    assert "Ana Pérez" in textos and "Ética" in textos
    assert textos.index("Ana Pérez") < textos.index("Introducción")


def test_numero_de_pagina_en_encabezado():
    d = _doc()
    format_document(d, _cfg())
    xml = d.sections[0].header._element.xml
    assert "PAGE" in xml


def test_running_head_profesional():
    d = _doc()
    format_document(d, _cfg(tipo_documento="profesional"))
    texto = d.sections[0].header.paragraphs[0].text
    assert "MI TÍTULO DE PRUEBA" in texto


def test_personalizado_calibri_a4():
    d = _doc()
    cfg = _cfg(fuente={"nombre": "Calibri", "tamano": 11}, pagina={"tamano": "a4"},
               portada={"activar": False})
    format_document(d, cfg)
    body = next(p for p in d.paragraphs if p.text.startswith("Texto del cuerpo"))
    assert body.runs[0].font.name == "Calibri" and body.runs[0].font.size.pt == 11
    assert abs(d.sections[0].page_width.inches - 8.27) < 0.01


def test_no_duplica_portada_al_reformatear(tmp_path):
    src = tmp_path / "a.docx"
    _doc().save(src)
    out1 = tmp_path / "a_APA7.docx"
    out2 = tmp_path / "a_APA7_2.docx"
    format_file(src, out1, _cfg())
    format_file(out1, out2, _cfg())
    t1 = [p.text for p in Document(out1).paragraphs]
    t2 = [p.text for p in Document(out2).paragraphs]
    assert t1.count("Mi título de prueba") == t2.count("Mi título de prueba") == 2


def test_markdown_con_front_matter(tmp_path):
    out = tmp_path / "salida.docx"
    stats = format_file(EJEMPLO, out, _cfg())
    d = Document(out)
    textos = [p.text for p in d.paragraphs]
    assert "Kevin Zegarra" in textos
    assert stats["portada"] == 1 and stats["citas_en_bloque"] == 1
    refs = [p.text for p in d.paragraphs if p.text.startswith(("American", "Bates", "Zawacki"))]
    assert refs == sorted(refs)
    resumen = next(p for p in d.paragraphs if p.text == "Resumen")
    assert resumen.paragraph_format.page_break_before is True


def test_config_invalida():
    with pytest.raises(ValueError):
        load_config(overrides={"tipo_documento": "otro"})


def test_tablas_fuente():
    d = _doc()
    t = d.add_table(rows=1, cols=2)
    t.cell(0, 0).paragraphs[0].add_run("Dato")
    format_document(d, _cfg(portada={"activar": False}))
    run = t.cell(0, 0).paragraphs[0].runs[0]
    assert run.font.name == "Times New Roman"
    assert t.cell(0, 0).paragraphs[0].paragraph_format.line_spacing == 1.0


def _bordes_celda(celda):
    tcPr = celda._tc.tcPr
    bordes = tcPr.find(qn("w:tcBorders")) if tcPr is not None else None
    if bordes is None:
        return None
    return {b.tag.split("}")[-1]: b.get(qn("w:val")) for b in bordes}


def test_tabla_bordes_apa_y_sin_sangria():
    d = _doc()
    table = d.add_table(rows=3, cols=2)
    for i in range(3):
        for j in range(2):
            table.cell(i, j).text = f"C{i}{j}"
    cfg = _cfg(portada={"activar": False}, tablas_figuras={"rotulos": False})
    format_document(d, cfg)
    table = d.tables[0]

    tbl_borders = table._tbl.tblPr.find(qn("w:tblBorders"))
    assert tbl_borders is not None
    valores = {b.tag.split("}")[-1]: b.get(qn("w:val")) for b in tbl_borders}
    assert valores == {
        "top": "single",
        "bottom": "single",
        "left": "none",
        "right": "none",
        "insideH": "none",
        "insideV": "none",
    }

    # Encabezado: solo la línea inferior. Las demás filas no llevan bordes
    # propios (la última la cierra el borde inferior de la tabla).
    assert _bordes_celda(table.rows[0].cells[0]) == {"bottom": "single"}
    assert _bordes_celda(table.rows[1].cells[0]) is None
    assert _bordes_celda(table.rows[2].cells[0]) is None

    for fila in table.rows:
        for celda in fila.cells:
            for p in celda.paragraphs:
                pf = p.paragraph_format
                assert pf.alignment == WD_ALIGN_PARAGRAPH.LEFT
                assert pf.left_indent == Inches(0)
                assert pf.right_indent == Inches(0)
                assert pf.first_line_indent == Inches(0)

    # Idempotente: la segunda pasada reconstruye los bordes sin duplicarlos.
    format_document(d, cfg)
    table = d.tables[0]
    assert len(table._tbl.tblPr.findall(qn("w:tblBorders"))) == 1
    assert _bordes_celda(table.rows[0].cells[0]) == {"bottom": "single"}
    assert _bordes_celda(table.rows[1].cells[0]) is None


def test_cita_en_bloque_sin_cursiva(tmp_path):
    out = tmp_path / "q.docx"
    format_file(EJEMPLO, out, _cfg())
    d = Document(out)
    q = next(p for p in d.paragraphs if p.text.startswith("La tecnología no reemplaza"))
    assert q.paragraph_format.left_indent == Inches(0.5)
    assert all(r.font.italic is False for r in q.runs)


def _palabras(n: int, base: str = "palabra") -> str:
    return " ".join([base] * n)


def _formatear_con_cita(texto: str, **over):
    d = Document()
    p = d.add_paragraph(texto)
    cfg = _cfg(portada={"activar": False}, **over)
    stats = format_document(d, cfg)
    return p, stats


def test_cita_automatica_comillas_rectas_con_cita_final():
    palabras = _palabras(50)
    p, stats = _formatear_con_cita(f'"{palabras}" (García, 2021, p. 14).')

    assert p.text == f"{palabras}. (García, 2021, p. 14)"
    assert p.paragraph_format.left_indent == Inches(0.5)
    assert p.paragraph_format.first_line_indent == Inches(0)
    assert p.paragraph_format.right_indent == Inches(0)
    assert p.style.name.casefold() in _cfg()["cita_en_bloque"]["estilos"]
    assert all(r.font.italic is False for r in p.runs)
    assert stats["citas_en_bloque_automaticas"] == 1
    assert stats["citas_en_bloque"] == 1


def test_cita_automatica_tipografica_sin_cita_final():
    palabras = _palabras(40)
    p, stats = _formatear_con_cita(f"“{palabras}”")

    assert p.text == palabras
    assert p.paragraph_format.left_indent == Inches(0.5)
    assert p.paragraph_format.first_line_indent == Inches(0)
    assert stats["citas_en_bloque_automaticas"] == 1


def test_cita_automatica_punto_fuera_de_comillas():
    palabras = _palabras(40)
    p, _ = _formatear_con_cita(f"“{palabras}”.")

    assert p.text == f"{palabras}."


@pytest.mark.parametrize("palabras,convertida", [(39, False), (40, True)])
def test_cita_automatica_umbral(palabras, convertida):
    texto = f'"{_palabras(palabras)}" (García, 2021, p. 14).'
    p, stats = _formatear_con_cita(texto)

    assert (stats["citas_en_bloque_automaticas"] == 1) is convertida
    if convertida:
        assert p.text == f"{_palabras(palabras)}. (García, 2021, p. 14)"
        assert p.paragraph_format.first_line_indent == Inches(0)
    else:
        assert p.text == texto
        assert p.paragraph_format.first_line_indent == Inches(0.5)
        assert p.paragraph_format.left_indent == Inches(0)


def test_frase_corta_entre_comillas_no_se_convierte():
    texto = 'El autor menciona "frase breve" en el texto.'
    p, stats = _formatear_con_cita(texto)

    assert p.text == texto
    assert stats["citas_en_bloque_automaticas"] == 0
    assert p.paragraph_format.first_line_indent == Inches(0.5)


def test_comillas_en_medio_no_se_convierte():
    texto = '"' + _palabras(45) + ' "otra" ' + '" (García, 2021, p. 14).'
    p, stats = _formatear_con_cita(texto)

    assert p.text == texto
    assert stats["citas_en_bloque_automaticas"] == 0


def test_cita_automatica_idempotente():
    palabras = _palabras(45)
    d = Document()
    p = d.add_paragraph(f'"{palabras}" (García, 2021, p. 14).')
    cfg = _cfg(portada={"activar": False})

    format_document(d, cfg)
    primero = p.text
    stats = format_document(d, cfg)

    assert p.text == primero
    assert p.paragraph_format.left_indent == Inches(0.5)
    assert p.paragraph_format.first_line_indent == Inches(0)
    assert stats["citas_en_bloque_automaticas"] == 0
    assert stats["citas_en_bloque"] == 1


def test_cita_automatica_desactivada():
    texto = f'"{_palabras(45)}" (García, 2021, p. 14).'
    p, stats = _formatear_con_cita(
        texto, cita_en_bloque={"detectar_automaticamente": False})

    assert p.text == texto
    assert stats["citas_en_bloque_automaticas"] == 0
    assert p.paragraph_format.first_line_indent == Inches(0.5)


def test_cita_automatica_min_palabras_configurable():
    palabras = _palabras(12)
    p, stats = _formatear_con_cita(
        f'"{palabras}"', cita_en_bloque={"min_palabras": 10})

    assert p.text == palabras
    assert stats["citas_en_bloque_automaticas"] == 1


def test_cita_automatica_no_toca_estilo_quote():
    texto = f'"{_palabras(45)}"'
    d = Document()
    p = d.add_paragraph(texto, style="Quote")
    stats = format_document(d, _cfg(portada={"activar": False}))

    assert p.text == texto
    assert stats["citas_en_bloque_automaticas"] == 0


def test_cita_automatica_en_docx(tmp_path):
    palabras = _palabras(45)
    src = tmp_path / "entrada.docx"
    d = Document()
    d.add_paragraph(f'"{palabras}" (García, 2021, p. 14).')
    d.save(src)
    out = tmp_path / "salida.docx"

    stats = format_file(src, out, _cfg(portada={"activar": False}))
    p = Document(out).paragraphs[0]

    assert p.text == f"{palabras}. (García, 2021, p. 14)"
    assert p.paragraph_format.left_indent == Inches(0.5)
    assert stats["citas_en_bloque_automaticas"] == 1


def test_config_cita_en_bloque_defaults():
    cfg = load_config()
    assert cfg["cita_en_bloque"]["detectar_automaticamente"] is True
    assert cfg["cita_en_bloque"]["min_palabras"] == 40


@pytest.mark.parametrize(
    "over",
    [
        {"cita_en_bloque": {"detectar_automaticamente": "sí"}},
        {"cita_en_bloque": {"min_palabras": 0}},
        {"cita_en_bloque": {"min_palabras": True}},
        {"cita_en_bloque": {"min_palabras": "40"}},
    ],
)
def test_config_cita_en_bloque_invalida(over):
    with pytest.raises(ValueError):
        load_config(overrides=over)


def test_rotulo_tabla_nueva_con_titulo_manual():
    d = Document()
    table = d.add_table(rows=1, cols=1)
    table.cell(0, 0).text = "Dato"
    stats = format_document(
        d,
        _cfg(portada={"activar": False},
             tablas_figuras={"titulos_tablas": {1: "Resultados"}}),
    )
    etiqueta = d.paragraphs[0]
    assert etiqueta.text == "Tabla 1\nResultados"
    assert etiqueta.alignment == 0  # izquierda
    assert etiqueta.paragraph_format.first_line_indent == Inches(0)
    assert etiqueta.paragraph_format.line_spacing == 2.0
    assert etiqueta.paragraph_format.keep_with_next is True
    assert etiqueta.runs[0].text == "Tabla " and etiqueta.runs[0].bold is True
    titulo = next(r for r in etiqueta.runs if r.text == "Resultados")
    assert titulo.italic is True and titulo.bold is False
    xml = etiqueta._p.xml
    assert "SEQ Tabla" in xml and "ARABIC" in xml
    assert "bookmarkStart" in xml and "_apa_tabla_1" in xml
    assert stats["rotulos_tablas"] == 1


def test_rotulo_existente_no_se_duplica():
    casos = [
        ("Tabla 3. Datos demográficos", None, "Tabla 1\nDatos demográficos"),
        ("Tabla 1: Población", "Caption", "Tabla 1\nPoblación"),
        ("Resultados del experimento", "Caption", "Tabla 1\nResultados del experimento"),
    ]
    for texto, estilo, esperado in casos:
        d = Document()
        d.add_paragraph(texto, style=estilo)
        table = d.add_table(rows=1, cols=1)
        table.cell(0, 0).text = "x"
        stats = format_document(d, _cfg(portada={"activar": False}))
        etiquetas = [p for p in d.paragraphs if p.text.startswith("Tabla")]
        assert len(etiquetas) == 1, texto
        assert etiquetas[0].text == esperado, texto
        assert stats["rotulos_tablas"] == 1, texto


def test_rotulo_existente_debajo_se_mueve_arriba():
    d = Document()
    table = d.add_table(rows=1, cols=1)
    table.cell(0, 0).text = "x"
    d.add_paragraph("Tabla 5. Posterior", style="Caption")
    format_document(d, _cfg(portada={"activar": False}))
    etiquetas = [p for p in d.paragraphs if p.text.startswith("Tabla")]
    assert len(etiquetas) == 1
    assert etiquetas[0].text == "Tabla 1\nPosterior"
    cuerpo = d.element.body
    assert cuerpo.index(etiquetas[0]._p) < cuerpo.index(table._tbl)


def test_rotulo_figura_con_imagen(tmp_path):
    png = tmp_path / "pixel.png"
    png.write_bytes(_png_1x1())
    d = Document()
    d.add_picture(str(png), width=Inches(1))
    stats = format_document(
        d,
        _cfg(portada={"activar": False},
             tablas_figuras={"titulos_figuras": {"1": "Modelo propuesto"}}),
    )
    etiquetas = [p for p in d.paragraphs if p.text.startswith("Figura 1")]
    assert len(etiquetas) == 1
    etiqueta = etiquetas[0]
    assert etiqueta.text == "Figura 1\nModelo propuesto"
    assert "SEQ Figura" in etiqueta._p.xml
    assert "_apa_figura_1" in etiqueta._p.xml
    assert stats["rotulos_figuras"] == 1


def test_titulos_manuales_por_numero():
    d = Document()
    for _ in range(2):
        table = d.add_table(rows=1, cols=1)
        table.cell(0, 0).text = "x"
    format_document(
        d,
        _cfg(portada={"activar": False},
             tablas_figuras={"titulos_tablas": {"2": "Participantes"}}),
    )
    etiquetas = [p.text for p in d.paragraphs if p.text.startswith("Tabla")]
    assert etiquetas == ["Tabla 1", "Tabla 2\nParticipantes"]


def test_rotulos_idempotentes():
    d = Document()
    table = d.add_table(rows=1, cols=1)
    table.cell(0, 0).text = "x"
    cfg = _cfg(portada={"activar": False})
    format_document(d, cfg)
    format_document(d, cfg)
    etiquetas = [p for p in d.paragraphs if p.text.startswith("Tabla")]
    assert [p.text for p in etiquetas] == ["Tabla 1"]
    assert sum("_apa_tabla_1" in p._p.xml for p in d.paragraphs) == 1


def test_indice_tablas_hipervinculos_y_pageref():
    d = Document()
    d.add_heading("Introducción", level=1)
    d.add_paragraph("Texto del cuerpo.")
    table = d.add_table(rows=1, cols=1)
    table.cell(0, 0).text = "x"
    stats = format_document(
        d,
        _cfg(portada={"activar": False},
             tablas_figuras={"indice_tablas": True,
                             "titulos_tablas": {1: "Resultados"}}),
    )
    cuerpo = d.element.body
    enlaces = cuerpo.xpath('.//w:hyperlink[@w:anchor="_apa_tabla_1"]')
    assert len(enlaces) == 1
    assert "Tabla 1 Resultados" in "".join(enlaces[0].itertext())
    assert cuerpo.xpath('.//w:instrText[contains(text(), "PAGEREF _apa_tabla_1")]')
    assert "updateFields" in d.settings.element.xml
    assert stats["indices_generados"] == 1


def test_indice_antes_del_primer_titulo_nivel_1():
    d = Document()
    d.add_paragraph("Mi título", style="Title")
    d.add_heading("Resumen", level=1)
    d.add_paragraph("Resumen breve.")
    d.add_heading("Introducción", level=1)
    d.add_paragraph("Texto.")
    table = d.add_table(rows=1, cols=1)
    table.cell(0, 0).text = "x"
    format_document(d, _cfg(tablas_figuras={"indice_tablas": True}))
    textos = [p.text for p in d.paragraphs]
    posicion = textos.index("Índice de tablas")
    assert textos.index("Resumen") < posicion < textos.index("Introducción")
    assert d.paragraphs[posicion].paragraph_format.page_break_before is True
    assert d.paragraphs[posicion].alignment == 1  # centrado como nivel 1


def test_sin_tablas_no_hay_indice():
    d = Document()
    d.add_heading("Introducción", level=1)
    d.add_paragraph("Texto.")
    stats = format_document(
        d, _cfg(portada={"activar": False}, tablas_figuras={"indice_tablas": True}))
    assert "Índice de tablas" not in [p.text for p in d.paragraphs]
    assert stats["indices_generados"] == 0


def test_indice_figuras_con_imagen(tmp_path):
    png = tmp_path / "pixel.png"
    png.write_bytes(_png_1x1())
    d = Document()
    d.add_heading("Introducción", level=1)
    d.add_picture(str(png), width=Inches(1))
    stats = format_document(
        d,
        _cfg(portada={"activar": False},
             tablas_figuras={"indice_figuras": True,
                             "titulos_figuras": {1: "Modelo"}}),
    )
    cuerpo = d.element.body
    assert cuerpo.xpath('.//w:hyperlink[@w:anchor="_apa_figura_1"]')
    assert cuerpo.xpath('.//w:instrText[contains(text(), "PAGEREF _apa_figura_1")]')
    assert stats["indices_generados"] == 1


def test_indices_idempotentes():
    d = Document()
    d.add_heading("Introducción", level=1)
    d.add_paragraph("Texto.")
    table = d.add_table(rows=1, cols=1)
    table.cell(0, 0).text = "x"
    cfg = _cfg(portada={"activar": False}, tablas_figuras={"indice_tablas": True})
    format_document(d, cfg)
    format_document(d, cfg)
    textos = [p.text for p in d.paragraphs]
    assert textos.count("Índice de tablas") == 1
    assert len(d.element.body.xpath('.//w:hyperlink[@w:anchor="_apa_tabla_1"]')) == 1


def test_config_tablas_figuras_normaliza_y_valida():
    cfg = _cfg(tablas_figuras={"titulos_tablas": {"1": "Uno"}})
    assert cfg["tablas_figuras"]["titulos_tablas"] == {1: "Uno"}
    with pytest.raises(ValueError):
        _cfg(tablas_figuras={"rotulos": "sí"})
    with pytest.raises(ValueError):
        _cfg(tablas_figuras={"titulos_tablas": {"x": "Uno"}})


def _sin_estilos_heading():
    """Simula un .docx de otra herramienta: sin los estilos «Heading n» de Word."""
    d = Document()
    d.add_paragraph("Mi trabajo", style="Title")
    d.add_heading("Resultados", 1)
    d.add_paragraph("Texto " * 20)
    tabla = d.add_table(rows=2, cols=2)
    tabla.cell(0, 0).text, tabla.cell(0, 1).text = "A", "B"
    for estilo in list(d.styles):
        if estilo.name.lower().startswith("heading"):
            estilo.element.getparent().remove(estilo.element)
    return d


def test_indices_sin_estilo_heading_1():
    d = _sin_estilos_heading()
    cfg = _cfg(tablas_figuras={"indice_tablas": True})
    stats = format_document(d, cfg)
    assert stats["indices_generados"] == 1
    titulo = next(p for p in d.paragraphs if p.text == "Índice de tablas")
    assert titulo.alignment == 1 and titulo.runs[0].bold is True
    assert d.styles["Heading 1"].element.xpath("boolean(./w:pPr/w:outlineLvl)")


def test_estilos_con_otro_nombre_se_encuentran():
    d = Document()
    d.add_paragraph("Texto", style="Normal")
    d.add_heading("Introducción", 1)
    # como hacen otras herramientas: el nombre del estilo con mayúscula, «Heading 1»
    d.styles["Heading 1"].element.xpath("./w:name")[0].set(
        "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}val", "Heading 1")
    d.add_table(rows=1, cols=1).cell(0, 0).text = "x"
    format_document(d, _cfg(portada={"activar": False}, tablas_figuras={"indice_tablas": True}))
    assert any(p.text == "Índice de tablas" for p in d.paragraphs)


# --------------------------------------------------------------------------- índice general
def _doc_con_secciones():
    d = Document()
    d.add_paragraph("Mi título de prueba", style="Title")
    d.add_heading("Resumen", level=1)
    d.add_paragraph("Resumen breve.")
    d.add_heading("Introducción", level=1)
    d.add_paragraph("Texto del cuerpo.")
    d.add_heading("Antecedentes", level=2)
    d.add_paragraph("Más texto.")
    d.add_heading("Detalle", level=3)
    d.add_paragraph("Texto de detalle.")
    d.add_heading("Referencias", level=1)
    d.add_paragraph("García, A. (2021). Título.")
    return d


def _linea_toc(d, texto):
    for p in d.paragraphs:
        nombre = (p.style.name if p.style is not None else "") or ""
        if not nombre.startswith("TOC"):
            continue
        for enlace in p._p.findall(qn("w:hyperlink")):
            if "".join(enlace.xpath(".//w:t/text()")).strip() == texto:
                return p
    raise AssertionError(f"No hay línea de índice para {texto!r}")


def _destinos_toc(d):
    destinos = {}
    for enlace in d.element.body.xpath('.//w:hyperlink[@w:anchor]'):
        texto = "".join(enlace.xpath(".//w:t/text()")).strip()
        destinos[texto] = enlace.get(qn("w:anchor"))
    return destinos


def test_indice_general_estructura_y_orden():
    d = _doc_con_secciones()
    stats = format_document(
        d, _cfg(portada={"activar": False}, indice_general={"activar": True}))
    textos = [p.text for p in d.paragraphs]
    assert textos.count("Contenido") == 1
    titulo = next(p for p in d.paragraphs if p.text == "Contenido")
    assert titulo.paragraph_format.page_break_before is True
    assert titulo.paragraph_format.alignment == WD_ALIGN_PARAGRAPH.CENTER
    assert titulo.runs and titulo.runs[0].bold is True
    assert textos.index("Contenido") < textos.index("Resumen")
    assert stats["indice_general"] == 1


def test_indice_general_hipervinculos_marcadores_y_pageref():
    d = _doc_con_secciones()
    format_document(d, _cfg(portada={"activar": False}, indice_general={"activar": True}))
    destinos = _destinos_toc(d)
    assert set(destinos) == {"Introducción", "Antecedentes", "Detalle"}
    for texto, ancla in destinos.items():
        assert ancla.startswith("_apa_seccion_")
        titulo = next(p for p in d.paragraphs if p.text.strip() == texto)
        nombres = [bs.get(qn("w:name")) for bs in titulo._p.findall(qn("w:bookmarkStart"))]
        assert ancla in nombres
    instr = " ".join(d.element.body.xpath('.//w:instrText/text()'))
    for ancla in destinos.values():
        assert f"PAGEREF {ancla}" in instr
    assert "updateFields" in d.settings.element.xml


def test_indice_general_sangria_por_nivel_y_puntos_guia():
    d = _doc_con_secciones()
    format_document(d, _cfg(portada={"activar": False}, indice_general={"activar": True}))
    esperado = {"Introducción": 0.0, "Antecedentes": 0.5, "Detalle": 1.0}
    for texto, pulgadas in esperado.items():
        linea = _linea_toc(d, texto)
        assert linea.paragraph_format.left_indent == Inches(pulgadas)
        tabs = list(linea.paragraph_format.tab_stops)
        assert len(tabs) == 1
        assert tabs[0].alignment == WD_TAB_ALIGNMENT.RIGHT
        assert tabs[0].leader == WD_TAB_LEADER.DOTS


def test_indice_general_excluye_resumen_referencias_y_si_mismo():
    d = _doc_con_secciones()
    format_document(d, _cfg(portada={"activar": False}, indice_general={"activar": True}))
    destinos = _destinos_toc(d)
    assert "Resumen" not in destinos
    assert "Referencias" not in destinos
    assert "Contenido" not in destinos


def test_indice_general_respeta_niveles():
    d = _doc_con_secciones()
    format_document(
        d, _cfg(portada={"activar": False},
                indice_general={"activar": True, "niveles": 1}))
    destinos = _destinos_toc(d)
    assert "Introducción" in destinos
    assert "Antecedentes" not in destinos
    assert "Detalle" not in destinos


def test_indice_general_sin_titulos_no_inserta_nada():
    d = Document()
    d.add_paragraph("Solo texto, sin títulos.")
    stats = format_document(
        d, _cfg(portada={"activar": False}, indice_general={"activar": True}))
    assert "Contenido" not in [p.text for p in d.paragraphs]
    assert stats["indice_general"] == 0


def test_indice_general_solo_resumen_y_referencias_no_inserta():
    d = Document()
    d.add_heading("Resumen", level=1)
    d.add_paragraph("Resumen breve.")
    d.add_heading("Referencias", level=1)
    d.add_paragraph("García, A. (2021). Título.")
    stats = format_document(
        d, _cfg(portada={"activar": False}, indice_general={"activar": True}))
    assert "Contenido" not in [p.text for p in d.paragraphs]
    assert stats["indice_general"] == 0


def test_indice_general_idempotente():
    d = _doc_con_secciones()
    cfg = _cfg(portada={"activar": False}, indice_general={"activar": True})
    primero = format_document(d, cfg)
    segundo = format_document(d, cfg)
    assert [p.text for p in d.paragraphs].count("Contenido") == 1
    assert len(_destinos_toc(d)) == 3
    assert primero["indice_general"] == 1
    assert segundo["indice_general"] == 0
    for texto in ("Introducción", "Antecedentes", "Detalle"):
        titulo = next(p for p in d.paragraphs if p.text.strip() == texto)
        marcadores = [
            bs for bs in titulo._p.findall(qn("w:bookmarkStart"))
            if (bs.get(qn("w:name")) or "").startswith("_apa_seccion_")
        ]
        assert len(marcadores) == 1


def test_indice_general_antes_del_indice_de_tablas():
    d = Document()
    d.add_paragraph("Mi título de prueba", style="Title")
    d.add_heading("Resumen", level=1)
    d.add_paragraph("Resumen breve.")
    d.add_heading("Introducción", level=1)
    tabla = d.add_table(rows=1, cols=1)
    tabla.cell(0, 0).text = "x"
    stats = format_document(
        d, _cfg(portada={"activar": False},
                indice_general={"activar": True},
                tablas_figuras={"indice_tablas": True}))
    textos = [p.text for p in d.paragraphs]
    assert textos.index("Contenido") < textos.index("Resumen")
    assert textos.index("Resumen") < textos.index("Índice de tablas")
    assert textos.index("Índice de tablas") < textos.index("Introducción")
    assert stats["indice_general"] == 1
    assert stats["indices_generados"] == 1


def test_indice_general_despues_de_la_portada():
    d = Document()
    d.add_paragraph("Mi título de prueba", style="Title")
    d.add_heading("Introducción", level=1)
    d.add_paragraph("Texto.")
    format_document(d, _cfg(indice_general={"activar": True}))
    textos = [p.text for p in d.paragraphs]
    assert textos.index("Contenido") > 0
    assert textos.index("Contenido") < textos.index("Introducción")


def test_config_indice_general_defaults():
    cfg = load_config()
    assert cfg["indice_general"] == {
        "activar": False,
        "titulo": "Contenido",
        "niveles": 3,
    }


@pytest.mark.parametrize(
    "over",
    [
        {"indice_general": {"activar": "sí"}},
        {"indice_general": {"titulo": ""}},
        {"indice_general": {"niveles": 0}},
        {"indice_general": {"niveles": "3"}},
        {"indice_general": {"niveles": True}},
    ],
)
def test_config_indice_general_invalida(over):
    with pytest.raises(ValueError):
        load_config(overrides=over)


def test_indice_general_desactivado_por_defecto():
    d = _doc_con_secciones()
    stats = format_document(d, _cfg(portada={"activar": False}))
    assert "Contenido" not in [p.text for p in d.paragraphs]
    assert stats["indice_general"] == 0


def test_indice_general_con_portada_y_resumen():
    d = _doc_con_secciones()
    format_document(d, _cfg(indice_general={"activar": True}))
    textos = [p.text for p in d.paragraphs]
    assert textos.index("Contenido") > 0
    assert textos.index("Contenido") < textos.index("Resumen")


def test_indice_general_antes_del_indice_de_tablas_sin_resumen():
    d = Document()
    d.add_paragraph("Mi título de prueba", style="Title")
    d.add_heading("Introducción", level=1)
    tabla = d.add_table(rows=1, cols=1)
    tabla.cell(0, 0).text = "x"
    stats = format_document(
        d, _cfg(indice_general={"activar": True},
                tablas_figuras={"indice_tablas": True}))
    textos = [p.text for p in d.paragraphs]
    assert textos.index("Contenido") < textos.index("Índice de tablas")
    assert textos.index("Índice de tablas") < textos.index("Introducción")
    assert stats["indice_general"] == 1
    assert stats["indices_generados"] == 1
