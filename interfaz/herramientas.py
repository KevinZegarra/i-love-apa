"""Catálogo de herramientas: cada una es un preajuste sobre `format_file`."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Herramienta:
    id: str
    icono: str
    tinte: str  # color de fondo suave del ícono
    titulo: str
    descripcion: str
    extensiones: tuple[str, ...] = ("docx", "md", "txt")
    # Ajustes fijos que impone la herramienta (se aplican encima de lo que escriba el usuario).
    forzar: dict = field(default_factory=dict)
    # Bloques de opciones visibles: tipo, portada, encabezado, formato.
    secciones: tuple[str, ...] = ("portada",)
    salida_pdf: bool = False
    ayuda: str = ""
    # "formato", "revisar", "citas", "pegar" (texto pegado), "lote" (varios archivos) o "referencias"
    modo: str = "formato"


HERRAMIENTAS: tuple[Herramienta, ...] = (
    Herramienta(
        id="completo",
        icono="📘",
        tinte="#E0E7FF",
        titulo="Formato APA completo",
        descripcion="Portada, títulos, citas, referencias y número de página, todo en un paso.",
        forzar={"portada": {"activar": True}},
        secciones=("portada",),
    ),
    Herramienta(
        id="sin_portada",
        icono="📄",
        tinte="#E0F2FE",
        titulo="Sin portada",
        descripcion="Aplica APA 7 solo al cuerpo y a las referencias, sin generar portada.",
        forzar={"portada": {"activar": False}},
        secciones=("encabezado",),
    ),
    Herramienta(
        id="tipo",
        icono="🎓",
        tinte="#FCE7F3",
        titulo="Estudiante o profesional",
        descripcion="Elige entre trabajo de estudiante o artículo profesional con título corto.",
        secciones=("tipo", "portada", "encabezado"),
    ),
    Herramienta(
        id="markdown",
        icono="✍️",
        tinte="#DCFCE7",
        titulo="Markdown a Word APA",
        descripcion="Convierte un .md o .txt en un documento Word listo en APA 7.",
        extensiones=("md", "txt"),
        secciones=("portada",),
        ayuda=(
            "Puedes empezar el archivo con un encabezado YAML entre `---` con las claves "
            "`titulo`, `autor`, `afiliacion`, `curso`, `docente` y `fecha`. "
            "Se usan solo si no escribes esos datos abajo."
        ),
    ),
    Herramienta(
        id="personalizar",
        icono="🎛️",
        tinte="#FEF3C7",
        titulo="Personalizar",
        descripcion="Cambia fuente, tamaño, papel, interlineado y alineación a tu gusto.",
        secciones=("formato", "portada"),
    ),
    Herramienta(
        id="pdf",
        icono="📕",
        tinte="#FEE2E2",
        titulo="Exportar a PDF",
        descripcion="Formatea en APA 7 y entrega también el PDF listo para enviar.",
        forzar={"portada": {"activar": True}},
        secciones=("portada",),
        salida_pdf=True,
    ),
    Herramienta(
        id="revisor",
        icono="🔍",
        tinte="#CFFAFE",
        titulo="Revisor APA",
        descripcion="Encuentra errores en referencias, citas y estructura antes de entregar.",
        modo="revisar",
    ),
    Herramienta(
        id="citas",
        icono="🔗",
        tinte="#FFE4E6",
        titulo="Citas y referencias",
        descripcion="Comprueba que cada cita del texto tenga su referencia, y al revés.",
        modo="citas",
    ),
    Herramienta(
        id="pegar",
        icono="📋",
        tinte="#FEF9C3",
        titulo="Pegar texto",
        descripcion="Pega tu texto en un cuadro, sin subir archivo, y descarga el Word en APA 7.",
        secciones=("portada",),
        modo="pegar",
    ),
    Herramienta(
        id="lote",
        icono="🗂️",
        tinte="#EDE9FE",
        titulo="Varios archivos",
        descripcion="Formatea muchos trabajos de una vez y descárgalos juntos en un .zip.",
        secciones=("portada",),
        modo="lote",
    ),
    Herramienta(
        id="referencias",
        icono="📚",
        tinte="#DBEAFE",
        titulo="Generador de referencias",
        descripcion="Crea referencias APA 7 a mano, por DOI o desde Zotero y Mendeley, ya ordenadas.",
        modo="referencias",
    ),
)

POR_ID: dict[str, Herramienta] = {h.id: h for h in HERRAMIENTAS}
