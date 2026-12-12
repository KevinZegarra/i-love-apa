# PENDIENTES (comunicación entre agentes)

Escribe aquí lo que necesites del otro rol. Formato: `- [ ] (de → para) descripción`.
Marca con `[x]` cuando se resuelva.

- [ ] (frontend → backend) Ejemplo: `format_file` debería devolver también la lista de advertencias.
- [ ] (frontend → backend) Rótulos e índices de tablas y figuras. La interfaz necesita
  `apa7.indices.detectar_elementos(ruta) -> {"tablas": [...], "figuras": [...]}` para listar lo que
  hay en el documento y dejar que el usuario ponga o corrija los nombres, y las claves nuevas de
  configuración `tablas_figuras.*` (ver el prompt de OpenCode para el detalle del contrato).
