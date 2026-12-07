"""Command-line entry point for the local Design Kit server."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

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

    # In a source checkout, the existing site files live beside this package.
    # In an installed wheel, setuptools places the same files in sys.prefix.
    source_root = Path(__file__).resolve().parent.parent
    if not (source_root / "index.html").is_file():
        source_root = Path(sys.prefix)
    if not (source_root / "index.html").is_file():
        print("design-kit: arquivos da interface não encontrados na instalação.", file=sys.stderr)
        return 2

    url = f"http://127.0.0.1:{args.port}/__design_kit__/launch"
    print(f"Site analisado: {target}")
    print(f"Design Kit: {url}")
    print("Servidor disponível apenas nesta máquina. Ctrl+C encerra.")

    try:
        run_server(target, source_root, args.port, open_browser=not args.no_browser, url=url)
    except OSError as exc:
        print(f"design-kit: não foi possível iniciar o servidor: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nDesign Kit encerrado.")
    return 0
