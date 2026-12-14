"""Funciones de apoyo para conectar Streamlit con el núcleo APA 7.

Solo se usan `apa7.config.load_config` y `apa7.formatter.format_file` del núcleo.
"""
from __future__ import annotations

import io
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

from apa7 import analizar_citas, detectar_elementos, revisar_documento
from apa7.config import load_config
from apa7.formatter import format_file

ROOT_DIR = Path(__file__).resolve().parent.parent
PERFILES_DIR = ROOT_DIR / "perfiles"

STAT_LABELS = {
    "portada": "Portada generada",
    "titulo": "Títulos principales",
    "titulo_repetido_en_cuerpo": "Título repetido en el cuerpo",
    "parrafos": "Párrafos de cuerpo",
    "parrafos_resumen": "Párrafos de resumen",
    "parrafos_vacios_eliminados": "Párrafos vacíos eliminados",
    "citas_en_bloque": "Citas en bloque",
    "listas": "Elementos de lista",
    "leyendas": "Leyendas de tabla o figura",
    "figuras": "Figuras",
    "referencias": "Referencias",
    "referencias_ordenadas": "Referencias ordenadas",
    "tablas": "Tablas formateadas",
    "titulos_en_linea": "Títulos 4 y 5 en línea con el texto",
    "rotulos_tablas": "Rótulos de tabla",
    "rotulos_figuras": "Rótulos de figura",
    "indices_generados": "Índices generados",
}

_RUTAS_LIBREOFFICE_WINDOWS = (
    r"C:\Program Files\LibreOffice\program\soffice.exe",
    r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
)


@dataclass
class Resultado:
    """Resultado de formatear un archivo subido."""

    docx: bytes
    nombre_docx: str
    stats: dict
    archivo_origen: str
    pdf: bytes | None = None
    nombre_pdf: str | None = None


# --------------------------------------------------------------------------- perfiles
def list_profiles(perfiles_dir: Path | None = None) -> dict[str, Path | None]:
    """Devuelve {etiqueta_visible: ruta_yaml_o_None} con los perfiles disponibles."""
    directory = perfiles_dir if perfiles_dir is not None else PERFILES_DIR
    profiles: dict[str, Path | None] = {"Por defecto (APA 7 base)": None}
    if directory.is_dir():
        for yaml_path in sorted(directory.glob("*.yaml")):
            nombre = yaml_path.stem.replace("_", " ").capitalize()
            profiles[f"{nombre} ({yaml_path.name})"] = yaml_path
    return profiles


def load_profile_config(profile_path: Path | None) -> dict:
    """Carga la configuración base usando únicamente `apa7.config.load_config`."""
    return load_config(profile_path)


# --------------------------------------------------------------------------- overrides
def _fusionar(base: dict, extra: dict) -> dict:
    salida = {k: (dict(v) if isinstance(v, dict) else v) for k, v in base.items()}
    for clave, valor in extra.items():
        if isinstance(valor, dict) and isinstance(salida.get(clave), dict):
            salida[clave] = _fusionar(salida[clave], valor)
        else:
            salida[clave] = valor
    return salida


def build_overrides(valores: dict[str, object], base_cfg: dict,
                    forzados: dict | None = None) -> dict:
    """Arma los `overrides` de `format_file` solo con lo que el usuario cambió.

    `valores` usa claves con puntos (p. ej. "portada.autor"). Un valor igual al de la
    configuración base no se envía, así los datos del front matter de un .md no se pisan
    con campos vacíos. `forzados` son los ajustes fijos de la herramienta elegida.
    """
    cambios: dict = {}
    for clave, valor in valores.items():
        ruta = clave.split(".")
        actual: object = base_cfg
        for parte in ruta:
            actual = actual.get(parte) if isinstance(actual, dict) else None
        if valor != actual:
            nodo = cambios
            for parte in ruta[:-1]:
                nodo = nodo.setdefault(parte, {})
            nodo[ruta[-1]] = valor
    return _fusionar(cambios, forzados or {})


# --------------------------------------------------------------------------- LibreOffice / PDF
def find_libreoffice() -> str | None:
    """Ruta del ejecutable de LibreOffice si está instalado, o None."""
    exe = shutil.which("soffice") or shutil.which("libreoffice")
    if exe:
        return exe
    for ruta in _RUTAS_LIBREOFFICE_WINDOWS:
        if Path(ruta).is_file():
            return ruta
    return None


def _docx_a_pdf(docx: Path) -> Path:
    exe = find_libreoffice()
    if not exe:
        raise RuntimeError("Para exportar a PDF necesitas tener LibreOffice instalado.")
    try:
        subprocess.run(
            [exe, "--headless", "--convert-to", "pdf", "--outdir", str(docx.parent), str(docx)],
            check=True, capture_output=True, timeout=180,
        )
    except (subprocess.SubprocessError, OSError) as exc:
        raise RuntimeError("LibreOffice no pudo convertir el documento a PDF.") from exc
    pdf = docx.with_suffix(".pdf")
    if not pdf.is_file():
        raise RuntimeError("LibreOffice no generó el PDF.")
    return pdf


