"""Interfaz web con Streamlit para formatear documentos a normas APA 7."""
from __future__ import annotations

import streamlit as st

from apa7.config import FUENTES_APA
from interfaz.helpers import (
    SUPPORTED_EXTENSIONS,
    build_overrides,
    format_stats_rows,
    format_uploaded_bytes,
    list_profiles,
    load_profile_config,
)

DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"

st.set_page_config(
    page_title="I Love APA — Formateador APA 7",
    page_icon="📄",
    layout="centered",
)


def _sync_state_from_config(cfg: dict) -> None:
    """Inicializa o actualiza los controles del formulario con la configuración cargada."""
    st.session_state["tipo_documento"] = cfg["tipo_documento"]
    st.session_state["idioma"] = cfg["idioma"]
    st.session_state["fuente_nombre"] = cfg["fuente"]["nombre"]
    st.session_state["fuente_tamano"] = float(cfg["fuente"]["tamano"])
    st.session_state["pagina_tamano"] = cfg["pagina"]["tamano"]
    st.session_state["justificado"] = bool(cfg["parrafo"]["justificado"])
    st.session_state["ordenar_referencias"] = bool(
        cfg["referencias"]["ordenar_alfabeticamente"]
    )
    st.session_state["portada_activar"] = bool(cfg["portada"]["activar"])
    st.session_state["portada_titulo"] = cfg["portada"]["titulo"]
    st.session_state["portada_autor"] = cfg["portada"]["autor"]
    st.session_state["portada_afiliacion"] = cfg["portada"]["afiliacion"]
    st.session_state["portada_curso"] = cfg["portada"]["curso"]
    st.session_state["portada_docente"] = cfg["portada"]["docente"]
    st.session_state["portada_fecha"] = cfg["portada"]["fecha"]
    st.session_state["titulo_corto"] = cfg["encabezado"]["titulo_corto"]


def _on_font_change() -> None:
    """Ajusta el tamaño recomendado en APA 7 cuando el usuario cambia de fuente."""
    nombre = st.session_state.get("fuente_nombre", "")
    if nombre in FUENTES_APA:
        st.session_state["fuente_tamano"] = float(FUENTES_APA[nombre])


