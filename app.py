"""I Love APA: interfaz web (Streamlit) para formatear documentos en APA 7."""
from __future__ import annotations

import html
import io
import json
import zipfile
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

from apa7.config import FUENTES_APA
from interfaz.estilos import inyectar_estilos
from interfaz.helpers import (
    build_overrides,
    citas_bytes,
    construir_referencia,
    importar_referencias,
    ordenar_items,
    referencia_desde_doi,
    referencia_en_html,
    referencias_a_docx,
    detectar_bytes,
    GRAVEDADES,
    informe_en_texto,
    revisar_bytes,
    find_libreoffice,
    format_stats_rows,
    format_uploaded_bytes,
    list_profiles,
    load_profile_config,
    pdf_a_imagenes,
    ROOT_DIR,
)
from interfaz.iconos import icono_svg
from interfaz.visor import visor_html
from interfaz.herramientas import HERRAMIENTAS, POR_ID, Herramienta

DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
PDF_MIME = "application/pdf"

st.set_page_config(page_title="I Love APA", page_icon="📘", layout="wide")


# --------------------------------------------------------------------------- navegación
def ir(vista: str, herramienta: str | None = None) -> None:
    st.session_state["vista"] = vista
    st.session_state["herramienta"] = herramienta
    st.session_state.pop("resultado", None)


def barra_superior() -> None:
    with st.container(key="topbar"):
        c_marca, c_inicio, c_guia = st.columns([4, 1.3, 1.3])
        c_marca.markdown(
            '<span class="marca">I <span class="corazon">♥</span> APA</span>',
            unsafe_allow_html=True,
        )
        c_inicio.button("Inicio", key="nav_inicio", on_click=ir, args=("inicio",),
                        use_container_width=True)
        c_guia.button("Guía", key="nav_guia", on_click=ir, args=("guia",),
                      use_container_width=True)


# --------------------------------------------------------------------------- archivo en memoria
class _ArchivoMemoria:
    """Archivo ya subido: se conserva al cambiar de pantalla y se comporta como un `UploadedFile`."""

    def __init__(self, nombre: str, datos: bytes) -> None:
        self.name = nombre
        self._datos = datos
        self.file_id = f"mem-{abs(hash((nombre, len(datos))))}"

    def getvalue(self) -> bytes:
        return self._datos


def _guardar_subida(nombre: str, datos: bytes) -> None:
    st.session_state["subida"] = (nombre, datos)


def _cargar_ejemplo() -> None:
    ruta = ROOT_DIR / "ejemplos" / "ejemplo.md"
    _guardar_subida("ejemplo.md", ruta.read_bytes())


def _quitar_subida() -> None:
    st.session_state.pop("subida", None)
    st.session_state.pop("resultado", None)


def _tamano(datos: bytes) -> str:
    kb = len(datos) / 1024
    return f"{kb / 1024:.1f} MB" if kb >= 1024 else f"{kb:.0f} KB"


def _selector_archivo(h: Herramienta) -> _ArchivoMemoria | None:
    """Zona para subir el trabajo; si ya hay uno, lo muestra con el botón «Cambiar»."""
    previa = st.session_state.get("subida")
    if previa and Path(previa[0]).suffix.lstrip(".").lower() in h.extensiones:
        c1, c2 = st.columns([5, 1.3], vertical_alignment="center")
        c1.markdown(f'<div class="archivo-ok">📎 <b>{html.escape(previa[0])}</b> · {_tamano(previa[1])}</div>',
                    unsafe_allow_html=True)
        c2.button("Cambiar", key=f"cambiar_{h.id}", on_click=_quitar_subida, use_container_width=True)
        return _ArchivoMemoria(*previa)
    archivo = st.file_uploader(
        "Sube tu trabajo", type=list(h.extensiones), key=f"archivo_{h.id}",
        label_visibility="collapsed",
    )
    if archivo is not None:
        _guardar_subida(archivo.name, archivo.getvalue())
        return _ArchivoMemoria(archivo.name, archivo.getvalue())
    st.button("O prueba con un ejemplo", key=f"ejemplo_{h.id}", on_click=_cargar_ejemplo, type="tertiary")
    return None


# --------------------------------------------------------------------------- inicio
GRUPOS = (
    ("Dar formato a mi trabajo", ("completo", "pegar")),
    ("Revisar un trabajo", ("revisor", "citas")),
    ("Crear referencias", ("referencias",)),
)


def _tarjeta(h: Herramienta, hay_lo: bool) -> None:
    no_disponible = h.salida_pdf and not hay_lo
    with st.container(key=f"card_{h.id}"):
        aviso = (
            '<span class="card-aviso">Requiere LibreOffice instalado</span>'
            if no_disponible else ""
        )
        st.markdown(
            f'<div class="card-icono">{icono_svg(h.id, h.icono)}</div>'
            f'<p class="card-titulo">{html.escape(h.titulo)}</p>'
            f'<p class="card-desc">{html.escape(h.descripcion)}</p>{aviso}',
            unsafe_allow_html=True,
        )
        st.button("Abrir →", key=f"abrir_{h.id}", on_click=ir, args=("herramienta", h.id),
                  disabled=no_disponible)


def _tarjetas(herramientas: list[Herramienta], hay_lo: bool) -> None:
    for inicio in range(0, len(herramientas), 3):
        columnas = st.columns(3, gap="medium")
        for col, h in zip(columnas, herramientas[inicio:inicio + 3]):
            with col:
                _tarjeta(h, hay_lo)


