"""Línea de comandos: python -m apa7 archivo.docx --autor "..." """
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

from .config import FUENTES_APA, load_config
from .formatter import format_file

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
