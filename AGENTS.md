# AGENTS.md — I Love APA (formateador APA 7)

Proyecto en Python que formatea documentos (.docx, .md, .txt) según APA 7 usando `python-docx`.
Idioma de la interfaz, comentarios y mensajes: **español**. Los nombres de funciones pueden estar en inglés.

## Comandos

- Instalar: `pip install -r requirements.txt`
- Pruebas: `python -m pytest -q` (deben pasar todas antes de terminar cualquier tarea)
- Ejecutar: `python -m apa7 ejemplos/ejemplo.md -c perfiles/estudiante.yaml`

## Estructura

- `apa7/config.py`: valores por defecto (`DEFAULTS`), validación y carga de YAML.
- `apa7/convert.py`: convierte .md/.txt a `Document` (acepta front matter YAML y tablas Markdown con barras).
- `apa7/formatter.py`: lógica principal de formato (`format_document`, `format_file`).
- `apa7/rotulos.py`: rótulos APA de tablas y figuras (campos `SEQ` y marcadores).
- `apa7/indices.py`: `detectar_elementos(ruta)` para que la interfaz proponga títulos.
- `apa7/citas.py`: `analizar_citas(ruta)` para comparar citas y referencias (solo lectura).
- `apa7/revision.py`: `revisar_documento(ruta, cfg=None)` con advertencias APA 7 (solo lectura).
- `apa7/cli.py`: argumentos de línea de comandos.
- `perfiles/*.yaml`: perfiles personalizados. `tests/`: pruebas.

## Roles (dos agentes, cada uno en su rama)

| Rol | Herramienta sugerida | Rama | Puede editar | No debe tocar |
|---|---|---|---|---|
| **Backend / núcleo** | OpenCode con DeepSeek | `feature/nucleo` | `apa7/`, `perfiles/`, `tests/` | `app.py`, `interfaz/` |
| **Frontend / interfaz** | Antigravity | `feature/interfaz` | `app.py`, `interfaz/`, `requirements.txt` (solo para añadir la librería de la interfaz) | `apa7/`, `tests/` |

- El frontend **solo** llama a `apa7.formatter.format_file(src, dst, cfg, overrides)`, a `apa7.config.load_config` y a `apa7.detectar_elementos(ruta)` (acepta `.docx`, `.md` y `.txt`; devuelve `{"tablas": [...], "figuras": [...]}` sin modificar el archivo). Si necesita algo que el núcleo no ofrece, lo anota en `PENDIENTES.md` en lugar de modificar `apa7/`.
- El backend no cambia la firma de `format_file` ni `format_document` sin avisar en `PENDIENTES.md`, porque la interfaz depende de ellas.
- Cada agente hace commits solo en su rama. Se une todo con `git merge` al final, y los conflictos los resuelve la persona.
- Si no estás seguro de tu rol, pregunta antes de editar.

## Reglas para trabajar aquí

1. Haz cambios **pequeños**, uno por vez, y ejecuta `python -m pytest -q` después de cada uno.
2. Toda opción nueva se añade en `DEFAULTS` (config.py), se valida en `validate()` y se documenta en `README.md`.
3. Toda regla de formato nueva necesita una prueba en `tests/test_formatter.py`.
4. No pongas valores fijos (fuente, tamaños, sangrías) dentro de `formatter.py`: léelos de `cfg`.
5. No elimines contenido del usuario: solo se cambia formato. Excepciones documentadas: párrafos vacíos
   y el título original cuando se genera portada.
6. El formato de los `.docx` se aplica en tres niveles: estilos (`_setup_styles`), párrafo (`_layout`)
   y runs (`_run_font`). Si algo no cambia en Word, revisa los tres.
7. No agregues dependencias sin pedirlo; solo `python-docx` y `PyYAML`.

## Reglas APA 7 que ya están implementadas

Márgenes 1", fuente según perfil, interlineado doble, sangría 0.5", títulos niveles 1–5,
portada de estudiante y profesional, número de página, resumen, referencias con sangría francesa,
orden alfabético, cita en bloque, tablas, rótulos e índices de tablas y figuras.

## Ideas pendientes (en orden de prioridad)

1. Títulos nivel 4 y 5 en línea con el texto (run-in heading).
2. Convertir títulos a mayúsculas tipo título (Title Case) en inglés y a mayúscula inicial en español.
3. Formato de tablas y figuras APA (número en negrita, título en cursiva, nota debajo).
4. Detectar citas de 40 o más palabras y aplicar formato de cita en bloque.
5. Reporte de advertencias (por ejemplo, referencias sin año o sin DOI).
6. Interfaz sencilla (arrastrar y soltar o web con Streamlit).
