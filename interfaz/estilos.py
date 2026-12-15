"""Hoja de estilos de la interfaz (identidad propia de I Love APA)."""
from __future__ import annotations

import streamlit as st

ACENTO = "#4F46E5"
ACENTO_HOVER = "#4338CA"
ACENTO_SUAVE = "#EEF2FF"
VERDE = "#16A34A"
VERDE_HOVER = "#15803D"

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

:root {{
  --acento: {ACENTO}; --acento-hover: {ACENTO_HOVER}; --acento-suave: {ACENTO_SUAVE};
  --verde: {VERDE}; --verde-hover: {VERDE_HOVER};
  --fondo: #F5F7FB; --borde: #E2E8F0; --texto: #0F172A; --texto-suave: #475569;
}}

html, body, .stApp, [class*="st-"], button, input, textarea, select {{
  font-family: 'Inter', 'Segoe UI', system-ui, -apple-system, sans-serif;
}}
/* los íconos de Streamlit son una fuente especial: no se deben pisar */
[data-testid="stIconMaterial"], span[class*="material"], .material-icons {{
  font-family: 'Material Symbols Rounded', 'Material Symbols Outlined', 'Material Icons' !important;
}}
.stApp {{ background: var(--fondo); color: var(--texto); }}
#MainMenu, footer, [data-testid="stHeader"], [data-testid="stToolbar"],
[data-testid="stSidebar"], [data-testid="collapsedControl"] {{ display: none !important; }}
.block-container {{ max-width: 1480px; padding: 0 1.5rem 3rem; }}

/* ---------- barra superior ---------- */
.st-key-topbar {{
  background: #fff; border: 1px solid var(--borde); border-radius: 14px;
  margin: 1rem 0 1.5rem; padding: .45rem 1rem;
  box-shadow: 0 1px 2px rgba(15,23,42,.04);
}}
.st-key-topbar [data-testid="stHorizontalBlock"] {{
  align-items: center; flex-wrap: nowrap !important; gap: .4rem;
}}
.st-key-topbar [data-testid="stColumn"] {{ min-width: 0 !important; }}
.marca {{ font-size: 1.5rem; font-weight: 800; letter-spacing: -.5px; color: var(--texto);
  white-space: nowrap; }}
.marca .corazon {{ color: var(--acento); }}
.st-key-topbar button {{
  color: var(--texto); font-weight: 600; font-size: .92rem; border: 0; background: transparent;
  white-space: nowrap;
}}
.st-key-topbar button:hover {{ color: var(--acento); background: var(--acento-suave); }}

/* ---------- cabecera de inicio ---------- */
.hero {{ text-align: center; padding: 1.2rem 0 1.6rem; }}
.hero .hero-t {{
  font-size: 2.6rem; font-weight: 800; letter-spacing: -1px; line-height: 1.15;
  margin: 0 0 .7rem; color: var(--texto);
}}
.hero .hero-t span {{ color: var(--acento); }}
.hero p {{ font-size: 1.1rem; color: var(--texto-suave); max-width: 640px; margin: 0 auto; }}

/* ---------- tarjetas de herramientas ---------- */
div[class*="st-key-card_"] {{
  position: relative; background: #fff; border: 1px solid var(--borde); border-radius: 14px;
  padding: 1.4rem 1.4rem 1rem; box-shadow: 0 1px 2px rgba(15,23,42,.04);
  transition: transform .15s ease, box-shadow .15s ease, border-color .15s ease;
  min-height: 250px; gap: .4rem;
}}
div[class*="st-key-card_"]:hover {{
  transform: translateY(-3px); border-color: #C7D2FE;
  box-shadow: 0 10px 24px rgba(79,70,229,.13);
}}
.card-icono {{
  width: 54px; height: 54px; border-radius: 14px; display: flex; align-items: center;
  justify-content: center; font-size: 1.7rem; margin-bottom: .7rem;
}}
.card-titulo {{ font-size: 1.15rem; font-weight: 700; margin: 0 0 .35rem; color: var(--texto); }}
.card-desc {{ font-size: .92rem; color: var(--texto-suave); line-height: 1.5; margin: 0; }}
.card-aviso {{
  display: inline-block; margin-top: .6rem; font-size: .78rem; font-weight: 600;
  background: #FEF3C7; color: #92400E; border-radius: 999px; padding: .15rem .6rem;
}}
/* toda la tarjeta es clicable: el botón se estira sobre ella */
div[class*="st-key-card_"] .stButton {{ margin-top: auto; }}
div[class*="st-key-card_"] .stButton button {{
  position: static; border: 0; background: transparent; color: var(--acento);
  font-weight: 700; justify-content: flex-start; padding: .4rem 0 0; box-shadow: none;
}}
div[class*="st-key-card_"] [data-testid="stElementContainer"],
div[class*="st-key-card_"] .stButton {{ position: static !important; }}
div[class*="st-key-card_"] .stButton button::after {{
  content: ""; position: absolute; inset: 0; border-radius: 14px; z-index: 5; cursor: pointer;
}}
div[class*="st-key-card_"] .stButton button:disabled::after {{ display: none; }}
div[class*="st-key-card_"] .stButton button:hover {{ background: transparent; color: var(--acento-hover); }}