# --------------------------------------------------------------------------- formateo
def format_uploaded_bytes(file_name: str, file_bytes: bytes, cfg: dict, overrides: dict,
                          to_pdf: bool = False) -> Resultado:
    """Guarda el archivo subido en una carpeta temporal y aplica `format_file`."""
    safe_name = Path(file_name).name
    if not safe_name:
        raise ValueError("El nombre del archivo subido no es válido.")

    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir)
        src = tmp_path / safe_name
        src.write_bytes(file_bytes)
        dst = tmp_path / f"{src.stem}_APA7.docx"
        stats = format_file(src, dst, cfg=cfg, overrides=overrides)
        resultado = Resultado(
            docx=dst.read_bytes(), nombre_docx=dst.name, stats=stats, archivo_origen=file_name,
        )
        if to_pdf:
            pdf = _docx_a_pdf(dst)
            resultado.pdf = pdf.read_bytes()
            resultado.nombre_pdf = pdf.name
        return resultado


def format_stats_rows(stats: dict) -> list[tuple[str, int]]:
    """Convierte el diccionario de estadísticas en filas legibles en español."""
    rows: list[tuple[str, int]] = []
    for key, value in sorted(stats.items()):
        if key.startswith("titulos_nivel_"):
            label = f"Títulos nivel {key.removeprefix('titulos_nivel_')}"
        else:
            label = STAT_LABELS.get(key, key.replace("_", " ").capitalize())
        rows.append((label, int(value)))
    return rows


# --------------------------------------------------------------------------- vista previa
def pdf_a_imagenes(pdf: bytes, escala: float = 1.5) -> list[bytes]:
    """Convierte un PDF en una lista de imágenes PNG (una por página) para la vista previa."""
    import pypdfium2 as pdfium  # import tardío: solo se necesita al mostrar la vista previa

    documento = pdfium.PdfDocument(pdf)
    paginas: list[bytes] = []
    try:
        for indice in range(len(documento)):
            imagen = documento[indice].render(scale=escala).to_pil()
            salida = io.BytesIO()
            imagen.save(salida, format="PNG")
            paginas.append(salida.getvalue())
    finally:
        documento.close()
    return paginas


# --------------------------------------------------------------------------- tablas y figuras
def detectar_bytes(file_name: str, file_bytes: bytes) -> dict:
    """Lista las tablas y figuras de un archivo subido usando `apa7.detectar_elementos`."""
    safe_name = Path(file_name).name
    with tempfile.TemporaryDirectory() as tmp_dir:
        src = Path(tmp_dir) / safe_name
        src.write_bytes(file_bytes)
        return detectar_elementos(src)


# --------------------------------------------------------------------------- análisis (revisor y citas)
def _con_archivo_temporal(file_name: str, file_bytes: bytes, funcion):
    safe_name = Path(file_name).name
    with tempfile.TemporaryDirectory() as tmp_dir:
        src = Path(tmp_dir) / safe_name
        src.write_bytes(file_bytes)
        return funcion(src)


def revisar_bytes(file_name: str, file_bytes: bytes, cfg: dict | None = None) -> dict:
    """Informe del revisor APA para un archivo subido (`apa7.revisar_documento`)."""
    return _con_archivo_temporal(file_name, file_bytes, lambda ruta: revisar_documento(ruta, cfg))


def citas_bytes(file_name: str, file_bytes: bytes) -> dict:
    """Citas del texto contra la lista de referencias (`apa7.analizar_citas`)."""
    return _con_archivo_temporal(file_name, file_bytes, analizar_citas)


GRAVEDADES = (
    ("error", "Errores", "adv-error", "⛔"),
    ("aviso", "Avisos", "adv-aviso", "⚠️"),
    ("info", "Información", "adv-info", "ℹ️"),
)


def informe_en_texto(nombre: str, informe: dict) -> str:
    """Versión en texto plano del informe, para descargar."""
    r = informe["resumen"]
    lineas = [f"Informe del Revisor APA: {nombre}",
              f"Errores: {r['errores']} · Avisos: {r['avisos']} · Información: {r['informativos']}", ""]
    for clave, titulo, _, _ in GRAVEDADES:
        items = [a for a in informe["advertencias"] if a["gravedad"] == clave]
        if not items:
            continue
        lineas.append(titulo.upper())
        for a in items:
            donde = f" [{a['ubicacion']}]" if a.get("ubicacion") else ""
            lineas.append(f"- ({a['id']}){donde} {a['mensaje']}")
        lineas.append("")
    return "\n".join(lineas)
