# I Love APA

**Formateador APA 7 automático** para documentos de Word.

> Herramienta independiente, no afiliada a la American Psychological Association ni a iLovePDF.

Convierte documentos **.docx**, **.md** o **.txt** a formato **APA 7** y deja el resultado en un `.docx`
(opcionalmente también en PDF). Funciona con valores automáticos y es totalmente personalizable
con perfiles YAML o con opciones de línea de comandos.

## Qué aplica automáticamente

| Elemento | Resultado |
|---|---|
| Página | Carta (o A4), márgenes de 1" |
| Fuente | Times New Roman 12 (configurable: Calibri 11, Arial 11, Georgia 11…) |
| Párrafos | Interlineado doble, sin espacio extra, sangría de 0.5" en la primera línea |
| Títulos | Nivel 1 centrado y negrita · 2 izquierda y negrita · 3 negrita cursiva · 4 y 5 en línea con el texto, negrita (el 5 también cursiva) y punto final |
| Portada | Título en negrita + autor, afiliación, curso, docente y fecha (estudiante) |
| Título repetido | Se repite en la primera página del cuerpo, centrado y en negrita |
| Número de página | Arriba a la derecha en todas las páginas; en modo `profesional` lleva además el encabezado corto |
| Resumen | Página propia, sin sangría; "Palabras clave" con sangría |
| Cita en bloque | Estilo "Cita"/"Quote", o detección automática si el párrafo empieza y cierra con comillas: sangría de 0.5 pulgadas, sin cursiva |
| Referencias | Página propia, sangría francesa de 0.5", ordenadas alfabéticamente |
| Tablas | Fuente APA, interlineado sencillo y bordes horizontales (arriba, bajo el encabezado y abajo, sin verticales); las tablas Markdown con barras también se convierten |
| Rótulos de tablas y figuras | "Tabla N" / "Figura N" en negrita y título en cursiva, encima del elemento; numeración con campo `SEQ` y marcador para el índice |
| Índice general | Página propia después de la portada: títulos de nivel 1–3 con sangría por nivel, puntos guía, hipervínculo y número de página (`PAGEREF`); excluye Resumen, Referencias y el propio "Contenido" |
| Índices de tablas y figuras | Página propia, entradas con puntos guía, hipervínculo al rótulo y número de página (`PAGEREF`) |
| Detección para la interfaz | `detectar_elementos()` propone títulos para tablas y figuras sin modificar el documento |
| Listas, figuras, leyendas | Fuente, color e interlineado corregidos |

Detecta los títulos por **estilo de Word** (Título, Título 1–5) y también por texto exacto
para "Resumen", "Abstract", "Referencias", "Bibliografía" y "References".

Si un párrafo empieza con comillas rectas o tipográficas (`"…"` o `“…”`), cierra
antes de una cita final opcional y el texto citado tiene al menos
`cita_en_bloque.min_palabras` palabras (40 por defecto), se convierte en cita en
bloque: se quitan las comillas, se aplica sangría izquierda de 0.5", sin sangría
de primera línea y sin cursiva, y la cita final queda después del punto final.
Si hay comillas en medio del texto, el párrafo no se toca. Se puede desactivar con:

```yaml
cita_en_bloque:
  detectar_automaticamente: false  # true por defecto
  min_palabras: 40
```

## Instalación

Requiere Python 3.10 o superior.

```bash
python -m venv .venv
# Windows:  .venv\Scripts\activate        Linux/Mac:  source .venv/bin/activate
pip install -r requirements.txt
```

## Uso rápido