/* ---------- pantalla de herramienta ---------- */
.herr-cab {{ display: flex; gap: 1rem; align-items: center; margin: .4rem 0 1.2rem; }}
.herr-cab .card-icono {{ margin: 0; flex: 0 0 auto; }}
.herr-cab .herr-t {{ margin: 0; font-size: 1.7rem; font-weight: 800; letter-spacing: -.5px; }}
.herr-cab p {{ margin: .15rem 0 0; color: var(--texto-suave); }}
.paso {{ font-size: .8rem; font-weight: 700; letter-spacing: .06em; text-transform: uppercase;
  color: var(--acento); margin: 1.4rem 0 .4rem; }}
div[class*="st-key-panel_"] {{
  background: #fff; border: 1px solid var(--borde); border-radius: 14px; padding: 1.2rem 1.3rem;
}}
[data-testid="stFileUploaderDropzone"] {{
  background: #fff; border: 2px dashed #A5B4FC; border-radius: 14px; padding: 2.2rem 1rem;
}}
[data-testid="stFileUploaderDropzone"]:hover {{ background: var(--acento-suave); }}

/* ---------- botones ---------- */
.stButton button[kind="primary"] {{
  background: var(--acento); border: 0; border-radius: 10px; font-weight: 700;
  padding: .75rem 1rem; font-size: 1.05rem;
}}
.stButton button[kind="primary"]:hover:not(:disabled) {{ background: var(--acento-hover); }}
.stDownloadButton button {{
  background: var(--verde); color: #fff; border: 0; border-radius: 10px; font-weight: 700;
  padding: .75rem 1rem; font-size: 1.05rem;
}}
.stDownloadButton button:hover {{ background: var(--verde-hover); color: #fff; }}
.stDownloadButton button p {{ color: #fff; }}

/* ---------- resultado ---------- */
.chips {{ display: flex; flex-wrap: wrap; gap: .5rem; margin: .6rem 0 1rem; }}
.chip {{ background: var(--acento-suave); color: var(--acento-hover); border-radius: 999px;
  padding: .3rem .8rem; font-size: .88rem; }}
.chip b {{ margin-right: .3rem; }}
.pie {{ text-align: center; color: #94A3B8; font-size: .82rem; margin-top: 2.5rem; }}
.guia h3 {{ margin-top: 1.4rem; }}
.herr-cab .herr-t, .hero .hero-t {{ display: block; }}


/* ---------- campos siempre claros (aunque el navegador esté en modo oscuro) ---------- */
:root {{ color-scheme: light; }}
label, [data-testid="stWidgetLabel"] p, [data-testid="stCaptionContainer"] {{ color: var(--texto) !important; }}
[data-baseweb="input"], [data-baseweb="base-input"], [data-baseweb="select"] > div,
[data-baseweb="textarea"], textarea, input {{
  background-color: #FFFFFF !important; color: var(--texto) !important;
}}
[data-baseweb="input"], [data-baseweb="select"] > div, [data-baseweb="textarea"] {{
  border: 1px solid var(--borde) !important; border-radius: 10px !important;
}}
[data-baseweb="input"]:focus-within, [data-baseweb="select"]:focus-within > div,
[data-baseweb="textarea"]:focus-within {{ border-color: var(--acento) !important; }}
[data-baseweb="popover"] li, [data-baseweb="menu"] {{ background: #fff !important; color: var(--texto) !important; }}
[data-testid="stFileUploaderDropzone"] button {{
  background: var(--acento) !important; color: #fff !important; border: 0 !important;
  border-radius: 10px !important; padding: .5rem 1rem !important; position: static !important;
}}
[data-testid="stFileUploaderDropzone"] button * {{ color: #fff !important; fill: #fff !important; }}
[data-testid="stFileUploaderDropzone"] small, [data-testid="stFileUploaderDropzone"] span {{ color: var(--texto-suave) !important; }}
[data-testid="stCheckbox"] label p {{ color: var(--texto) !important; }}
hr {{ border-color: var(--borde) !important; }}


/* ---------- vista previa ---------- */
div.st-key-preview_panel {{
  background: #fff; border: 1px solid var(--borde); border-radius: 14px; padding: 1rem 1.1rem 1.2rem;
  position: sticky; top: 1rem; box-shadow: 0 1px 2px rgba(15,23,42,.04);
}}
.vacio {{ text-align: center; color: var(--texto-suave); padding: 3.5rem 1rem; line-height: 1.7;
  border: 2px dashed var(--borde); border-radius: 12px; }}
.paginas {{ color: var(--texto-suave); font-size: .88rem; padding: .2rem 0 .5rem; }}
div.st-key-preview_panel img {{ border: 1px solid var(--borde); border-radius: 6px;
  box-shadow: 0 4px 14px rgba(15,23,42,.10); }}


/* ---------- informe del revisor ---------- */
.contadores {{ display: flex; gap: .8rem; flex-wrap: wrap; margin: .4rem 0 1.2rem; }}
.contador {{ flex: 1 1 150px; background: #fff; border: 1px solid var(--borde); border-radius: 14px;
  padding: .9rem 1.1rem; }}
.contador b {{ display: block; font-size: 1.9rem; line-height: 1.1; }}
.contador span {{ color: var(--texto-suave); font-size: .9rem; }}
.contador.c-error b {{ color: #DC2626; }} .contador.c-aviso b {{ color: #D97706; }}
.contador.c-info b {{ color: #0284C7; }} .contador.c-ok b {{ color: var(--verde); }}
.adv {{ border-radius: 12px; padding: .7rem 1rem; margin: .45rem 0; border: 1px solid; line-height: 1.5; }}
.adv-error {{ background: #FEF2F2; border-color: #FCA5A5; }}
.adv-aviso {{ background: #FFFBEB; border-color: #FCD34D; }}
.adv-info {{ background: #F0F9FF; border-color: #7DD3FC; }}
.adv .adv-id {{ font-family: ui-monospace, Consolas, monospace; font-size: .75rem; opacity: .7;
  margin-right: .5rem; }}
.adv .adv-ub {{ float: right; font-size: .78rem; font-weight: 600; background: rgba(15,23,42,.07);
  border-radius: 999px; padding: .1rem .6rem; margin-left: .6rem; }}
.lista-cita {{ background: #fff; border: 1px solid var(--borde); border-radius: 10px;
  padding: .55rem .9rem; margin: .4rem 0; font-size: .95rem; }}
.lista-cita small {{ color: var(--texto-suave); }}
.sec-t {{ font-weight: 700; font-size: 1.05rem; margin: 1.1rem 0 .3rem; }}


/* ---------- referencias ---------- */
.ref-item {{ padding: .55rem .9rem .55rem 2.2rem; text-indent: -1.3rem; line-height: 1.55; }}
.ref-aviso {{ color: #92400E; font-size: .82rem; display: block; text-indent: 0; margin-top: .2rem; }}
.vacio-lista {{ text-align: center; color: var(--texto-suave); padding: 2rem 1rem;
  border: 2px dashed var(--borde); border-radius: 12px; }}


/* ---------- flujo simplificado ---------- */
.grupo-t {{ font-size: 1.15rem; font-weight: 800; margin: 1.6rem 0 .6rem; color: var(--texto); }}
.archivo-ok {{ background: #fff; border: 1px solid var(--borde); border-radius: 10px; padding: .65rem .9rem; }}
.siguiente {{ color: var(--texto-suave); text-align: center; padding: 1.2rem 1rem; }}
div.st-key-barra_descarga {{ background: #fff; border: 1px solid #A7F3D0; border-left: 5px solid #10B981;
  border-radius: 12px; padding: .8rem 1rem; margin-bottom: .6rem; }}
.listo span {{ color: var(--texto-suave); font-size: .9rem; }}
div.st-key-preview_panel iframe {{ height: min(820px, 78vh) !important; }}
/* cuadro de subida en español */
[data-testid="stFileUploaderDropzoneInstructions"] > div {{ visibility: hidden; position: relative; height: 1.4rem; }}
[data-testid="stFileUploaderDropzoneInstructions"] > div::after {{
  visibility: visible; position: absolute; left: 0; top: 0; color: var(--texto-suave); font-size: .95rem;
  content: "Arrastra tu trabajo aquí (.docx, .md o .txt)"; white-space: nowrap; }}
[data-testid="stFileUploaderDropzone"] button > * {{ display: none !important; }}
[data-testid="stFileUploaderDropzone"] button::after {{ content: "Elegir archivo"; font-size: .95rem; color: #fff; }}
[data-testid="stFileUploaderDropzone"] button [data-testid="stIconMaterial"] {{ display: none; }}

@media (max-width: 640px) {{
  .hero .hero-t {{ font-size: 1.8rem; }}
  .hero p {{ font-size: 1rem; }}
  .herr-cab .herr-t {{ font-size: 1.35rem; }}
  .st-key-topbar button {{ font-size: .72rem; padding: .2rem .25rem; }}
  .marca {{ font-size: 1.15rem; }}
  .st-key-topbar {{ padding: .35rem .5rem; }}
}}
</style>
"""


def inyectar_estilos() -> None:
    st.markdown(CSS, unsafe_allow_html=True)
