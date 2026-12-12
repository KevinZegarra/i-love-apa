"""Pruebas de `analizar_citas`: extracción y comparación de citas y referencias."""

import pytest
from docx import Document

from apa7 import analizar_citas


def _md(tmp_path, cuerpo: str, referencias=None):
    """Crea un .md con un cuerpo y, si se indica, una sección de referencias."""
    texto = cuerpo
    if referencias is not None:
        texto += "\n\n# Referencias\n\n" + "\n\n".join(referencias)
    ruta = tmp_path / "documento.md"
    ruta.write_text(texto, encoding="utf-8")
    return ruta


CASOS_CITAS = [
    # Paréntesis simples
    ("(García, 2021)", [("García", "2021")]),
    ("(García y López, 2019, p. 45)", [("García y López", "2019")]),
    ("(García et al., 2019)", [("García et al.", "2019")]),
    ("(García & López, 2019)", [("García & López", "2019")]),
    ("(INEI, 2020)", [("INEI", "2020")]),
    ("(OMS, 2020a)", [("OMS", "2020a")]),
    ("(García, s. f.)", [("García", "s. f.")]),
    ("(García, n.d.)", [("García", "n.d.")]),
    ("(Organización Mundial de la Salud, 2020)",
     [("Organización Mundial de la Salud", "2020")]),
    # Un paréntesis con varias citas produce una por cada una
    ("(García, 2021; López, 2020)", [("García", "2021"), ("López", "2020")]),
    ("(García, 2021) y (López, 2020)", [("García", "2021"), ("López", "2020")]),
    # Narrativas
    ("García (2021)", [("García", "2021")]),
    ("García y López (2020)", [("García y López", "2020")]),
    ("García et al. (2019)", [("García et al.", "2019")]),
    ("Según García (2021)", [("García", "2021")]),
    ("García (2021, p. 45)", [("García", "2021")]),
    ("Organización Mundial de la Salud (2020)",
     [("Organización Mundial de la Salud", "2020")]),
    # Falsos positivos que deben ignorarse
    ("(véase la Figura 1)", []),
    ("(n = 30)", []),
    ("(p. 45)", []),
    ("En 2021 se publicó el informe", []),
]


@pytest.mark.parametrize("texto,esperado", CASOS_CITAS)
def test_extrae_citas(tmp_path, texto, esperado):
    ruta = _md(tmp_path, texto, ["Otra, A. (2000). Título."])
    datos = analizar_citas(ruta)
    assert [(c["autor"], c["anio"]) for c in datos["citas"]] == esperado


def test_campos_de_cita_y_orden(tmp_path):
    ruta = _md(
        tmp_path,
        "Primero sin citas.\n\nSegún García (2021) y (López, 2020).",
        ["García, A. (2021). Título.", "López, B. (2020). Otro título."],
    )
    datos = analizar_citas(ruta)
    assert datos["citas"] == [
        {"texto": "García (2021)", "autor": "García", "anio": "2021", "parrafo": 2},
        {"texto": "(López, 2020)", "autor": "López", "anio": "2020", "parrafo": 2},
    ]


def test_extrae_referencias(tmp_path):
    ruta = _md(
        tmp_path,
        "(García, 2021). (Organización Mundial de la Salud, 2020a).",
        [
            "García, A. (2021). Título del artículo.",
            "Organización Mundial de la Salud. (2020a). Informe mundial.",
            "López, B. y Ruiz, C. (s. f.). Sin fecha.",
        ],
    )
    datos = analizar_citas(ruta)
    assert datos["referencias"] == [
        {
            "numero": 1,
            "texto": "García, A. (2021). Título del artículo.",
            "autor": "García",
            "anio": "2021",
        },
        {
            "numero": 2,
            "texto": "Organización Mundial de la Salud. (2020a). Informe mundial.",
            "autor": "Organización Mundial de la Salud",
            "anio": "2020a",
        },
        {
            "numero": 3,
            "texto": "López, B. y Ruiz, C. (s. f.). Sin fecha.",
            "autor": "López",
            "anio": "s. f.",
        },
    ]
    assert datos["citas_sin_referencia"] == []
    assert [r["numero"] for r in datos["referencias_sin_cita"]] == [3]