def pantalla_inicio() -> None:
    st.markdown(
        '<div class="hero"><div class="hero-t">Deja tu trabajo en <span>APA 7</span> en segundos</div>'
        "<p>Sube tu documento, mira cómo queda y descárgalo listo para entregar.</p></div>",
        unsafe_allow_html=True,
    )
    _, centro, _ = st.columns([1, 3, 1])
    with centro:
        h = POR_ID["completo"]
        subido = st.file_uploader("Sube tu trabajo", type=list(h.extensiones), key="hero_up",
                                  label_visibility="collapsed")
        if subido is not None:
            _guardar_subida(subido.name, subido.getvalue())
            ir("herramienta", "completo")
            st.rerun()
        st.button("O prueba con un ejemplo", key="hero_ejemplo", type="tertiary",
                  on_click=lambda: (_cargar_ejemplo(), ir("herramienta", "completo")))
        rol = st.segmented_control("Soy", ["Estudiante", "Docente"], default="Estudiante",
                                   key="rol")

    hay_lo = find_libreoffice() is not None
    grupos = list(GRUPOS)
    if rol == "Docente":
        grupos = [grupos[1], grupos[0], grupos[2]]
    columnas = st.columns(3, gap="medium")
    for col, (titulo, ids) in zip(columnas, grupos):
        with col:
            st.markdown(f'<div class="grupo-t">{titulo}</div>', unsafe_allow_html=True)
            for i in ids:
                _tarjeta(POR_ID[i], hay_lo)
    usados = {i for _, ids in GRUPOS for i in ids}
    st.markdown('<div class="grupo-t">Más herramientas</div>', unsafe_allow_html=True)
    _tarjetas([x for x in HERRAMIENTAS if x.id not in usados], hay_lo)


def pantalla_guia() -> None:
    st.markdown(
        '<div class="herr-cab"><div><div class="herr-t">Guía rápida APA 7</div>'
        "<p>Lo que I Love APA aplica por ti y lo que conviene revisar.</p></div></div>",
        unsafe_allow_html=True,
    )
    st.markdown(
        """
<div class="guia">

### Se aplica automáticamente
- Página carta (o A4) con márgenes de 1 pulgada.
- Times New Roman 12 (también Calibri 11, Arial 11, Georgia 11…), interlineado doble.
- Sangría de 0.5 pulgadas en la primera línea de cada párrafo.
- Títulos de nivel 1 a 5, número de página arriba a la derecha.
- Portada de estudiante o profesional, resumen en página propia.
- Citas en bloque, tablas y listas con la fuente correcta.
- Referencias en página propia, con sangría francesa y orden alfabético.

### Cómo preparar tu archivo
1. Usa los **estilos de Word** (Título 1, Título 2…) en vez de poner negrita a mano.
2. Escribe «Resumen» y «Referencias» como título, solos en su línea.
3. Pon las citas largas (40 palabras o más) con el estilo **Cita**.
4. Una referencia por párrafo.

### Revisa siempre
- No genera citas ni referencias, ni corrige mayúsculas de los títulos.
- Abre el resultado en Word antes de entregarlo.

*Herramienta independiente, no afiliada a la American Psychological Association.*
</div>
        """,
        unsafe_allow_html=True,
    )
    st.button("← Volver al inicio", key="guia_volver", on_click=ir, args=("inicio",))


# --------------------------------------------------------------------------- herramienta
def _al_cambiar_fuente(k_nombre: str, k_tamano: str) -> None:
    nombre = st.session_state.get(k_nombre, "")
    if nombre in FUENTES_APA:
        st.session_state[k_tamano] = float(FUENTES_APA[nombre])


def _opciones_formato(k, cfg: dict, valores: dict) -> None:
    c1, c2 = st.columns(2)
    fuentes = list(FUENTES_APA)
    if cfg["fuente"]["nombre"] not in fuentes:
        fuentes.append(cfg["fuente"]["nombre"])
    with c1:
        valores["fuente.nombre"] = st.selectbox(
            "Fuente", fuentes, index=fuentes.index(cfg["fuente"]["nombre"]),
            key=k("fuente"), on_change=_al_cambiar_fuente, args=(k("fuente"), k("tamano")),
        )
        valores["pagina.tamano"] = st.selectbox(
            "Papel", ["carta", "a4"], index=["carta", "a4"].index(cfg["pagina"]["tamano"]),
            format_func=lambda v: "Carta (Letter)" if v == "carta" else "A4", key=k("papel"),
        )
    with c2:
        valores["fuente.tamano"] = st.number_input(
            "Tamaño de fuente (pt)", 8.0, 24.0, float(cfg["fuente"]["tamano"]), 0.5,
            key=k("tamano"),
        )
        valores["parrafo.interlineado"] = st.number_input(
            "Interlineado", 1.0, 3.0, float(cfg["parrafo"]["interlineado"]), 0.5,
            key=k("interlineado"),
        )
    valores["parrafo.justificado"] = st.checkbox(
        "Texto justificado", value=bool(cfg["parrafo"]["justificado"]), key=k("just"),
        help="APA 7 recomienda alineación a la izquierda.",
    )
    valores["referencias.ordenar_alfabeticamente"] = st.checkbox(
        "Ordenar las referencias alfabéticamente",
        value=bool(cfg["referencias"]["ordenar_alfabeticamente"]), key=k("orden"),
    )
    valores["cita_en_bloque.detectar_automaticamente"] = st.checkbox(
        "Convertir citas largas (40 palabras o más) en bloque",
        value=bool(cfg["cita_en_bloque"].get("detectar_automaticamente", True)), key=k("citalarga"),
        help="Detecta párrafos entre comillas de 40 palabras o más y les da formato de cita en bloque.",
    )
    ig = cfg.get("indice_general", {})
    valores["indice_general.activar"] = st.checkbox(
        "Incluir índice de contenido general",
        value=bool(ig.get("activar", False)), key=k("indicegen"),
        help="Tabla de contenido con los títulos del trabajo, navegable y con números de página.",
    )
    if valores["indice_general.activar"]:
        valores["indice_general.niveles"] = st.slider(
            "Niveles de título en el índice", 1, 5, int(ig.get("niveles", 3)), key=k("niveles"),
        )


