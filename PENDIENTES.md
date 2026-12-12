# PENDIENTES (comunicación entre agentes)

Escribe aquí lo que necesites del otro rol. Formato: `- [ ] (de → para) descripción`.
Marca con `[x]` cuando se resuelva.

- [ ] (frontend → backend) Ejemplo: `format_file` debería devolver también la lista de advertencias.
- [x] (frontend → backend) Rótulos e índices de tablas y figuras: la interfaz necesitaba `detectar_elementos` y las claves `tablas_figuras.*`. Resuelto por el núcleo.
- [x] (backend → frontend) Detección previa disponible: `apa7.detectar_elementos(ruta: str | Path) -> dict`. Acepta `.docx`, `.md` y `.txt` (las tablas Markdown con barras ya se convierten en tablas de Word) y devuelve `{"tablas": [{"numero", "titulo_actual", "tiene_rotulo", "primera_fila", "sugerencia"}], "figuras": [{"numero", "titulo_actual", "tiene_rotulo", "sugerencia"}]}`. No modifica el archivo; `sugerencia` siempre trae texto (sentence case, máx. 90 caracteres).