```bash
# 1) Automático (portada con el título del documento y fecha vacía)
python -m apa7 mi_trabajo.docx

# 2) Con perfil personalizado
python -m apa7 mi_trabajo.docx -c perfiles/estudiante.yaml

# 3) Con datos por línea de comandos
python -m apa7 mi_trabajo.docx --autor "Kevin Zegarra" --afiliacion "UTP" \
    --curso "Ética Profesional" --docente "Mg. Apellido" --fecha hoy

# 4) Desde Markdown con datos en el encabezado (ver ejemplos/ejemplo.md) y PDF
python -m apa7 ejemplos/ejemplo.md -c perfiles/estudiante.yaml --pdf

# 5) Carpeta completa
python -m apa7 mis_trabajos/ -o salida/

# 6) Revisar sin formatear (sale con código 1 si hay errores)
python -m apa7 mi_trabajo.docx --revisar

# 7) Revisar y obtener el informe en JSON
python -m apa7 mi_trabajo.docx --revisar --json
```

La salida se guarda junto al original como `<nombre>_APA7.docx` (o en la carpeta que indiques con `-o`).

### Opciones principales

| Opción | Para qué sirve |
|---|---|
| `-c perfil.yaml` | Carga un perfil (ver `perfiles/`) |
| `--tipo estudiante\|profesional` | Con o sin encabezado corto |
| `--titulo --autor --afiliacion --curso --docente --fecha` | Datos de la portada (`--fecha hoy` pone la fecha actual) |
| `--fuente "Calibri"` | Cambia la fuente y ajusta el tamaño APA correspondiente |
| `--tamano 11`, `--interlineado 1.5` | Ajustes manuales |
| `--a4`, `--justificado` | Papel A4 / texto justificado |
| `--sin-portada`, `--sin-ordenar` | Desactivan portada u orden de referencias |
| `--pdf` | Exporta también PDF (necesita LibreOffice instalado) |
| `--revisar` | Revisa APA 7 y muestra las advertencias; no formatea ni escribe archivos |
| `--json` | Con `--revisar`, imprime el informe en JSON |

Prioridad de configuración: **valores por defecto < perfil YAML < datos del .md < línea de comandos**.

## Personalizar

Copia un archivo de `perfiles/`, edítalo y úsalo con `-c`. Todas las claves disponibles
están en `apa7/config.py` (diccionario `DEFAULTS`). Ejemplos de cosas que puedes cambiar:

```yaml
fuente: {nombre: Arial, tamano: 11}
parrafo: {interlineado: 1.5, justificado: true}
referencias: {ordenar_alfabeticamente: false}
portada: {activar: false}
indice_general:
  activar: true
  titulo: "Contenido"
  niveles: 3
tablas_figuras:
  rotulos: true
  titulos_tablas: {1: "Resultados", 2: "Participantes"}
  titulos_figuras: {1: "Modelo propuesto"}
  autonombrar: true
  indice_tablas: true
  indice_figuras: true
  titulo_indice_tablas: "Índice de tablas"
  titulo_indice_figuras: "Índice de figuras"
```

### Rótulos de tablas y figuras

Cada tabla y figura recibe un rótulo encima, alineado a la izquierda: "Tabla N" o
"Figura N" en negrita y, en la línea siguiente del mismo párrafo, el título en cursiva.
El número es un campo `SEQ` de Word (se renumera solo si mueves tablas o figuras), y el
rótulo lleva un marcador `_apa_tabla_N` / `_apa_figura_N` para enlazarlo desde el índice.

El título se toma en este orden:

1. `titulos_tablas` / `titulos_figuras`, por orden de aparición (las claves pueden ser
   `1` o `"1"`).
2. El título que ya traía el documento ("Tabla 3. Título", "Figura 2: ...", o un párrafo
   con estilo Caption/Leyenda pegado al elemento). Se reformatea, no se duplica.
3. Si `autonombrar` es `true` y no hay título, solo se escribe el número. Con
   `autonombrar: false`, los elementos sin título no reciben rótulo.

`rotulos: false` desactiva por completo los rótulos.

### Índice general (contenido)

Con `indice_general.activar: true` se inserta una tabla de contenido en página propia
después de la portada y antes del Resumen (o del primer título de nivel 1 si no hay
resumen), con este formato:

- Una línea por título de nivel 1 hasta `niveles`, con sangría de 0.5" por nivel
  (nivel 1 sin sangría, nivel 2 con 0.5", nivel 3 con 1").
- Cada título recibe un marcador interno `_apa_seccion_N` y la línea es un hipervínculo
  a ese marcador, con puntos guía y un campo `PAGEREF` para el número de página.
- No se incluyen el Resumen, las Referencias ni el propio título del índice.
- Si no hay títulos que indexar, no se inserta nada. Reformatear el mismo documento no
  duplica el índice.
- Los índices de tablas y figuras se insertan después de este índice.

```yaml
indice_general:
  activar: true          # false por defecto
  titulo: "Contenido"    # encabezado del índice
  niveles: 3             # incluye títulos de nivel 1..niveles
```

### Índices de tablas y figuras

Con `indice_tablas: true` o `indice_figuras: true` se inserta un índice antes del primer
título de nivel 1 que no sea Resumen/Abstract (o al final de la portada si no hay títulos),
en página nueva:

- El encabezado usa el texto de `titulo_indice_tablas` / `titulo_indice_figuras` y se
  formatea como título de nivel 1 (centrado y en negrita).
- Cada línea muestra "Tabla N" (o "Figura N") con el título del rótulo, puntos guía hasta
  el margen derecho y el número de página. El texto es un hipervínculo interno al marcador
  del rótulo y el número es un campo `PAGEREF`, así que se puede hacer clic en Word y en PDF.
- Se activa `w:updateFields` en el documento para que Word actualice los números de página
  al abrir el archivo. Si abres el documento en LibreOffice, actualiza los campos con
  **Herramientas → Actualizar → Actualizar todo**.
- Si no hay tablas (o figuras) con rótulo, ese índice no se inserta. Reformatear el mismo
  documento no duplica los índices.

### Detección de tablas y figuras para la interfaz

La interfaz puede pedir una propuesta de títulos antes de formatear, sin modificar el archivo:

```python
from apa7 import detectar_elementos

datos = detectar_elementos("mi_trabajo.docx")  # también acepta .md y .txt
```

Devuelve dos listas en orden de aparición:

```python
{
    "tablas": [{
        "numero": 1,
        "titulo_actual": "",              # título que ya trae el rótulo, si existe
        "tiene_rotulo": False,            # ¿ya hay un rótulo "Tabla N"/"Figura N"?
        "primera_fila": ["Edad", "Género"],
        "sugerencia": "Datos de edad y género",
    }],
    "figuras": [{
        "numero": 1,
        "titulo_actual": "",
        "tiene_rotulo": False,
        "sugerencia": "Modelo de regresión",
    }],
}
```

Las sugerencias son heurísticas (sin IA) y siempre devuelven texto no vacío, con mayúscula
inicial, el resto en minúscula y 90 caracteres como máximo:

1. El título del rótulo existente, si lo tiene.
2. El párrafo anterior si es corto (máx. 120 caracteres), no es un título y termina en ":"
   o empieza con "A continuación", "La siguiente", "Se presenta" o "En la tabla se observa".
   Se le quitan prefijos como "A continuación se presenta" o "La siguiente tabla muestra" y
   el artículo inicial sobrante ("la", "los", "una"…).
3. Tablas: la primera fila, como "Datos de edad, género y ocupación". Figuras: el texto
   alternativo de la imagen (`wp:docPr descr`) o el párrafo adyacente.
4. "Tabla N" / "Figura N" como último recurso.

### Análisis de citas y referencias

La interfaz puede comparar las citas del texto con la lista de referencias sin
modificar el archivo:

```python
from apa7 import analizar_citas

datos = analizar_citas("mi_trabajo.docx")  # también acepta .md y .txt
```

Devuelve:

```python
{
    "citas": [{"texto": "(García, 2021)", "autor": "García",
               "anio": "2021", "parrafo": 3}],
    "referencias": [{"numero": 1, "texto": "García, A. (2021). Título.",
                     "autor": "García", "anio": "2021"}],
    "citas_sin_referencia": [{"texto": "(López, 2020)", "autor": "López",
                              "anio": "2020", "parrafo": 5}],
    "referencias_sin_cita": [{"numero": 2,
                              "texto": "Ruiz, B. (2018). Otro título."}],
}
```

El cuerpo termina en el título de referencias (Referencias, Bibliografía,
References…). Se reconocen citas entre paréntesis y narrativas, incluidos
"et al.", "s. f."/"n.d." y las letras de año (2020a/2020b); se ignoran
paréntesis que no son citas como "(véase la Figura 1)" o "(n = 30)". La
comparación normaliza tildes, mayúsculas y "&"/"y"/"and", y usa el primer autor
más el año. `parrafo` es el número de párrafo del documento (1 = primero).

### Formatear referencias APA 7

La interfaz puede construir referencias a partir de datos estructurados, sin IA
ni servicios externos (salvo la consulta opcional a Crossref):

```python
from apa7 import formatear_referencia, ordenar_referencias, buscar_doi

referencia = formatear_referencia("articulo", {
    "autores": [{"apellido": "García", "nombres": "Luis Miguel"}],
    "anio": 2021,
    "titulo": "El impacto de la inteligencia artificial",
    "revista": "Revista de Educación",
    "volumen": 12,
    "numero": 3,
    "paginas": "45-60",
    "doi": "10.1234/re.2021.45",
})
# referencia["texto"], referencia["partes"] (con cursivas) y referencia["advertencias"]
```

`formatear_referencia` admite `libro`, `articulo`, `web`, `tesis` e `informe`.
Devuelve el texto completo y una lista de partes con la marca `cursiva`, para
que la interfaz aplique la cursiva sin volver a interpretar el texto. Acepta
uno o varios autores, organización, autor ausente, año ausente (`s. f.`/`n.d.`),
edición, DOI o URL. Cuando hay DOI no se usa la URL y la referencia no termina
en punto tras el DOI o la URL.

Los campos obligatorios son `titulo` para `libro` e `informe`; `titulo` y
`revista` para `articulo`; `titulo` y `url` o `doi` para `web`; y `titulo` e
`institucion` para `tesis`. Autor y año no son obligatorios: sin autor el
título pasa al inicio y sin año se usa «s. f.»/`n.d.`.

El resultado incluye `"advertencias"`, una lista de avisos en español por datos
recomendados que falten (editorial, volumen, páginas, DOI, sitio, fecha, grado,
organismo/editorial, autor o año). Queda vacía cuando la referencia está
completa y el texto no agrega espacios ni puntos dobles por los datos ausentes.

`ordenar_referencias` ordena alfabéticamente una lista de textos, sin tildes y
con "Mc" antes de "Me". `buscar_doi` consulta la API pública de Crossref y
devuelve un diccionario con `tipo` y los datos; acepta `obtener` para inyectar
una respuesta simulada en las pruebas.

### Importar bibliografías BibTeX y RIS

La interfaz puede importar una bibliografía exportada de Zotero, Mendeley u otro
gestor y convertirla en datos listos para `formatear_referencia`:

```python
from apa7 import formatear_referencia, importar_bibliografia

elementos = importar_bibliografia(texto_bibtex)  # detecta BibTeX o RIS
for elemento in elementos:
    if "error" in elemento:
        print(elemento["error"])
        continue
    referencia = formatear_referencia(elemento["tipo"], elemento["datos"])
    print(referencia["texto"])
```