def _opciones_portada(k, cfg: dict, valores: dict, tipo: str, con_titulo: bool = True) -> None:
    p = cfg["portada"]
    c1, c2 = st.columns(2)
    with c1:
        if con_titulo:
            valores["portada.titulo"] = st.text_input(
                "Título del trabajo", value=p["titulo"], key=k("titulo"),
                placeholder="Vacío = se toma del documento",
            )
        valores["portada.autor"] = st.text_input("Autor(es)", value=p["autor"], key=k("autor"))
    with c2:
        hoy = st.checkbox(
            "Usar la fecha de hoy", value=(p["fecha"].strip().lower() == "hoy"), key=k("hoy"),
        )
        if hoy:
            valores["portada.fecha"] = "hoy"
        else:
            valores["portada.fecha"] = st.text_input(
                "Fecha", value="" if p["fecha"].strip().lower() == "hoy" else p["fecha"],
                key=k("fecha"), placeholder="15 de diciembre de 2026",
            )
    with st.expander("Institución, curso y docente"):
        if tipo == "estudiante":
            valores["portada.curso"] = st.text_input("Curso", value=p["curso"], key=k("curso"))
            valores["portada.docente"] = st.text_input("Docente", value=p["docente"], key=k("docente"))
        valores["portada.afiliacion"] = st.text_area(
            "Institución", value=p["afiliacion"], key=k("afil"), height=80,
            help="Puedes separar líneas con Enter (por ejemplo, universidad y facultad).",
        )


def _opciones_encabezado(k, cfg: dict, valores: dict) -> None:
    valores["encabezado.titulo_corto"] = st.text_input(
        "Título corto del encabezado (máx. 50 caracteres)", max_chars=50,
        value=cfg["encabezado"]["titulo_corto"], key=k("corto"),
        help="Vacío = se usa el título en mayúsculas.",
    )


@st.cache_data(show_spinner=False, max_entries=16)
def _formatear_cache(nombre: str, datos: bytes, cfg_json: str, overrides_json: str, a_pdf: bool):
    """Formatea con caché: si nada cambió, la vista previa en vivo no vuelve a convertir."""
    return format_uploaded_bytes(
        nombre, datos, json.loads(cfg_json), json.loads(overrides_json), to_pdf=a_pdf,
    )


@st.cache_data(show_spinner=False, max_entries=16)
def _paginas_cache(pdf: bytes) -> list[bytes]:
    return pdf_a_imagenes(pdf)


def _panel_vista_previa(h: Herramienta, archivo, res, hay_lo: bool, en_vivo: bool) -> None:
    with st.container(key="preview_panel"):
        st.markdown('<div class="paso" style="margin-top:0">Vista previa</div>',
                    unsafe_allow_html=True)
        if not hay_lo:
            st.info("Para ver la vista previa instala LibreOffice (gratis) y reinicia la app. "
                    "Mientras tanto puedes formatear y descargar el .docx.")
            return
        if archivo is None:
            st.markdown('<div class="vacio">📄<br>Sube un archivo y aquí verás cómo queda, '
                        "página por página.</div>", unsafe_allow_html=True)
            return
        if res is None or res.pdf is None:
            st.markdown('<div class="vacio">👈<br>Pulsa «Formatear a APA 7» para ver la '
                        "vista previa.</div>", unsafe_allow_html=True)
            return
        try:
            paginas = _paginas_cache(res.pdf)
        except Exception as exc:  # noqa: BLE001
            st.error(f"No se pudo mostrar la vista previa. Detalle: {exc}")
            return
        st.markdown(f'<div class="paginas">{len(paginas)} páginas · '
                    'se actualiza sola al cambiar opciones'
                    "</div>", unsafe_allow_html=True)
        components.html(visor_html(paginas), height=820, scrolling=False)


@st.cache_data(show_spinner=False, max_entries=16)
def _detectar_cache(nombre: str, datos: bytes) -> dict:
    return detectar_bytes(nombre, datos)


