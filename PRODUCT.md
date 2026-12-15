# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Estudiantes universitarios de habla hispana que entregan trabajos y tesis en Word con prisa antes de una fecha límite, y docentes o asesores que revisan o corrigen trabajos ajenos. Trabajo principal: dejar un documento en APA 7 sin aprender las reglas ni formatear a mano.

## Product Purpose

I Love APA convierte documentos .docx, .md o .txt a formato APA 7 de forma automática y personalizable, y entrega un .docx (y opcionalmente PDF). Incluye herramientas de formato, revisión (Revisor APA, citas contra referencias), generador de referencias (a mano, por DOI, importando BibTeX/RIS) y una vista previa en vivo. Éxito: el usuario sube su trabajo, ve cómo queda y descarga un documento listo para entregar.

## Positioning

Un solo lugar, en español, que formatea el documento completo, lo revisa y genera las referencias, con vista previa en vivo y opciones editables; inspirado en la sencillez de iLovePDF (tarjetas de herramientas) pero con identidad propia.

## Operating Context

Núcleo en Python (python-docx, perfiles YAML) en `apa7/`; interfaz web en Streamlit (`app.py`, `interfaz/`). La vista previa y el PDF usan LibreOffice. Se distribuirá como web pública gratuita, sin cuentas. Se desarrolla en ramas separadas por agentes de IA (núcleo y interfaz), ver `AGENTS.md`.

## Capabilities and Constraints

- Interfaz y mensajes en español.
- Funciona en móvil, no solo en escritorio.
- Accesible: contraste suficiente y manejo por teclado.
- Hosting: aún por decidir (Streamlit Community Cloud con `packages.txt` o Docker); la vista previa requiere LibreOffice en el servidor.

## Brand Commitments

Nombre "I Love APA". Marca independiente: inspirada en iLovePDF pero con identidad propia, con aviso visible de no afiliación a la American Psychological Association ni a iLovePDF.

## Evidence on Hand

Sin testimonios ni métricas de uso. Sí existen perfiles (`perfiles/`), un documento de ejemplo (`ejemplos/ejemplo.md`) y 277 pruebas automáticas. No inventar cifras.

## Product Principles

- Que el usuario vea el resultado antes de descargar.
- Valores APA 7 correctos por defecto; personalizar solo lo necesario.
- Avisar de lo que falta en vez de bloquear.
- Nunca modificar el archivo original del usuario.
- Claridad en español sencillo, sin jerga técnica.

## Accessibility & Inclusion

Contraste suficiente, navegación por teclado y uso cómodo en pantallas pequeñas.
