"""Pruebas de la CLI: modo --revisar y salida --json."""

import json

from apa7.cli import main

REF_LIMPIA = "García, A. (2021). Título del libro."


def _md(tmp_path, texto: str, nombre: str = "documento.md"):
    ruta = tmp_path / nombre
    ruta.write_text(texto, encoding="utf-8")
    return ruta


def _documento(tmp_path, *, referencia: str = REF_LIMPIA, extra: str = "",
               nombre: str = "documento.md"):
    abstract = " ".join(["contenido"] * 160) + "."
    partes = [
        "# Resumen\n\n" + abstract,
        "# Introducción\n\nEl estudio revisa el tema (García, 2021).",
        "## Método\n\nSe aplicó un diseño descriptivo.",
    ]
    if extra:
        partes.append(extra)
    partes.append("# Referencias\n\n" + referencia)
    return _md(tmp_path, "\n\n".join(partes), nombre)


def test_revisar_documento_limpio(tmp_path, capsys):
    ruta = _documento(tmp_path)
    codigo = main([str(ruta), "--revisar"])
    salida = capsys.readouterr().out

    assert codigo == 0
    assert "Sin advertencias." in salida
    assert "Resumen: 0 errores, 0 avisos, 0 informativos" in salida
    assert not (tmp_path / "documento_APA7.docx").exists()


def test_revisar_agrupa_y_sale_con_error(tmp_path, capsys):
    ruta = _documento(
        tmp_path,
        referencia="García, A. (2021). Título del libro",
        extra="Se cita a (López, 2020).  Texto con espacios dobles.",
    )
    codigo = main([str(ruta), "--revisar"])
    salida = capsys.readouterr().out

    assert codigo == 1
    assert "Errores:" in salida and "cita_sin_referencia" in salida
    assert "Avisos:" in salida and "ref_sin_punto_final" in salida
    assert "Información:" in salida and "espacios_dobles" in salida
    assert salida.index("Errores:") < salida.index("Avisos:")
    assert salida.index("Avisos:") < salida.index("Información:")
    assert salida.rstrip().splitlines()[-1] == (
        "Resumen: 1 error, 1 aviso, 1 informativo"
    )
    assert "Párrafo 7" in salida  # ubicación de la cita sin referencia


def test_revisar_json_limpio(tmp_path, capsys):
    ruta = _documento(tmp_path)
    codigo = main([str(ruta), "--revisar", "--json"])
    datos = json.loads(capsys.readouterr().out)

    assert codigo == 0
    assert datos == {
        "advertencias": [],
        "resumen": {"errores": 0, "avisos": 0, "informativos": 0},
    }


def test_revisar_json_con_errores(tmp_path, capsys):
    ruta = _documento(
        tmp_path,
        referencia="García, A. (2021). Título del libro",
        extra="Se cita a (López, 2020).  Texto con espacios dobles.",
    )
    codigo = main([str(ruta), "--revisar", "--json"])
    datos = json.loads(capsys.readouterr().out)

    assert codigo == 1
    assert datos["resumen"] == {"errores": 1, "avisos": 1, "informativos": 1}
    assert {a["id"] for a in datos["advertencias"]} == {
        "cita_sin_referencia",
        "ref_sin_punto_final",
        "espacios_dobles",
    }


def test_revisar_json_varios_archivos(tmp_path, capsys):
    _documento(tmp_path, nombre="limpio.md")
    _md(tmp_path, "# Referencias\n\n" + REF_LIMPIA, "con_avisos.md")
    codigo = main([str(tmp_path), "--revisar", "--json"])
    datos = json.loads(capsys.readouterr().out)

    assert codigo == 0
    assert len(datos["archivos"]) == 2
    assert {item["archivo"].endswith(".md") for item in datos["archivos"]} == {True}
    assert all("advertencias" in item and "resumen" in item
               for item in datos["archivos"])


def test_revisar_usa_el_perfil(tmp_path, capsys):
    perfil = tmp_path / "perfil.yaml"
    perfil.write_text("revision:\n  resumen_min_palabras: 200\n", encoding="utf-8")
    ruta = _documento(tmp_path)
    codigo = main([str(ruta), "--revisar", "-c", str(perfil)])
    salida = capsys.readouterr().out

    assert codigo == 0
    assert "resumen_longitud" in salida