def _panel_tablas_figuras(h: Herramienta, archivo) -> dict | None:
    """Bloque «Tablas y figuras»: rótulos, índices y nombres (a mano o sugeridos)."""
    if archivo is None:
        return None
    try:
        det = _detectar_cache(archivo.name, archivo.getvalue())
    except Exception as exc:  # noqa: BLE001
        st.caption(f"No se pudieron detectar tablas y figuras ({exc}).")
        return None
    tablas, figuras = det.get("tablas", []), det.get("figuras", [])
    st.divider()
    st.markdown("**Tablas y figuras**")
    if not tablas and not figuras:
        st.caption("No se encontraron tablas ni figuras en el documento.")
        return None

    base = f"tf|{h.id}|{archivo.file_id}"
    tf: dict = {"rotulos": st.checkbox(
        "Ponerles rótulo APA (Tabla 1, Figura 1…)", value=True, key=f"{base}|rot",
        help="«Tabla 1» en negrita y el título en cursiva, encima de cada tabla o figura.")}
    c1, c2 = st.columns(2)
    if tablas:
        with c1:
            tf["indice_tablas"] = st.checkbox("Índice de tablas", value=False, key=f"{base}|it")
    if figuras:
        with c2:
            tf["indice_figuras"] = st.checkbox("Índice de figuras", value=False, key=f"{base}|if")
    if tf.get("indice_tablas") or tf.get("indice_figuras"):
        st.caption("Los índices llevan enlaces. Si Word pregunta si actualizar los campos "
                   "al abrir el archivo, di que sí: así calcula los números de página.")

    modo = st.radio(
        "Nombres de tablas y figuras", ["auto", "manual"], horizontal=True, key=f"{base}|modo",
        format_func=lambda v: "Sugeridos (puedes corregirlos)" if v == "auto" else "Los escribo yo",
    )
    titulos: dict[str, dict[str, str]] = {"titulos_tablas": {}, "titulos_figuras": {}}
    grupos = (("Tabla", tablas, "titulos_tablas", "t"), ("Figura", figuras, "titulos_figuras", "f"))
    for etiqueta, items, clave, pref in grupos:
        for el in items:
            n = el["numero"]
            inicial = (el.get("titulo_actual") or "").strip()
            if not inicial and modo == "auto":
                inicial = (el.get("sugerencia") or "").strip()
            if inicial.lower() == f"{etiqueta} {n}".lower():
                inicial = ""
            ayuda = None
            if pref == "t" and el.get("primera_fila"):
                ayuda = "Columnas: " + " · ".join(str(c) for c in el["primera_fila"] if c)
            texto = st.text_input(
                f"{etiqueta} {n}", value=inicial, help=ayuda, placeholder="Título (opcional)",
                key=f"{base}|{modo}|{pref}{n}",
            )
            if texto.strip():
                titulos[clave][str(n)] = texto.strip()
    tf.update(titulos)
    return tf


def _cabecera(h: Herramienta) -> None:
    st.button("← Volver al inicio", key="volver", on_click=ir, args=("inicio",))
    st.markdown(
        f'<div class="herr-cab"><div class="card-icono">{icono_svg(h.id, h.icono)}</div>'
        f'<div><div class="herr-t">{html.escape(h.titulo)}</div><p>{html.escape(h.descripcion)}</p></div></div>',
        unsafe_allow_html=True,
    )


@st.cache_data(show_spinner=False, max_entries=16)
def _revisar_cache(nombre: str, datos: bytes) -> dict:
    return revisar_bytes(nombre, datos)


@st.cache_data(show_spinner=False, max_entries=16)
def _citas_cache(nombre: str, datos: bytes) -> dict:
    return citas_bytes(nombre, datos)


def _mostrar_revision(nombre: str, informe: dict) -> None:
    r = informe["resumen"]
    total = r["errores"] + r["avisos"] + r["informativos"]
    st.markdown(
        '<div class="contadores">'
        f'<div class="contador c-error"><b>{r["errores"]}</b><span>Errores</span></div>'
        f'<div class="contador c-aviso"><b>{r["avisos"]}</b><span>Avisos</span></div>'
        f'<div class="contador c-info"><b>{r["informativos"]}</b><span>Información</span></div></div>',
        unsafe_allow_html=True,
    )
    if total == 0:
        st.success("No se encontraron problemas. ¡Buen trabajo! Igual conviene una última lectura.")
        return
    for clave, titulo, clase, icono in GRAVEDADES:
        items = [a for a in informe["advertencias"] if a["gravedad"] == clave]
        if not items:
            continue
        st.markdown(f'<div class="sec-t">{icono} {titulo} ({len(items)})</div>', unsafe_allow_html=True)
        for a in items:
            ub = f'<span class="adv-ub">{html.escape(a["ubicacion"])}</span>' if a.get("ubicacion") else ""
            pista = COMO_ARREGLARLO.get(a["id"])
            pista_html = f'<div class="adv-pista"><b>Cómo corregirlo:</b> {html.escape(pista)}</div>' if pista else ""
            st.markdown(
                f'<div class="adv {clase}" title="{html.escape(a["id"])}">'
                f'<div class="adv-top"><span class="adv-msg">{html.escape(a["mensaje"])}</span>{ub}</div>'
                f'{pista_html}</div>', unsafe_allow_html=True,
            )
    st.download_button("⬇ Descargar informe (.txt)", informe_en_texto(nombre, informe),
                       f"informe_{nombre}.txt", "text/plain", key="dl_informe")


COMO_ARREGLARLO = {
    "ref_desordenada": "Ordena la lista de la A a la Z por el apellido del primer autor.",
    "ref_sin_cita": "Cita esa fuente en el texto o quítala de la lista de referencias.",
    "cita_sin_referencia": "Agrega la referencia completa al final del trabajo.",
    "ref_sin_anio": "Agrega el año de publicación, o escribe (s. f.) si no tiene.",
    "ref_sin_doi": "Si la fuente tiene DOI, agrégalo en formato https://doi.org/…",
    "ref_sin_punto_final": "Termina la referencia con punto (salvo que acabe en URL o DOI).",
    "ref_duplicada": "Deja una sola copia de la referencia repetida.",
    "falta_resumen": "Agrega una sección «Resumen» de 150 a 250 palabras.",
    "falta_referencias": "Agrega una sección «Referencias» al final.",
    "resumen_longitud": "Ajusta el resumen a un solo párrafo de 150 a 250 palabras.",
    "titulos_saltados": "No saltes niveles: después de un nivel 1 va un nivel 2, no un nivel 3.",
    "cita_larga_sin_bloque": "Las citas de 40 palabras o más van en bloque, con sangría y sin comillas.",
    "parrafo_muy_largo": "Divide el párrafo en dos o más ideas.",
    "ampersand_en_espanol": "En español usa «y» en lugar de «&» dentro del texto.",
    "espacios_dobles": "Deja un solo espacio entre palabras.",
}


