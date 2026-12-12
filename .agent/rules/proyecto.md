# Reglas del proyecto (Antigravity) — rol: FRONTEND / INTERFAZ

Lee primero `AGENTS.md` en la raíz: contiene la estructura, los comandos y las reglas de este proyecto.

## Tu rol
- Trabajas en la rama `feature/interfaz` (`git checkout -b feature/interfaz`).
- Solo editas `app.py`, la carpeta `interfaz/` y, si hace falta, añades la librería de la interfaz a `requirements.txt`.
- **No edites** `apa7/`, `perfiles/` ni `tests/`: eso es del agente de backend (OpenCode).
- Usa únicamente `apa7.formatter.format_file(src, dst, cfg, overrides)` y `apa7.config.load_config`.
  Si necesitas una función nueva del núcleo, escríbela en `PENDIENTES.md` y sigue con otra cosa.

## General
- Responde y comenta el código en español.
- Cambios pequeños; antes de terminar ejecuta `python -m pytest -q` (no debe romperse nada) y prueba la interfaz con `ejemplos/ejemplo.md`.
- Haz commit en tu rama después de cada mejora que funcione.