def test_coincidencia_completa(tmp_path):
    ruta = _md(tmp_path, "(García, 2021).", ["García, A. (2021). Título."])
    datos = analizar_citas(ruta)
    assert datos["citas_sin_referencia"] == []
    assert datos["referencias_sin_cita"] == []


def test_detecta_cita_y_referencia_faltantes(tmp_path):
    ruta = _md(tmp_path, "(García, 2021).", ["López, B. (2020). Título."])
    datos = analizar_citas(ruta)
    assert datos["citas_sin_referencia"] == [
        {"texto": "(García, 2021)", "autor": "García", "anio": "2021", "parrafo": 1}
    ]
    assert datos["referencias_sin_cita"] == [
        {"numero": 1, "texto": "López, B. (2020). Título."}
    ]


def test_letras_distintas_no_coinciden(tmp_path):
    ruta = _md(
        tmp_path,
        "(García, 2020a).",
        ["García, A. (2020b). Título B.", "García, A. (2020a). Título A."],
    )
    datos = analizar_citas(ruta)
    assert datos["citas_sin_referencia"] == []
    assert datos["referencias_sin_cita"] == [
        {"numero": 1, "texto": "García, A. (2020b). Título B."}
    ]


def test_cita_sin_letra_coincide_con_la_letra_existente(tmp_path):
    ruta = _md(tmp_path, "(García, 2020).", ["García, A. (2020a). Título."])
    datos = analizar_citas(ruta)
    assert datos["citas_sin_referencia"] == []
    assert datos["referencias_sin_cita"] == []


def test_compara_organizacion_et_al_y_tildes(tmp_path):
    ruta = _md(
        tmp_path,
        "(INEI, 2020). (García et al., 2019). (GARCIA, 2021).",
        [
            "INEI. (2020). Censo nacional.",
            "García, A., Pérez, B. y Ruiz, C. (2019). Estudio.",
            "García, A. (2021). Título.",
        ],
    )
    datos = analizar_citas(ruta)
    assert datos["citas_sin_referencia"] == []
    assert datos["referencias_sin_cita"] == []


def test_sin_fecha_equivale_a_n_d(tmp_path):
    ruta = _md(tmp_path, "(García, s. f.).", ["García, A. (n.d.). Título."])
    datos = analizar_citas(ruta)
    assert datos["citas_sin_referencia"] == []
    assert datos["referencias_sin_cita"] == []


def test_analiza_docx_sin_modificarlo(tmp_path):
    doc = Document()
    doc.add_paragraph("Texto con cita (García, 2021).")
    doc.add_paragraph("Referencias")  # sin estilo de título: se detecta por texto
    doc.add_paragraph("García, A. (2021). Título.")
    ruta = tmp_path / "trabajo.docx"
    doc.save(ruta)
    antes = ruta.read_bytes()

    datos = analizar_citas(ruta)

    assert datos["citas"] == [
        {"texto": "(García, 2021)", "autor": "García", "anio": "2021", "parrafo": 1}
    ]
    assert datos["referencias"] == [
        {
            "numero": 1,
            "texto": "García, A. (2021). Título.",
            "autor": "García",
            "anio": "2021",
        }
    ]
    assert datos["citas_sin_referencia"] == []
    assert datos["referencias_sin_cita"] == []
    assert ruta.read_bytes() == antes


def test_analiza_md_sin_modificarlo(tmp_path):
    ruta = _md(tmp_path, "(García, 2021).", ["García, A. (2021). Título."])
    antes = ruta.read_bytes()
    analizar_citas(ruta)
    assert ruta.read_bytes() == antes


def test_formato_no_admitido(tmp_path):
    ruta = tmp_path / "documento.pdf"
    ruta.write_bytes(b"%PDF-1.4")
    with pytest.raises(ValueError):
        analizar_citas(ruta)
