# I Love APA: guía para continuar el proyecto con OpenCode, Antigravity y modelos gratuitos

El proyecto **ya funciona** sin IA: `python -m apa7 archivo.docx`. Esta guía es para mejorarlo
o ampliarlo con tus herramientas.

## 1. Preparación (una sola vez)

1. Abre una terminal en la carpeta del proyecto.
2. Crea el entorno e instala:
   ```bash
   python -m venv .venv
   .venv\Scripts\activate          # Windows  (Linux/Mac: source .venv/bin/activate)
   pip install -r requirements.txt
   python -m pytest -q             # debe decir: 14 passed
   ```
3. Inicializa git y haz un primer commit, así puedes deshacer cualquier error de la IA:
   ```bash
   git init && git add . && git commit -m "Base APA 7"
   ```

## 1b. Reparto de roles (backend y frontend)

| Rol | Herramienta | Rama | Carpeta |
|---|---|---|---|
| Backend / núcleo | OpenCode + DeepSeek | `feature/nucleo` | `apa7/`, `perfiles/`, `tests/` |
| Frontend / interfaz | Antigravity | `feature/interfaz` | `app.py`, `interfaz/` |

Pasos para empezar:

```bash
git checkout -b feature/nucleo      # lo usa OpenCode
git checkout main
git checkout -b feature/interfaz    # lo usa Antigravity
```

Lo ideal es abrir **dos copias de la carpeta** (por ejemplo `git worktree add ../apa7-interfaz feature/interfaz`)
para que cada agente trabaje en su rama sin cambiar los archivos del otro. Se comunican por `PENDIENTES.md`.
Al terminar, une todo:

```bash
git checkout main
git merge feature/nucleo
git merge feature/interfaz
python -m pytest -q
```

## 2. OpenCode

1. Dentro de la carpeta del proyecto ejecuta `opencode`.
2. Si todavía no configuraste el proveedor del modelo, usa `/connect` y luego `/models`
   para elegir DeepSeek (o el modelo gratuito que tengas disponible).
3. OpenCode lee automáticamente `AGENTS.md`, que ya contiene las reglas, comandos y estructura.
   Si quieres que lo regenere o lo amplíe, usa `/init`.
4. Pega uno de los prompts de la sección 4.

## 3. Antigravity

1. Abre la carpeta del proyecto (**File > Open Folder**).
2. Antigravity usa `AGENTS.md` y/o las reglas del espacio de trabajo. Dejé una copia resumida en
   `.agent/rules/proyecto.md`; si tu versión espera otra ruta, copia ese contenido en el panel
   de **Rules** de la aplicación.
3. Abre el panel del agente y pega uno de los prompts de la sección 4.

> No conozco una herramienta llamada "Herder". Si es otro editor o agente, la regla es la misma:
> pídele que lea `AGENTS.md` al empezar y pégale los prompts de abajo.

## 4. Prompts listos para pegar (uno por vez)

**Prompt de rol para OpenCode (backend), pégalo al iniciar la sesión**
```
Lee AGENTS.md. Tu rol es BACKEND/NÚCLEO: trabajas solo en la rama feature/nucleo y solo
editas apa7/, perfiles/ y tests/. No toques app.py ni interfaz/. No cambies las firmas de
format_file ni format_document sin anotarlo en PENDIENTES.md. Ejecuta python -m pytest -q
y dime el resultado antes de empezar.
```

**Prompt de rol para Antigravity (frontend), pégalo al iniciar la sesión**
```
Lee AGENTS.md y .agent/rules/proyecto.md. Tu rol es FRONTEND/INTERFAZ: trabajas solo en la
rama feature/interfaz y solo editas app.py e interfaz/. No toques apa7/, perfiles/ ni tests/.
Si necesitas algo del núcleo, anótalo en PENDIENTES.md. Usa solo format_file y load_config.
Confirma tu rol y tu rama antes de empezar.
```


Con modelos gratuitos funciona mejor pedir **una cosa pequeña a la vez**, con la prueba incluida.

**Prompt base (siempre al inicio de una sesión nueva)**
```
Lee AGENTS.md y README.md. Luego ejecuta `python -m pytest -q` y dime si todo pasa.
No cambies nada todavía.
```

**Mejora 1 (backend/OpenCode): títulos nivel 4 y 5 en la misma línea que el texto**
```
En apa7/formatter.py los títulos de nivel 4 y 5 salen en un párrafo aparte. APA 7 los pide
en negrita (y cursiva en nivel 5), con punto final y seguidos del texto en la misma línea.
Implementa esto: si después del título hay un párrafo de cuerpo, une el título como primer
run de ese párrafo y elimina el párrafo del título. Agrega una prueba en tests/test_formatter.py.
Ejecuta pytest al terminar y muéstrame el resultado.
```

**Mejora 2 (backend/OpenCode): mayúsculas tipo título**
```
Agrega una opción `titulos.capitalizacion` en config.py con valores "mantener" (por defecto),
"es" (solo la primera palabra en mayúscula) y "en" (Title Case, sin capitalizar artículos ni
preposiciones cortas). Aplícala a los títulos nivel 1 a 5 en formatter.py y documenta la opción
en el README. Agrega pruebas y ejecuta pytest.
```

**Mejora 3 (backend/OpenCode): citas largas automáticas**
```
Detecta párrafos del cuerpo que estén entre comillas y tengan 40 palabras o más y conviértelos
en cita en bloque: sangría de 0.5", sin comillas, sin cursiva, sin sangría de primera línea.
Hazlo configurable en cita_en_bloque.min_palabras (por defecto 40). Agrega prueba y ejecuta pytest.
```

**Mejora 4 (backend/OpenCode): tablas y figuras**
```
Los párrafos que empiezan con "Tabla N" o "Figura N" (con N número) deben quedar así: la
etiqueta en negrita en una línea y el título en la línea siguiente en cursiva, alineados a la
izquierda, sin sangría. Impleméntalo en formatter.py con una prueba y ejecuta pytest.
```

**Mejora 5 (frontend/Antigravity): interfaz sencilla**
```
Estás en la rama feature/interfaz. Crea app.py con Streamlit: subir un .docx o .md, elegir perfil o editar fuente, tamaño y datos
de portada, y descargar el resultado _APA7.docx. Usa format_file de apa7/formatter.py sin
duplicar lógica. Agrega streamlit a requirements.txt y explica cómo ejecutarlo en el README.
```

## 5. Consejos con modelos gratuitos (DeepSeek y similares)

- Una tarea por prompt; si el modelo se pierde, usa `git checkout .` y vuelve a empezar con un prompt más corto.
- Termina siempre el prompt con "ejecuta pytest y muéstrame el resultado". Las pruebas evitan que rompa lo existente.
- Si el contexto se llena, abre una sesión nueva con el **Prompt base**.
- Haz `git commit` después de cada mejora que funcione.
- Prueba a mano con un documento tuyo antes de entregar un trabajo: `python -m apa7 tu_archivo.docx -c perfiles/estudiante.yaml`.
