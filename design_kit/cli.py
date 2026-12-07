"""Command-line entry point for the local Design Kit server."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .scanner import scan_project
from .server import run_server


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="design-kit",
        description="Open HGBits Design Kit and inspect a local website directory.",
    )
    parser.add_argument(
        "directory",
        nargs="?",
        default=".",
        help="site directory to inspect (default: current directory)",
    )
    parser.add_argument("--port", type=int, default=8765, help="local HTTP port (default: 8765)")
    parser.add_argument("--no-browser", action="store_true", help="do not open the browser automatically")
    parser.add_argument(
        "--scan-only",
        action="store_true",
        help="scan the directory, print the JSON inventory and exit without starting the server",
    )
    parser.add_argument(
        "--report",
        metavar="FILE",
        help="write the JSON inventory to FILE before starting the server",
    )
    return parser


def main() -> int:
    args = build_parser().parse_args()
    target = Path(args.directory).expanduser().resolve()

    if not target.exists() or not target.is_dir():
        print(f"design-kit: diretório inexistente ou inválido: {target}", file=sys.stderr)
        return 2
    if not 0 < args.port < 65536:
        print("design-kit: a porta deve estar entre 1 e 65535.", file=sys.stderr)
        return 2

    try:
        scan_report = scan_project(target)
    except (OSError, ValueError) as exc:
        print(f"design-kit: falha ao analisar o diretório: {exc}", file=sys.stderr)
        return 1

    if args.report:
        report_path = Path(args.report).expanduser().resolve()
        try:
            report_path.parent.mkdir(parents=True, exist_ok=True)
            report_path.write_text(
                json.dumps(scan_report, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
        except OSError as exc:
            print(f"design-kit: não foi possível salvar o relatório: {exc}", file=sys.stderr)
            return 1
        print(f"Inventário salvo em: {report_path}")

    if args.scan_only:
        if not args.report:
            print(json.dumps(scan_report, ensure_ascii=False, indent=2))
        return 0

    source_root = Path(__file__).resolve().parent.parent
    if not (source_root / "index.html").is_file():
        print("design-kit: arquivos da interface não encontrados no repositório.", file=sys.stderr)
        return 2

    summary = scan_report["summary"]
    print(f"Projeto mapeado: {target}")
    print(
        "Inventário: "
        f"{summary['file_count']} arquivos, "
        f"{summary['directory_count']} diretórios, "
        f"{summary['ignored_count']} itens ignorados, "
        f"{summary['error_count']} erros."
    )
    if summary["files_by_category"]:
        categories = ", ".join(
            f"{category}: {count}"
            for category, count in summary["files_by_category"].items()
        )
        print(f"Categorias: {categories}")

    url = f"http://127.0.0.1:{args.port}/__design_kit__/launch"
    print(f"Design Kit: {url}")
    print("Servidor disponível apenas nesta máquina. Ctrl+C encerra.")

    try:
        run_server(
            target,
            source_root,
            args.port,
            open_browser=not args.no_browser,
            url=url,
            scan_report=scan_report,
        )
    except OSError as exc:
        print(f"design-kit: não foi possível iniciar o servidor: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nDesign Kit encerrado.")
    return 0