def _lista_citas(titulo: str, items: list[dict], vacio: str, referencia: bool) -> None:
    st.markdown(f'<div class="sec-t">{titulo} ({len(items)})</div>', unsafe_allow_html=True)
    if not items:
        st.success(vacio)
        return
    for it in items:
        if referencia:
            extra = f'Referencia {it["numero"]}'
        else:
            extra = f'Párrafo {it["parrafo"]}' if it.get("parrafo") else ""
        st.markdown(
            f'<div class="lista-cita">{html.escape(it["texto"])}'
            f'{f"<br><small>{extra}</small>" if extra else ""}</div>', unsafe_allow_html=True,
        )


def _mostrar_citas(res: dict) -> None:
    n_c, n_r = len(res["citas"]), len(res["referencias"])
    st.markdown(
        '<div class="contadores c4">'
        f'<div class="contador"><b>{n_c}</b><span>Citas en el texto</span></div>'
        f'<div class="contador"><b>{n_r}</b><span>Referencias</span></div>'
        f'<div class="contador c-error"><b>{len(res["citas_sin_referencia"])}</b>'
        "<span>Citas sin referencia</span></div>"
        f'<div class="contador c-aviso"><b>{len(res["referencias_sin_cita"])}</b>'
        "<span>Referencias sin cita</span></div></div>", unsafe_allow_html=True,
    )
    if n_c == 0 and n_r == 0:
        st.info("No se detectaron citas ni referencias. Revisa que la lista tenga un título "
                "«Referencias» y que las citas sigan el formato (Autor, año).")
        return
    c1, c2 = st.columns(2, gap="large")
    with c1:
        _lista_citas("Citas sin referencia", res["citas_sin_referencia"],
                     "Todas las citas tienen su referencia.", referencia=False)
    with c2:
        _lista_citas("Referencias sin cita", res["referencias_sin_cita"],
                     "Todas las referencias se citan en el texto.", referencia=True)
    with st.expander("Ver todas las citas y referencias detectadas"):
        st.dataframe(
            [{"Cita": c["texto"], "Autor": c["autor"], "Año": c["anio"], "Párrafo": c["parrafo"]}
             for c in res["citas"]], hide_index=True, use_container_width=True)
        st.dataframe(
            [{"N.º": r["numero"], "Referencia": r["texto"]} for r in res["referencias"]],
            hide_index=True, use_container_width=True)


def pantalla_analisis(h: Herramienta) -> None:
    """Herramientas que solo analizan (no generan un documento nuevo)."""
    _cabecera(h)
    archivo = _selector_archivo(h)
    if archivo is None:
        st.info("Sube tu trabajo y verás el resultado al instante. Tu archivo no se modifica.")
        return
    try:
        with st.spinner("Revisando el documento…"):
            if h.modo == "revisar":
                informe = _revisar_cache(archivo.name, archivo.getvalue())
            else:
                res = _citas_cache(archivo.name, archivo.getvalue())
    except Exception as exc:  # noqa: BLE001 - mensaje claro, sin trazas técnicas
        st.error(f"No se pudo analizar el archivo. Detalle: {exc}")
        return
    if h.modo == "revisar":
        _mostrar_revision(Path(archivo.name).stem, informe)
    else:
        _mostrar_citas(res)
    st.caption("Es una revisión automática con reglas fijas: puede equivocarse. "
               "Confirma cada punto antes de cambiar tu trabajo.")


class _TextoPegado:
    """Hace que un texto pegado se comporte como un archivo subido (.md)."""

    name = "texto_pegado.md"
    file_id = "pegado"

    def __init__(self, texto: str) -> None:
        self._datos = texto.encode("utf-8")

    def getvalue(self) -> bytes:
        return self._datos


EJEMPLO_PEGADO = (
    "# Resumen\n\nEscribe aquí tu resumen.\n\n# Introducción\n\nTexto del trabajo (García, 2021).\n\n"
    "## Antecedentes\n\n> Una cita larga va con el signo > al inicio.\n\n# Referencias\n\n"
    "García, L. (2021). *Título del libro*. Editorial."
)


