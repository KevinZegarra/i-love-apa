"""Línea de comandos: python -m apa7 archivo.docx --autor "..." """
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

from .config import FUENTES_APA, load_config
from .formatter import format_file
from .revision import revisar_documento

SUPPORTED = (".docx", ".md", ".txt")


def _collect(inputs: list[str]) -> list[Path]:
    files: list[Path] = []
    for item in inputs:
        path = Path(item)
        if path.is_dir():
            files += sorted(
                f for f in path.iterdir()
                if f.suffix.lower() in SUPPORTED
                and not f.stem.endswith("_APA7")
                and not f.name.startswith("~$")
            )
        elif path.is_file():
            files.append(path)
        else:
            print(f"[aviso] No existe: {path}", file=sys.stderr)
    return files


def export_pdf(docx: Path) -> Path | None:
    exe = shutil.which("soffice") or shutil.which("libreoffice")
    if not exe:
        print("[aviso] LibreOffice no está instalado; no se generó el PDF.", file=sys.stderr)
        return None
    subprocess.run([exe, "--headless", "--convert-to", "pdf", "--outdir",
                    str(docx.parent), str(docx)], check=True, capture_output=True)
    return docx.with_suffix(".pdf")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="apa7",
        description="Formatea documentos (.docx, .md, .txt) en APA 7 de forma automática.",
    )
    p.add_argument("entradas", nargs="+", help="archivos o carpetas")
    p.add_argument("-o", "--salida", help="archivo de salida (1 entrada) o carpeta de salida")
    p.add_argument("-c", "--config", help="perfil YAML (ver carpeta perfiles/)")
    p.add_argument("--tipo", choices=["estudiante", "profesional"])
    p.add_argument("--titulo")
    p.add_argument("--autor")
    p.add_argument("--afiliacion")
    p.add_argument("--curso")
    p.add_argument("--docente")
    p.add_argument("--fecha", help='texto libre o "hoy"')
    p.add_argument("--titulo-corto", help="encabezado de página (solo tipo profesional)")
    p.add_argument("--fuente", help=f"una de: {', '.join(FUENTES_APA)} (ajusta el tamaño sola)")
    p.add_argument("--tamano", type=float, help="tamaño de fuente en puntos")
    p.add_argument("--interlineado", type=float)
    p.add_argument("--a4", action="store_true", help="papel A4 en lugar de carta")
    p.add_argument("--justificado", action="store_true")
    p.add_argument("--sin-portada", action="store_true")
    p.add_argument("--sin-ordenar", action="store_true", help="no ordenar referencias")
    p.add_argument("--pdf", action="store_true", help="además exportar PDF (requiere LibreOffice)")
    p.add_argument(
        "--revisar",
        action="store_true",
        help="solo revisar APA 7: muestra advertencias y no formatea ni escribe archivos",
    )
    p.add_argument(
        "--json",
        action="store_true",
        help="con --revisar, imprime el informe en JSON",
    )
    return p


def _overrides(a: argparse.Namespace) -> dict:
    o: dict = {}

    def put(section, key, value):
        if value is not None:
            o.setdefault(section, {})[key] = value

    if a.tipo:
        o["tipo_documento"] = a.tipo
    for key in ("titulo", "autor", "afiliacion", "curso", "docente", "fecha"):
        put("portada", key, getattr(a, key))
    put("encabezado", "titulo_corto", a.titulo_corto)
    if a.fuente:
        put("fuente", "nombre", a.fuente)
        if a.tamano is None and a.fuente in FUENTES_APA:
            put("fuente", "tamano", FUENTES_APA[a.fuente])
    put("fuente", "tamano", a.tamano)
    put("parrafo", "interlineado", a.interlineado)
    if a.a4:
        put("pagina", "tamano", "a4")
    if a.justificado:
        put("parrafo", "justificado", True)
    if a.sin_portada:
        put("portada", "activar", False)
    if a.sin_ordenar:
        put("referencias", "ordenar_alfabeticamente", False)
    return o


def _plural(n: int, singular: str, plural: str) -> str:
    return f"{n} {singular if n == 1 else plural}"


def _imprimir_informe(informe: dict) -> None:
    grupos = (
        ("error", "Errores"),
        ("aviso", "Avisos"),
        ("info", "Información"),
    )
    for gravedad, titulo in grupos:
        items = [a for a in informe["advertencias"] if a["gravedad"] == gravedad]
        if not items:
            continue
        print(f"{titulo}:")
        for advertencia in items:
            print(
                f"  - {advertencia['id']} ({advertencia['ubicacion']}): "
                f"{advertencia['mensaje']}"
            )
    if not informe["advertencias"]:
        print("Sin advertencias.")
    resumen = informe["resumen"]
    print(
        "Resumen: "
        f"{_plural(resumen['errores'], 'error', 'errores')}, "
        f"{_plural(resumen['avisos'], 'aviso', 'avisos')}, "
        f"{_plural(resumen['informativos'], 'informativo', 'informativos')}"
    )


def _revisar(files: list[Path], cfg: dict, *, json_out: bool) -> int:
    informes: list[tuple[Path, dict]] = []
    hubo_error = False
    for src in files:
        try:
            informe = revisar_documento(src, cfg)
        except Exception as exc:  # noqa: BLE001 - mostrar el error y seguir
            hubo_error = True
            print(f"[error] {src.name}: {exc}", file=sys.stderr)
            continue
        informes.append((src, informe))
        if informe["resumen"]["errores"]:
            hubo_error = True
    if json_out:
        if len(informes) == 1:
            print(json.dumps(informes[0][1], ensure_ascii=False, indent=2))
        else:
            print(json.dumps(
                {
                    "archivos": [
                        {"archivo": str(src), **informe}
                        for src, informe in informes
                    ]
                },
                ensure_ascii=False,
                indent=2,
            ))
    else:
        for indice, (src, informe) in enumerate(informes):
            if indice:
                print()
            if len(files) > 1:
                print(f"Archivo: {src}")
            _imprimir_informe(informe)
    return 1 if hubo_error else 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    files = _collect(args.entradas)
    if not files:
        print("No hay archivos para procesar.", file=sys.stderr)
        return 1
    try:
        cfg = load_config(args.config)
    except (ValueError, OSError) as exc:
        print(f"Error de configuración: {exc}", file=sys.stderr)
        return 2
    if args.revisar:
        return _revisar(files, cfg, json_out=args.json)
    overrides = _overrides(args)
    out_arg = Path(args.salida) if args.salida else None
    errors = 0
    for src in files:
        if out_arg and len(files) == 1 and out_arg.suffix.lower() == ".docx":
            dst = out_arg
        else:
            folder = out_arg if out_arg else src.parent
            dst = folder / f"{src.stem}_APA7.docx"
        try:
            stats = format_file(src, dst, cfg, overrides)
        except Exception as exc:  # noqa: BLE001 - mostrar el error y seguir con el resto
            errors += 1
            print(f"[error] {src.name}: {exc}", file=sys.stderr)
            continue
        resumen = ", ".join(f"{k}={v}" for k, v in sorted(stats.items()))
        print(f"[ok] {src.name} -> {dst}\n     {resumen}")
        if args.pdf:
            pdf = export_pdf(dst)
            if pdf:
                print(f"     PDF: {pdf}")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
