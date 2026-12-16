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
div.st-key-barra_descarga {{ background: #F0FDF4; border: 1px solid #86EFAC;
  border-radius: 14px; padding: .8rem 1rem; margin-bottom: .6rem; }}
.listo span {{ color: var(--texto-suave); font-size: .9rem; }}
div.st-key-preview_panel iframe {{ height: min(820px, 78vh) !important; }}
/* cuadro de subida en español */
[data-testid="stFileUploaderDropzoneInstructions"] > div {{ font-size: 0 !important; }}
[data-testid="stFileUploaderDropzoneInstructions"] small, [data-testid="stFileUploaderDropzoneInstructions"] span {{ display: none !important; }}
[data-testid="stFileUploaderDropzone"] {{ flex-wrap: wrap; text-align: center; }}
[data-testid="stFileUploaderDropzoneInstructions"] > div::after {{
  content: "Arrastra tu archivo aquí"; font-size: .95rem; color: var(--texto-suave); }}
[data-testid="stFileUploaderDropzone"] button > * {{ display: none !important; }}
[data-testid="stFileUploaderDropzone"] button::after {{ content: "Elegir archivo"; font-size: .95rem; color: #fff; }}
[data-testid="stFileUploaderDropzone"] button [data-testid="stIconMaterial"] {{ display: none; }}


/* =====================  PULIDO VISUAL  ===================== */
:root {{ --sombra-suave: 0 1px 2px rgba(15,23,42,.05), 0 8px 24px rgba(15,23,42,.06);
  --sombra-acento: 0 2px 4px rgba(79,70,229,.10), 0 16px 40px rgba(79,70,229,.16);
  --salida: cubic-bezier(.22,1,.36,1); }}
.stApp {{ background-image: radial-gradient(1000px 420px at 50% -120px, #E0E7FF 0%, rgba(224,231,255,0) 70%);
  background-repeat: no-repeat; }}
:focus-visible {{ outline: 3px solid #A5B4FC !important; outline-offset: 2px; }}
::selection {{ background: #C7D2FE; color: var(--texto); }}

/* barra superior */
.st-key-topbar {{ box-shadow: var(--sombra-suave); border-radius: 16px; }}
.st-key-topbar [data-testid="stColumn"]:not(:first-child) .stButton {{ display: flex; justify-content: flex-end; }}
.st-key-topbar button {{
  width: auto !important; min-height: 2.6rem; padding: .5rem 1.4rem; font-size: 1rem;
  border: 1px solid var(--borde); background: #fff; border-radius: 12px;
  transition: background .18s var(--salida), border-color .18s var(--salida), color .18s var(--salida);
}}
.st-key-topbar button:hover {{ border-color: #A5B4FC; color: var(--acento-hover); background: var(--acento-suave); }}
.st-key-topbar button:active {{ transform: translateY(1px); }}

/* hero */
.hero {{ padding: 2.2rem 0 1.4rem; }}
.hero .hero-t {{ font-size: 3.2rem; letter-spacing: -1.6px; line-height: 1.08; text-wrap: balance;
  max-width: 880px; margin: 0 auto .9rem; }}
.hero p {{ font-size: 1.2rem; color: #334155; max-width: 560px; line-height: 1.5; }}

/* zona de subida: protagonista */
[data-testid="stFileUploaderDropzone"] {{
  background: #fff; border: 2px dashed #818CF8; border-radius: 20px; padding: 2.4rem 1.5rem;
  box-shadow: var(--sombra-suave); justify-content: center; gap: 1.2rem;
  transition: border-color .2s var(--salida), box-shadow .2s var(--salida), background .2s var(--salida), transform .2s var(--salida);
}}
[data-testid="stFileUploaderDropzone"]:hover, [data-testid="stFileUploaderDropzone"]:focus-within {{
  border-style: solid; border-color: var(--acento); background: #FAFAFF;
  box-shadow: var(--sombra-acento), 0 0 0 4px rgba(99,102,241,.14); transform: translateY(-2px);
}}
[data-testid="stFileUploaderDropzone"] button {{
  padding: .85rem 1.7rem !important; border-radius: 12px !important; font-weight: 700;
  box-shadow: 0 6px 16px rgba(79,70,229,.30); transition: background .18s var(--salida), transform .18s var(--salida);
}}
[data-testid="stFileUploaderDropzone"] button:hover {{ background: var(--acento-hover) !important; transform: translateY(-1px); }}
[data-testid="stFileUploaderDropzone"] button::after {{ font-size: 1.05rem; font-weight: 700; }}
[data-testid="stFileUploaderDropzoneInstructions"] > div::after {{ color: #334155; font-size: 1.02rem; }}
div.st-key-hero_up [data-testid="stFileUploaderDropzone"] {{ padding: 3rem 1.5rem; }}

/* «O prueba con un ejemplo» como enlace */
div[class*="st-key-hero_ejemplo"] .stButton, div[class*="st-key-ejemplo_"] .stButton {{ display: flex; justify-content: center; }}
div[class*="st-key-hero_ejemplo"] button, div[class*="st-key-ejemplo_"] button {{
  color: var(--acento-hover); font-weight: 600; text-decoration: underline; text-underline-offset: 4px;
  text-decoration-color: #A5B4FC; background: transparent; border: 0; padding: .5rem 1rem;
}}
div[class*="st-key-hero_ejemplo"] button:hover, div[class*="st-key-ejemplo_"] button:hover {{
  text-decoration-color: var(--acento); background: var(--acento-suave);
}}

/* selector Estudiante / Docente */
div.st-key-rol {{ width: 100%; text-align: center; margin: .4rem 0 .2rem; }}
div.st-key-rol label p {{ font-size: .95rem; font-weight: 600; color: #334155; }}
div.st-key-rol [data-testid="stButtonGroup"] {{ align-items: center; }}
div.st-key-rol [role="radiogroup"] {{
  display: inline-flex; gap: .3rem; padding: .3rem; background: #fff; border: 1px solid var(--borde);
  border-radius: 14px; box-shadow: var(--sombra-suave);
}}
div.st-key-rol button {{
  min-height: 2.7rem; padding: .5rem 1.6rem; font-size: 1rem; font-weight: 600; border: 0; border-radius: 10px;
  background: transparent; color: #334155; transition: background .18s var(--salida), color .18s var(--salida);
}}
div.st-key-rol button:hover {{ background: var(--acento-suave); color: var(--acento-hover); }}
div.st-key-rol button[data-selected="true"] {{ background: var(--acento); color: #fff; box-shadow: 0 4px 12px rgba(79,70,229,.30); }}
div.st-key-rol button[data-selected="true"] * {{ color: #fff !important; }}

/* grupos y tarjetas */
.grupo-t {{ font-size: 1.3rem; letter-spacing: -.3px; margin: 2.2rem 0 .8rem; }}
div[class*="st-key-card_"] {{
  display: flex; flex-direction: column; min-height: 235px; padding: 1.5rem 1.5rem 1.1rem; gap: .35rem;
  border-radius: 18px; box-shadow: var(--sombra-suave);
  transition: transform .25s var(--salida), box-shadow .25s var(--salida), border-color .25s var(--salida);
}}
div[class*="st-key-card_"]:hover, div[class*="st-key-card_"]:has(button:focus-visible) {{
  transform: translateY(-5px); border-color: #818CF8; box-shadow: var(--sombra-acento);
}}
div[class*="st-key-card_"]:has(button:focus-visible) {{ outline: 3px solid #A5B4FC; outline-offset: 2px; }}
div[class*="st-key-card_"] button:focus-visible {{ outline: none !important; }}
.card-icono {{
  width: 56px; height: 56px; border-radius: 16px; background: var(--acento-suave); color: var(--acento);
  border: 1px solid #E0E7FF; transition: background .25s var(--salida), color .25s var(--salida), transform .25s var(--salida);
}}
div[class*="st-key-card_"]:hover .card-icono {{ background: var(--acento); color: #fff; transform: scale(1.06) rotate(-3deg); }}
.card-titulo {{ font-size: 1.2rem; letter-spacing: -.2px; }}
.card-desc {{ font-size: .95rem; color: #475569; line-height: 1.55; }}
div[class*="st-key-card_"] [data-testid="stElementContainer"]:has(.stButton) {{ margin-top: auto; }}
div[class*="st-key-card_"] .stButton button {{ padding: .6rem 0 0; font-size: 1rem; transition: padding .25s var(--salida); }}
div[class*="st-key-card_"]:hover .stButton button {{ padding-left: .35rem; }}
.herr-cab .card-icono {{ width: 56px; height: 56px; }}

/* botones principales y secundarios */
.stButton button[kind="secondary"], .stDownloadButton button[kind="secondary"] {{ border-radius: 12px; }}
.stButton button, .stDownloadButton button {{ transition: background .18s var(--salida), box-shadow .18s var(--salida), transform .18s var(--salida); }}
.stDownloadButton button:hover:not(:disabled) {{ transform: translateY(-1px); box-shadow: 0 8px 20px rgba(22,163,74,.28); }}
.stDownloadButton button, .stButton button[kind="primary"] {{ box-shadow: 0 4px 12px rgba(15,23,42,.12); }}

/* ajustes de alineación */
div.st-key-hero_ejemplo .stButton {{ width: 100% !important; display: flex; justify-content: center; }}
div.st-key-rol [data-testid="stButtonGroup"] {{ width: 100% !important; display: flex; flex-direction: column; align-items: center; }}
div.st-key-rol {{ text-align: center; }}

.st-key-topbar [data-testid="stColumn"]:first-child {{ flex: 1 1 auto !important; }}
.st-key-topbar [data-testid="stColumn"]:not(:first-child) {{ flex: 0 0 auto !important; width: auto !important; }}
div.st-key-rol, div.st-key-hero_ejemplo {{ display: flex; flex-direction: column; align-items: center; width: 100% !important; }}
div.st-key-rol button[data-selected="true"] {{ background: var(--acento) !important; color: #fff !important; }}
div.st-key-rol button[data-selected="true"] p, div.st-key-rol button[data-selected="true"] span {{ color: #fff !important; }}
.hero p {{ text-wrap: balance; }}
[data-testid="stFileUploaderDropzoneInstructions"] {{ flex: 0 0 auto; }}

/* revisor: mensaje primero, ubicación como etiqueta, pista de corrección */
.adv-top {{ display: flex; justify-content: space-between; align-items: flex-start; gap: .8rem; }}
.adv-msg {{ font-weight: 600; }}
.adv .adv-ub {{ float: none; flex: none; white-space: nowrap; }}
.adv-pista {{ margin-top: .3rem; font-size: .92rem; color: #475569; }}
.adv-error .adv-msg::before {{ content: "● "; color: #DC2626; }}
.adv-aviso .adv-msg::before {{ content: "● "; color: #D97706; }}
.adv-info .adv-msg::before {{ content: "● "; color: #0284C7; }}
.contadores {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(88px, 1fr)); }}
.contador {{ min-width: 0; }}
div[data-testid="stExpander"] {{ margin-top: .8rem; }}
@media (max-width: 480px) {{
  .adv-top {{ flex-direction: column; gap: .3rem; }}
  .contadores.c4 {{ grid-template-columns: 1fr 1fr; }}
  .contador {{ padding: .7rem .8rem; }}
  .contador b {{ font-size: 1.5rem; }}
  .contador span {{ font-size: .8rem; }}
}}

/* lista de referencias: cada una en su tarjeta, con «quitar» en la misma línea (también en móvil) */
div[class*="st-key-refrow_"] [data-testid="stHorizontalBlock"] {{ flex-wrap: nowrap !important; align-items: center; gap: .3rem;
  background: #fff; border: 1px solid var(--borde); border-radius: 12px; padding: .15rem .5rem .15rem 0; margin-bottom: .5rem; }}
div[class*="st-key-refrow_"] [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:first-child {{ flex: 1 1 0 !important; min-width: 0 !important; }}
div[class*="st-key-refrow_"] [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:last-child {{ flex: 0 0 2.75rem !important; min-width: 2.75rem !important; width: 2.75rem !important; }}
.ref-item {{ overflow-wrap: anywhere; padding-top: .7rem; padding-bottom: .7rem; }}

/* =====================  ADAPTACIÓN A TABLET Y MÓVIL  ===================== */
@media (max-width: 1100px) {{
  /* vista previa y opciones se apilan; la vista previa deja de ser fija */
  [data-testid="stHorizontalBlock"]:has(.st-key-preview_panel) {{ flex-wrap: wrap !important; row-gap: 1rem; }}
  [data-testid="stHorizontalBlock"]:has(.st-key-preview_panel) > [data-testid="stColumn"] {{
    flex: 1 1 100% !important; width: 100% !important; min-width: 100% !important; }}
  div.st-key-preview_panel {{ position: static; }}
  /* tarjetas y bloques con varias columnas: 2 por fila en tablet, 1 en móvil */
  [data-testid="stHorizontalBlock"]:has([class*="st-key-card_"]) {{ flex-wrap: wrap !important; row-gap: .5rem; }}
  [data-testid="stHorizontalBlock"]:has([class*="st-key-card_"]) > [data-testid="stColumn"] {{
    flex: 1 1 300px !important; min-width: min(300px, 100%) !important; }}
  .hero .hero-t {{ font-size: 2.6rem; }}
}}
/* el visor no deja hueco bajo el iframe */
div.st-key-preview_panel [data-testid="stElementContainer"]:has(iframe) {{ height: min(820px, 78vh) !important; flex: 0 0 auto !important; }}
/* barra de descarga: los botones saltan de línea en vez de cortarse */
div.st-key-barra_descarga [data-testid="stHorizontalBlock"] {{ flex-wrap: wrap !important; gap: .6rem; }}
div.st-key-barra_descarga [data-testid="stColumn"] {{ flex: 1 1 200px !important; min-width: 200px !important; }}
div.st-key-barra_descarga [data-testid="stColumn"]:first-child {{ flex-basis: 260px !important; }}
.st-key-topbar button {{ min-height: 2.75rem; }}

/* táctil: objetivos de 44 px y texto de 16 px (evita el zoom automático de iOS) */
@media (pointer: coarse) {{
  .stButton button, .stDownloadButton button, .st-key-topbar button {{ min-height: 2.75rem; }}
  [data-baseweb="input"] input, [data-baseweb="textarea"] textarea, [data-baseweb="select"] > div {{
    min-height: 2.75rem; font-size: 16px !important; }}
  [data-testid="stCheckbox"] label, [data-testid="stRadio"] label, [data-testid="stToggle"] label {{
    min-height: 2.75rem; align-items: center; }}
  [data-testid="stExpander"] summary {{ min-height: 2.75rem; }}
  [data-baseweb="tab"] {{ min-height: 2.75rem; }}
}}
/* sin cursor: nada depende del hover y no se quedan efectos pegados tras tocar */
@media (hover: none) {{
  div[class*="st-key-card_"]:hover {{ transform: none; border-color: var(--borde); box-shadow: var(--sombra-suave); }}
  div[class*="st-key-card_"]:hover .card-icono {{ background: var(--acento-suave); color: var(--acento); transform: none; }}
  div[class*="st-key-card_"]:hover .stButton button {{ padding-left: 0; }}
  [data-testid="stFileUploaderDropzone"]:hover {{ transform: none; }}
}}
@media (max-width: 640px) {{
  .block-container {{ padding-left: max(1rem, env(safe-area-inset-left)); padding-right: max(1rem, env(safe-area-inset-right)); }}
  .grupo-t {{ margin-top: 1.6rem; }}
  .herr-cab {{ align-items: flex-start; }}
}}

@media (prefers-reduced-motion: reduce) {{
  *, *::before, *::after {{ transition: none !important; animation: none !important; transform: none !important; }}
}}

@media (max-width: 640px) {{
  .hero .hero-t {{ font-size: 2.1rem; letter-spacing: -1px; }}
  .hero {{ padding: 1.2rem 0 1rem; }}
  .st-key-topbar button {{ padding: .45rem .8rem; font-size: .95rem; }}
  div.st-key-hero_up [data-testid="stFileUploaderDropzone"] {{ padding: 2rem 1rem; }}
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
