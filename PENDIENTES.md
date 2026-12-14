# PENDIENTES (comunicación entre agentes)

Escribe aquí lo que necesites del otro rol. Formato: `- [ ] (de → para) descripción`.
Marca con `[x]` cuando se resuelva.

- [ ] (frontend → backend) Ejemplo: `format_file` debería devolver también la lista de advertencias.
- [x] (frontend → backend) Rótulos e índices de tablas y figuras: la interfaz necesitaba `detectar_elementos` y las claves `tablas_figuras.*`. Resuelto por el núcleo.
- [x] (backend → frontend) Detección previa disponible: `apa7.detectar_elementos(ruta: str | Path) -> dict`. Acepta `.docx`, `.md` y `.txt` (las tablas Markdown con barras ya se convierten en tablas de Word) y devuelve `{"tablas": [{"numero", "titulo_actual", "tiene_rotulo", "primera_fila", "sugerencia"}], "figuras": [{"numero", "titulo_actual", "tiene_rotulo", "sugerencia"}]}`. No modifica el archivo; `sugerencia` siempre trae texto (sentence case, máx. 90 caracteres).
- [x] (backend → frontend) Análisis de citas disponible: `analizar_citas(ruta: str | Path) -> dict`. Acepta `.docx`, `.md` y `.txt`, no modifica el archivo y devuelve `{"citas": [{"texto", "autor", "anio", "parrafo"}], "referencias": [{"numero", "texto", "autor", "anio"}], "citas_sin_referencia": [{"texto", "autor", "anio", "parrafo"}], "referencias_sin_cita": [{"numero", "texto"}]}`.
- [x] (backend → frontend) Revisión disponible: `revisar_documento(ruta: str | Path, cfg: dict | None = None) -> dict`. Acepta `.docx`, `.md` y `.txt`, no modifica el archivo y devuelve `{"advertencias": [{"id", "gravedad", "categoria", "mensaje", "ubicacion"}], "resumen": {"errores", "avisos", "informativos"}}` ordenado de mayor a menor gravedad. En la CLI: `--revisar` (código de salida 1 si hay errores) y `--json`.
- [x] (backend → frontend) Contrato consolidado de las funciones nuevas:
  - `analizar_citas(ruta: str | Path) -> dict` (detalle en la línea de análisis de citas).
  - `revisar_documento(ruta: str | Path, cfg: dict | None = None) -> dict` (detalle en la línea de revisión).
  - `formatear_referencia(tipo: str, datos: dict, idioma: str = "es") -> dict` → `{"texto": str, "partes": [{"texto": str, "cursiva": bool}], "advertencias": list[str]}`. Tipos: `libro`, `articulo`, `web`, `tesis`, `informe`.
  - `ordenar_referencias(referencias: list[str]) -> list[str]` → orden alfabético APA 7.
  - `buscar_doi(doi: str, obtener=None) -> dict` → datos con `"tipo"` (`"articulo"` o `"libro"`), listos para `formatear_referencia`; `obtener(url) -> dict` permite inyectar la consulta en pruebas.
  - `importar_bibliografia(texto: str, formato: str | None = None) -> list[dict]` → `[{"tipo": str, "datos": dict}]`; `formato` acepta `"bibtex"`, `"bib"`, `"ris"` o `None` (detección automática); las entradas no interpretables añaden `"error": str`.
  - Uso conjunto: `elementos = importar_bibliografia(texto)`; cada `elemento["datos"]` se pasa a `formatear_referencia(elemento["tipo"], elemento["datos"])`; los textos resultantes se ordenan con `ordenar_referencias([...])`. `buscar_doi(doi)` devuelve un diccionario con `"tipo"` y los campos de datos, que se pasa directamente a `formatear_referencia(datos["tipo"], datos)`.
- [x] (backend → frontend) Contrato de validación relajada y advertencias de `formatear_referencia`:
  - Obligatorios por tipo: `libro` → `titulo`; `articulo` → `titulo` y `revista`; `web` → `titulo` y `url` o `doi`; `tesis` → `titulo` e `institucion` (o `organizacion`); `informe` → `titulo`. Autor y año nunca son obligatorios.
  - Sin autor: el título pasa al inicio y se agrega `"Sin autor: el título pasa al inicio."` a `advertencias`. Sin año: se usa «s. f.»/`n.d.` y se agrega `"Sin año: se usó «s. f.»."` (en `web`, `"Sin fecha de publicación: se usó «s. f.»."`).
  - `advertencias` es una lista de avisos en español por datos recomendados ausentes: editorial (libro), volumen/páginas/DOI (artículo), sitio (web), grado (tesis) y organismo o editorial (informe). Queda vacía cuando no falta nada.
  - El texto de la referencia no agrega espacios dobles, puntos dobles ni `[]` vacíos cuando faltan datos opcionales.