def pantalla_lote(h: Herramienta) -> None:
    """Formatea varios archivos con las mismas opciones y entrega un .zip."""
    _cabecera(h)
    perfiles = list_profiles()
    st.markdown('<div class="paso">1 · Sube tus archivos</div>', unsafe_allow_html=True)
    archivos = st.file_uploader(
        "Arrastra aquí tus archivos (.docx, .md, .txt)", type=list(h.extensiones),
        accept_multiple_files=True, key=f"archivos_{h.id}",
    )
    st.markdown('<div class="paso">2 · Opciones para todos</div>', unsafe_allow_html=True)
    with st.container(key=f"panel_{h.id}"):
        perfil = st.selectbox("Perfil base", list(perfiles), key=f"perfil_{h.id}")
        try:
            cfg = load_profile_config(perfiles[perfil])
        except (ValueError, OSError) as exc:
            st.error(f"No se pudo cargar el perfil: {exc}")
            return

        def k(nombre: str) -> str:
            return f"{h.id}|{perfil}|{nombre}"

        valores: dict[str, object] = {}
        tipo = st.radio(
            "Tipo de documento", ["estudiante", "profesional"], horizontal=True,
            index=["estudiante", "profesional"].index(cfg["tipo_documento"]),
            format_func=lambda v: "Trabajo de estudiante" if v == "estudiante"
            else "Artículo profesional", key=k("tipo"),
        )
        valores["tipo_documento"] = tipo
        _opciones_portada(k, cfg, valores, tipo, con_titulo=False)
        st.caption("El título de cada trabajo se toma de su propio documento.")

    st.markdown('<div class="paso">3 · Formatea y descarga</div>', unsafe_allow_html=True)
    if len(archivos) > 25:
        st.warning("Son muchos archivos: procésalos en grupos de hasta 25.")
    if st.button(f"Formatear {len(archivos) or ''} archivos".replace("  ", " ").strip(),
                 type="primary", disabled=not archivos or len(archivos) > 25,
                 use_container_width=True, key="go_lote"):
        overrides = build_overrides(valores, cfg, {"portada": {"activar": True}})
        cfg_json, ov_json = json.dumps(cfg, default=str), json.dumps(overrides, default=str)
        buffer, filas, usados = io.BytesIO(), [], set()
        progreso = st.progress(0.0, text="Formateando…")
        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
            for i, f in enumerate(archivos, 1):
                try:
                    r = _formatear_cache(f.name, f.getvalue(), cfg_json, ov_json, False)
                    nombre, n = r.nombre_docx, 2
                    while nombre in usados:
                        nombre = f"{Path(r.nombre_docx).stem}_{n}.docx"
                        n += 1
                    usados.add(nombre)
                    zf.writestr(nombre, r.docx)
                    filas.append({"Archivo": f.name, "Estado": "✅ Listo", "Resultado": nombre})
                except Exception as exc:  # noqa: BLE001 - seguir con el resto
                    filas.append({"Archivo": f.name, "Estado": f"❌ {exc}", "Resultado": ""})
                progreso.progress(i / len(archivos), text=f"Formateando {i} de {len(archivos)}…")
        progreso.empty()
        st.session_state["lote"] = {"zip": buffer.getvalue(), "filas": filas}

    lote = st.session_state.get("lote")
    if lote:
        ok = sum(1 for f in lote["filas"] if f["Estado"].startswith("✅"))
        if ok:
            st.success(f"¡Listo! {ok} de {len(lote['filas'])} archivos en APA 7.")
            st.download_button("⬇ Descargar todo (.zip)", lote["zip"], "trabajos_APA7.zip",
                               "application/zip", use_container_width=True, key="dl_zip")
        else:
            st.error("No se pudo formatear ningún archivo.")
        st.dataframe(lote["filas"], hide_index=True, use_container_width=True)
        st.caption("Revisa cada resultado en Word antes de entregarlo.")


_CAMPOS_REF = {
    "libro": [("titulo", "Título *"), ("edicion", "Edición (ej. 2.ª ed.)"), ("editorial", "Editorial")],
    "articulo": [("titulo", "Título del artículo *"), ("revista", "Revista *"), ("volumen", "Volumen"),
                 ("numero", "Número"), ("paginas", "Páginas (ej. 45-60)"), ("doi", "DOI")],
    "web": [("titulo", "Título de la página *"), ("sitio", "Nombre del sitio web"),
            ("url", "URL *"), ("fecha", "Fecha de publicación (opcional)")],
    "tesis": [("titulo", "Título de la tesis *"), ("grado", "Grado (ej. Tesis de licenciatura)"),
              ("institucion", "Institución *"), ("url", "URL (opcional)")],
    "informe": [("titulo", "Título del informe *"), ("editorial", "Editorial / Organismo"),
                ("institucion", "Institución"), ("url", "URL (opcional)")],
}
_NOMBRES_TIPO = {"libro": "Libro", "articulo": "Artículo de revista", "web": "Página web",
                 "tesis": "Tesis", "informe": "Informe"}


def _agregar_referencia(ref: dict) -> None:
    st.session_state.setdefault("refs", []).append(ref)


def _parse_autores(texto: str) -> list[dict]:
    autores = []
    for linea in texto.splitlines():
        linea = linea.strip()
        if not linea:
            continue
        apellido, _, nombres = linea.partition(",")
        autores.append({"apellido": apellido.strip(), "nombres": nombres.strip()})
    return autores


def _referencias_a_mano() -> None:
    tipo = st.selectbox("Tipo de fuente", list(_NOMBRES_TIPO), format_func=_NOMBRES_TIPO.get, key="ref_tipo")
    datos: dict = {}
    es_org = st.checkbox("El autor es una organización", key=f"ref_org_{tipo}")
    if es_org:
        datos["organizacion"] = st.text_input("Organización", key=f"ref_o_{tipo}").strip()
    else:
        datos["autores"] = _parse_autores(st.text_area(
            "Autores (uno por línea: Apellido, Nombres)", key=f"ref_a_{tipo}", height=90,
            placeholder="García, Luis M.\nLópez, Ana",
        ))
    datos["anio"] = st.text_input("Año (vacío = s. f.)", key=f"ref_y_{tipo}").strip()
    campos = _CAMPOS_REF[tipo]
    for inicio in range(0, len(campos), 2):
        columnas = st.columns(2)
        for col, (campo, etiqueta) in zip(columnas, campos[inicio:inicio + 2]):
            with col:
                datos[campo] = st.text_input(etiqueta, key=f"ref_{tipo}_{campo}").strip()
    st.caption("* obligatorio. Lo demás es opcional: si falta algo, te avisaré en la lista.")
    datos = {c: v for c, v in datos.items() if v}
    if st.button("Agregar a mi lista", type="primary", key="ref_add"):
        try:
            _agregar_referencia(construir_referencia(tipo, datos))
            st.rerun()
        except ValueError as exc:
            st.error(str(exc))