def main() -> None:
    st.title("I Love APA")
    st.caption(
        "Formateador automático de documentos (.docx, .md, .txt) según normas APA 7."
    )

    profiles = list_profiles()
    profile_labels = list(profiles.keys())

    with st.sidebar:
        st.header("Configuración APA 7")
        selected_profile = st.selectbox(
            "Perfil base",
            options=profile_labels,
            key="perfil_seleccionado",
        )

    profile_path = profiles[selected_profile]
    cfg = load_profile_config(profile_path)

    if st.session_state.get("perfil_cargado") != selected_profile:
        _sync_state_from_config(cfg)
        st.session_state["perfil_cargado"] = selected_profile

    font_options = list(FUENTES_APA.keys())
    if st.session_state.get("fuente_nombre") not in font_options:
        font_options.append(st.session_state["fuente_nombre"])

    with st.sidebar:
        tipo_documento = st.selectbox(
            "Tipo de documento",
            options=["estudiante", "profesional"],
            format_func=lambda v: "Estudiante" if v == "estudiante" else "Profesional",
            key="tipo_documento",
        )
        idioma = st.selectbox(
            "Idioma",
            options=["es", "en"],
            format_func=lambda v: "Español" if v == "es" else "Inglés",
            key="idioma",
        )

        st.subheader("Fuente y tamaño")
        fuente_nombre = st.selectbox(
            "Fuente",
            options=font_options,
            key="fuente_nombre",
            on_change=_on_font_change,
        )
        fuente_tamano = st.number_input(
            "Tamaño (pt)",
            min_value=8.0,
            max_value=24.0,
            step=0.5,
            key="fuente_tamano",
        )

        st.subheader("Página y formato")
        pagina_tamano = st.selectbox(
            "Tamaño de página",
            options=["carta", "a4"],
            format_func=lambda v: "Carta (Letter)" if v == "carta" else "A4",
            key="pagina_tamano",
        )
        justificado = st.checkbox(
            "Texto justificado",
            key="justificado",
            help="APA 7 recomienda alineación a la izquierda (desactivado).",
        )
        ordenar_referencias = st.checkbox(
            "Ordenar referencias alfabéticamente",
            key="ordenar_referencias",
        )

    st.subheader("1. Sube tu documento")
    uploaded_file = st.file_uploader(
        "Archivo de entrada (.docx, .md o .txt)",
        type=list(SUPPORTED_EXTENSIONS),
    )

    st.subheader("2. Datos de portada y encabezado")
    portada_activar = st.checkbox("Incluir portada", key="portada_activar")

    if portada_activar:
        col1, col2 = st.columns(2)
        with col1:
            portada_titulo = st.text_input(
                "Título del documento",
                key="portada_titulo",
                placeholder="Vacío = toma el título del documento",
            )
            portada_autor = st.text_input(
                "Autor(es)",
                key="portada_autor",
            )
        with col2:
            portada_fecha = st.text_input(
                "Fecha",
                key="portada_fecha",
                help='Texto libre o "hoy" para usar la fecha actual.',
            )
            if tipo_documento == "estudiante":
                portada_curso = st.text_input("Curso", key="portada_curso")
            else:
                portada_curso = st.session_state.get("portada_curso", "")

        if tipo_documento == "estudiante":
            portada_docente = st.text_input("Docente", key="portada_docente")
        else:
            portada_docente = st.session_state.get("portada_docente", "")

        portada_afiliacion = st.text_area(
            "Afiliación / Institución",
            key="portada_afiliacion",
            height=80,
            help="Puedes separar líneas con Enter (p. ej. Universidad y Facultad).",
        )
    else:
        portada_titulo = st.session_state.get("portada_titulo", "")
        portada_autor = st.session_state.get("portada_autor", "")
        portada_afiliacion = st.session_state.get("portada_afiliacion", "")
        portada_curso = st.session_state.get("portada_curso", "")
        portada_docente = st.session_state.get("portada_docente", "")
        portada_fecha = st.session_state.get("portada_fecha", "")

    if tipo_documento == "profesional":
        titulo_corto = st.text_input(
            "Título corto para encabezado (máx. 50 caracteres)",
            max_chars=50,
            key="titulo_corto",
            help="Si se deja vacío, se usa el título principal en mayúsculas.",
        )
    else:
        titulo_corto = st.session_state.get("titulo_corto", "")

    st.subheader("3. Formatear y descargar")
    format_clicked = st.button(
        "Formatear a APA 7",
        type="primary",
        disabled=uploaded_file is None,
        use_container_width=True,
    )

    if format_clicked and uploaded_file is not None:
        overrides = build_overrides(
            tipo_documento=tipo_documento,
            idioma=idioma,
            fuente_nombre=fuente_nombre,
            fuente_tamano=fuente_tamano,
            pagina_tamano=pagina_tamano,
            justificado=justificado,
            ordenar_referencias=ordenar_referencias,
            portada_activar=portada_activar,
            portada_titulo=portada_titulo,
            portada_autor=portada_autor,
            portada_afiliacion=portada_afiliacion,
            portada_curso=portada_curso,
            portada_docente=portada_docente,
            portada_fecha=portada_fecha,
            titulo_corto=titulo_corto,
            base_cfg=cfg,
        )
        try:
            with st.spinner("Aplicando formato APA 7..."):
                out_bytes, out_name, stats = format_uploaded_bytes(
                    uploaded_file.name,
                    uploaded_file.getvalue(),
                    cfg=cfg,
                    overrides=overrides,
                )
            st.session_state["resultado_apa"] = {
                "bytes": out_bytes,
                "name": out_name,
                "stats": stats,
                "source_name": uploaded_file.name,
            }
        except Exception as exc:  # noqa: BLE001 - mostrar error claro en la interfaz
            st.session_state.pop("resultado_apa", None)
            st.error(f"No se pudo formatear el archivo: {exc}")

    resultado = st.session_state.get("resultado_apa")
    if resultado and uploaded_file is not None and resultado["source_name"] == uploaded_file.name:
        st.success(f"Documento formateado correctamente: {resultado['name']}")
        rows = format_stats_rows(resultado["stats"])
        if rows:
            st.dataframe(
                [{"Elemento": label, "Cantidad": count} for label, count in rows],
                hide_index=True,
                use_container_width=True,
            )
        st.download_button(
            label="Descargar documento APA 7",
            data=resultado["bytes"],
            file_name=resultado["name"],
            mime=DOCX_MIME,
            use_container_width=True,
        )


if __name__ == "__main__":
    main()