`importar_bibliografia(texto, formato=None)` acepta el contenido como cadena.
`formato` puede ser `"bibtex"`, `"bib"`, `"ris"` o `None` para detectarlo por el
contenido. Admite BibTeX (`@article`, `@book`, `@inproceedings`, `@phdthesis`,
`@mastersthesis`, `@techreport`, `@misc`, `@online`) y RIS (`TY`, `AU`, `PY`/`Y1`,
`TI`/`T1`, `JO`/`JF`/`T2`, `VL`, `IS`, `SP`/`EP`, `PB`, `DO`, `UR`, `ET`).
Los autores pueden venir como `Apellido, Nombre` o `Nombre Apellido`; se
interpretan las llaves de agrupación y los acentos LaTeX básicos (`{\'a}` → á,
`\~n` → ñ). Cada elemento devuelto es `{"tipo": ..., "datos": {...}}`; si una
entrada no se puede interpretar, incluye además `"error"` y no interrumpe el
resto de la importación.

### Revisión de advertencias APA 7

La interfaz puede revisar el documento y mostrar advertencias sin modificarlo:

```python
from apa7 import revisar_documento

datos = revisar_documento("mi_trabajo.docx")  # también acepta .md y .txt
```

Devuelve las advertencias ordenadas (errores, avisos, información) y un resumen:

```python
{
    "advertencias": [{
        "id": "ref_sin_anio",
        "gravedad": "error",        # error | aviso | info
        "categoria": "referencias", # referencias | citas | estructura | redaccion
        "mensaje": "La referencia 2 no tiene año (usa (2021), (s. f.) o (n.d.)).",
        "ubicacion": "Referencia 2",
    }],
    "resumen": {"errores": 1, "avisos": 0, "informativos": 0},
}
```

Reglas incluidas (las de citas usan `analizar_citas`):

| id | Gravedad | Qué detecta |
|---|---|---|
| `ref_sin_anio` | error | Referencia sin año ni `s. f.`/`n.d.` |
| `ref_sin_doi` | info | Artículo (Revista/Journal, `vol. N` o `N(M)`) sin DOI ni enlace |
| `ref_sin_punto_final` | aviso | Referencia que no termina en punto (salvo DOI o URL) |
| `ref_desordenada` | aviso | Lista de referencias fuera del orden alfabético |
| `ref_duplicada` | aviso | Entrada repetida en la lista de referencias |
| `ref_anio_invalido` | aviso | Año futuro o anterior a 1800 |
| `cita_sin_referencia` | error | Cita del texto sin entrada en referencias |
| `ref_sin_cita` | aviso | Referencia que no se cita en el texto |
| `falta_resumen` | info | Documento sin sección de resumen/abstract |
| `falta_referencias` | aviso | Documento sin sección de referencias |
| `resumen_longitud` | aviso | Resumen fuera de `resumen_min_palabras`–`resumen_max_palabras` |
| `titulos_saltados` | aviso | Salto de nivel en los títulos (por ejemplo, 1 → 3) |
| `cita_larga_sin_bloque` | aviso | Cita entre comillas (aunque la cita final quede fuera) con `cita_larga_palabras` o más sin cita en bloque |
| `parrafo_muy_largo` | info | Párrafo con más de `parrafo_max_palabras` palabras |
| `ampersand_en_espanol` | info | `&` dentro de una cita con `idioma: es` |
| `espacios_dobles` | info | Dos o más espacios seguidos en un párrafo |

Desde la línea de comandos, `--revisar` muestra el informe agrupado por
gravedad (errores, avisos, información) sin formatear ni escribir archivos, y
`--json` lo imprime como JSON. Sale con código **1** si hay errores y **0** si no:

```bash
python -m apa7 mi_trabajo.docx --revisar
python -m apa7 mi_trabajo.docx --revisar --json
```

Con varios archivos, el informe en texto añade una línea `Archivo: ...` por cada
uno; con `--json` devuelve `{"archivos": [{"archivo", "advertencias", "resumen"}]}`.

Los umbrales se ajustan en el perfil:

```yaml
revision:
  resumen_min_palabras: 150
  resumen_max_palabras: 250
  parrafo_max_palabras: 350
  cita_larga_palabras: 40
```

## Cómo preparar tu archivo para mejores resultados

1. Usa los **estilos de Word** (Título 1, Título 2…) en vez de poner negrita a mano.
2. Escribe "Resumen" / "Referencias" como título en una línea propia.
3. Las citas largas se detectan solas si empiezan y cierran con comillas; también puedes usar el estilo **Cita**.
4. Una referencia por párrafo; las cursivas del título de la obra se respetan.
5. En Markdown puedes usar tablas con barras (`| Edad | Género |` y la línea `|---|---|`);
   se convierten en tablas de Word.

## Limitaciones conocidas

- No convierte mayúsculas/minúsculas de los títulos ni genera citas o referencias.
- No genera las notas de tabla o figura ("Nota.") ni reformatea el interior de tablas, notas al pie o ecuaciones.
- Los números de página de los índices se calculan en Word/LibreOffice: al abrir el archivo
  puede aparecer un aviso para actualizar campos (o usa **Actualizar todo** en LibreOffice).
- Verifica siempre el resultado final en Word antes de entregarlo.

## Interfaz web (Streamlit)

```bash
pip install -r requirements.txt
streamlit run app.py
```

- **Inicio:** sube tu trabajo directo desde la portada (o prueba con un ejemplo); las herramientas
  están agrupadas en *Dar formato*, *Revisar* y *Crear referencias*, y el resto en «Más herramientas».
  La pantalla de formato muestra solo el cuadro de subida hasta que hay un archivo; luego, vista
  previa a la izquierda, opciones a la derecha y los botones de descarga arriba. La vista previa se
  actualiza sola.
- Once herramientas: ocho de formato (completo, sin portada, estudiante/profesional, Markdown a
  Word, personalizar, exportar a PDF, **pegar texto** sin subir archivo y **varios archivos** a la
  vez con descarga en `.zip`) y dos de análisis que no modifican tu archivo: el
  **Revisor APA** (informe de errores, avisos e información, descargable) y **Citas y
  referencias** (citas sin referencia y referencias sin cita). Además, el **Generador de
  referencias** (a mano, por DOI o importando BibTeX/RIS de Zotero y Mendeley; lista ordenada, con
  cursivas, descargable en Word) y una guía rápida.
- Opciones nuevas al formatear: **índice de contenido general** (1 a 5 niveles) y conversión
  automática de **citas largas** (40 palabras o más) a cita en bloque.
- **Vista previa en vivo** del documento (visor con miniaturas, desplazamiento continuo y zoom): necesita [LibreOffice](https://www.libreoffice.org/)
  instalado. Sin él, la app funciona igual pero sin vista previa ni PDF.
- **Tablas y figuras:** detecta las del documento, propone un nombre para cada una (puedes
  corregirlo o escribirlo tú) y genera los rótulos APA y los índices navegables.
- La app usa un tema claro fijo (`.streamlit/config.toml`).


## Pruebas

```bash
python -m pytest -q
```

## Subir cambios a GitHub (repositorio: KevinZegarra/i-love-apa)

```bash
git add .
git commit -m "Describe tu cambio"
git push
```

## Trabajar el proyecto con IA (OpenCode, Antigravity)

Lee [`INSTRUCCIONES_IA.md`](INSTRUCCIONES_IA.md): contiene los pasos de configuración y los prompts
listos para pegar. Las reglas del proyecto están en [`AGENTS.md`](AGENTS.md).

## Estructura

```
apa7/            código (config, convert, formatter, rotulos, indices, citas, revision, cli)
perfiles/        perfiles YAML (estudiante, profesional, calibri_a4)
ejemplos/        ejemplo.md de prueba
tests/           pruebas con pytest
AGENTS.md        reglas para agentes de IA
INSTRUCCIONES_IA.md   guía para OpenCode / Antigravity
```