def _referencias_por_doi() -> None:
    doi = st.text_input("DOI o enlace doi.org", key="ref_doi", placeholder="10.1000/xyz123")
    st.caption("Consulta Crossref: necesita conexión a internet. Revisa el resultado.")
    if st.button("Buscar y agregar", type="primary", key="ref_doi_btn", disabled=not doi.strip()):
        try:
            with st.spinner("Consultando Crossref…"):
                _agregar_referencia(referencia_desde_doi(doi.strip()))
            st.rerun()
        except Exception as exc:  # red, DOI inexistente, datos incompletos
            st.error(f"No se pudo obtener ese DOI: {exc}")


def _referencias_importar() -> None:
    st.caption("Exporta tu biblioteca de Zotero, Mendeley o EndNote como BibTeX (.bib) o RIS y súbela o pégala.")
    subido = st.file_uploader("Archivo .bib / .ris / .txt", type=["bib", "ris", "txt"], key="ref_file")
    pegado = st.text_area("…o pega el contenido", height=120, key="ref_pegado")
    texto = subido.getvalue().decode("utf-8", errors="replace") if subido else pegado
    if st.button("Importar", type="primary", key="ref_imp", disabled=not texto.strip()):
        correctas, errores = importar_referencias(texto)
        for ref in correctas:
            _agregar_referencia(ref)
        if correctas:
            st.success(f"Se importaron {len(correctas)} referencias.")
        for e in errores:
            st.warning(e)
        if not correctas and not errores:
            st.info("No se encontraron referencias en ese texto.")
        if correctas and not errores:
            st.rerun()


def pantalla_referencias(h: Herramienta) -> None:
    _cabecera(h)
    izq, der = st.columns([1, 1], gap="large")
    with izq:
        st.markdown('<div class="paso">1 · Agrega fuentes</div>', unsafe_allow_html=True)
        t1, t2, t3 = st.tabs(["A mano", "Por DOI", "Importar Zotero / BibTeX"])
        with t1:
            _referencias_a_mano()
        with t2:
            _referencias_por_doi()
        with t3:
            _referencias_importar()
    with der:
        st.markdown('<div class="paso">2 · Tu lista de referencias</div>', unsafe_allow_html=True)
        items = ordenar_items(st.session_state.get("refs", []))
        if not items:
            st.markdown('<div class="vacio-lista">Aún no hay referencias.<br>Agrega la primera con el formulario.</div>',
                        unsafe_allow_html=True)
            return
        for i, item in enumerate(items):
            c1, c2 = st.columns([12, 1])
            avisos = "".join(f'<span class="ref-aviso">⚠ {html.escape(a)}</span>' for a in item["advertencias"])
            c1.markdown(f'<div class="ref-item">{referencia_en_html(item["partes"])}{avisos}</div>',
                        unsafe_allow_html=True)
            if c2.button("", icon=":material/close:", key=f"ref_del_{i}_{hash(item['texto'])}", help="Quitar"):
                st.session_state["refs"].remove(item)
                st.rerun()
        st.markdown('<div class="paso">3 · Llévatelas</div>', unsafe_allow_html=True)
        st.download_button(
            "Descargar Word (APA 7)", referencias_a_docx(items), "referencias_APA7.docx",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            type="primary", key="ref_dl",
        )
        with st.expander("Copiar como texto"):
            st.code("\n\n".join(i["texto"] for i in items), language=None)
        if st.button("Vaciar lista", key="ref_clear"):
            st.session_state["refs"] = []
            st.rerun()


def pantalla_herramienta(h: Herramienta) -> None:
    if h.modo == "referencias":
        pantalla_referencias(h)
        return
    if h.modo in ("revisar", "citas"):
        pantalla_analisis(h)
        return
    if h.modo == "lote":
        pantalla_lote(h)
        return
    _cabecera(h)

    perfiles = list_profiles()
    etiquetas = list(perfiles)
    hay_lo = find_libreoffice() is not None
    completo = h.id == "completo"

    if h.modo == "pegar":
        st.markdown('<div class="paso">1 · Pega tu texto</div>', unsafe_allow_html=True)
        texto = st.text_area(
            "Tu texto", height=260, key="texto_pegado", label_visibility="collapsed",
            placeholder="Pega aquí tu texto. Marca los títulos con # (nivel 1), ## (nivel 2)…",
        )
        with st.expander("¿Cómo marco títulos, citas y listas?"):
            st.markdown(
                "Al pegar desde Word se pierden los estilos, así que márcalos tú:\n"
                "- `# Título` nivel 1, `## Título` nivel 2, `### Título` nivel 3.\n"
                "- `> texto` para una cita larga, `- texto` para viñetas.\n"
                "- `*cursiva*` y `**negrita**`.\n"
                "- Escribe `# Resumen` y `# Referencias` para esas secciones.\n"
                "- Puedes empezar con un bloque entre `---` con `titulo`, `autor`, `curso`…"
            )
            st.code(EJEMPLO_PEGADO, language="markdown")
        archivo = _TextoPegado(texto) if texto.strip() else None
    else:
        archivo = _selector_archivo(h)
    if h.ayuda:
        st.info(h.ayuda)

    if archivo is None:
        st.markdown(
            '<div class="siguiente">Después verás aquí la vista previa de tu documento, '
            "podrás ajustar las opciones y descargarlo en Word.</div>", unsafe_allow_html=True,
        )
        return

    zona_descarga = st.container()
    col_prev, col_opc = st.columns([2.1, 1], gap="large")
    res = None

    with col_opc:
        with st.container(key=f"panel_{h.id}"):
            # el perfil se lee antes de dibujar el selector para cargar sus valores
            perfil = st.session_state.get(f"perfil_{h.id}", etiquetas[0])
            if perfil not in perfiles:
                perfil = etiquetas[0]
            try:
                cfg = load_profile_config(perfiles[perfil])
            except (ValueError, OSError) as exc:
                st.error(f"No se pudo cargar el perfil: {exc}")
                return
            if not completo:
                st.selectbox("Estilo de la universidad", etiquetas, key=f"perfil_{h.id}")

            # las claves incluyen el perfil: al cambiarlo, los campos toman sus valores nuevos
            def k(nombre: str) -> str:
                return f"{h.id}|{perfil}|{nombre}"

            valores: dict[str, object] = {}
            forzados = dict(h.forzar)
            tipo = cfg["tipo_documento"]
            if "tipo" in h.secciones:
                tipo = st.radio(
                    "Tipo de documento", ["estudiante", "profesional"], horizontal=True,
                    index=["estudiante", "profesional"].index(cfg["tipo_documento"]),
                    format_func=lambda v: "Trabajo de estudiante" if v == "estudiante"
                    else "Artículo profesional", key=k("tipo"),
                )
                valores["tipo_documento"] = tipo
            if "formato" in h.secciones:
                _opciones_formato(k, cfg, valores)
                st.divider()
            if completo:
                con_portada = st.checkbox("Incluir portada", value=True, key=f"{h.id}|portada_on")
                forzados["portada"] = {"activar": con_portada}
                if con_portada:
                    _opciones_portada(k, cfg, valores, tipo)
                if not con_portada or tipo == "profesional":
                    _opciones_encabezado(k, cfg, valores)
            elif "portada" in h.secciones:
                _opciones_portada(k, cfg, valores, tipo)
            if not completo and ("encabezado" in h.secciones or "tipo" in h.secciones):
                if tipo == "profesional" or "encabezado" in h.secciones:
                    _opciones_encabezado(k, cfg, valores)
            tf = _panel_tablas_figuras(h, archivo)
            if completo:
                with st.expander("Más opciones (fuente, citas, índice…)"):
                    st.selectbox("Estilo de la universidad", etiquetas, key=f"perfil_{h.id}")
                    _opciones_formato(k, cfg, valores)

        if tf:
            forzados["tablas_figuras"] = tf
        overrides = build_overrides(valores, cfg, forzados)
        try:
            with st.spinner("Aplicando formato APA 7…"):
                res = _formatear_cache(
                    archivo.name, archivo.getvalue(), json.dumps(cfg, default=str),
                    json.dumps(overrides, default=str), hay_lo,
                )
            st.session_state["resultado"] = res
        except Exception as exc:  # noqa: BLE001 - mensaje claro, sin trazas técnicas
            st.session_state.pop("resultado", None)
            st.error(f"No se pudo formatear el archivo. Detalle: {exc}")

    with col_opc:
        if res is not None:
            cambios = [(t, n) for t, n in format_stats_rows(res.stats) if n > 0]
            if cambios:
                with st.expander("Qué cambié en tu documento"):
                    st.markdown("\n".join(f"- {t}: **{n}**" for t, n in cambios))
            try:
                r = _revisar_cache(archivo.name, archivo.getvalue())["resumen"]
                errores, avisos = r["errores"], r["avisos"]
            except Exception:  # noqa: BLE001 - la revisión es un extra, nunca bloquea
                errores = avisos = 0
            if errores + avisos:
                st.warning(f"El Revisor APA encontró {errores} errores y {avisos} avisos "
                           "para mirar antes de entregar.")
                st.button("Ver el detalle en Revisor APA", key="ir_revisor", on_click=ir,
                          args=("herramienta", "revisor"))

    with zona_descarga:
        if res is not None:
            with st.container(key="barra_descarga"):
                m, d1, d2 = st.columns([2.2, 1, 1], vertical_alignment="center")
                m.markdown('<div class="listo">✅ <b>Tu documento ya está en APA 7</b><br>'
                           '<span>Revísalo en Word antes de entregarlo.</span></div>',
                           unsafe_allow_html=True)
                d1.download_button("⬇ Descargar Word", res.docx, res.nombre_docx, DOCX_MIME,
                                   type="primary", use_container_width=True, key="dl_docx")
                if res.pdf:
                    d2.download_button("⬇ Descargar PDF", res.pdf, res.nombre_pdf, PDF_MIME,
                                       use_container_width=True, key="dl_pdf")

    with col_prev:
        _panel_vista_previa(h, archivo, res, hay_lo, True)


# --------------------------------------------------------------------------- principal
def main() -> None:
    inyectar_estilos()
    st.session_state.setdefault("vista", "inicio")
    barra_superior()
    vista = st.session_state["vista"]
    herramienta = POR_ID.get(st.session_state.get("herramienta") or "")
    if vista == "herramienta" and herramienta is not None:
        pantalla_herramienta(herramienta)
    elif vista == "guia":
        pantalla_guia()
    else:
        pantalla_inicio()
    st.markdown(
        '<div class="pie">I Love APA · herramienta independiente, no afiliada a la '
        "American Psychological Association ni a iLovePDF.</div>",
        unsafe_allow_html=True,
    )


main()
