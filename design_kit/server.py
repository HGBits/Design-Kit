"""Loopback-only HTTP server for the UI and the selected local site."""
from __future__ import annotations

import json
import re
import secrets
import threading
import webbrowser
from html.parser import HTMLParser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit


class SiteAssets(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.styles: list[str] = []
        self.links: list[str] = []
        self.in_style = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = dict(attrs)
        if tag.lower() == "style":
            self.in_style = True
        if tag.lower() == "link":
            rel = (attrs_dict.get("rel") or "").lower().split()
            href = attrs_dict.get("href")
            if "stylesheet" in rel and href:
                self.links.append(href)

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "style":
            self.in_style = False

    def handle_data(self, data: str) -> None:
        if self.in_style:
            self.styles.append(data)


def _inside(root: Path, candidate: Path) -> Path | None:
    try:
        resolved = candidate.resolve()
        resolved.relative_to(root.resolve())
        return resolved
    except (OSError, ValueError):
        return None


def _local_css_path(site_root: Path, html_dir: Path, href: str) -> Path | None:
    parsed = urlsplit(href.strip())
    if parsed.scheme or parsed.netloc or not parsed.path:
        return None
    candidate = site_root / unquote(parsed.path).lstrip("/") if parsed.path.startswith("/") else html_dir / unquote(parsed.path)
    return _inside(site_root, candidate)


def _rewrite_css_urls(css: str, css_file: Path, site_root: Path, target_prefix: str) -> str:
    def replace(match: re.Match[str]) -> str:
        raw = match.group(2).strip().strip("\\\"'")
        if not raw or raw.startswith(("#", "data:", "http:", "https:", "blob:", "var(")):
            return match.group(0)
        parsed = urlsplit(raw)
        if parsed.scheme or parsed.netloc or not parsed.path:
            return match.group(0)
        candidate = site_root / unquote(parsed.path).lstrip("/") if parsed.path.startswith("/") else css_file.parent / unquote(parsed.path)
        resolved = _inside(site_root, candidate)
        if resolved is None:
            return match.group(0)
        relative = resolved.relative_to(site_root).as_posix()
        suffix = ("?" + parsed.query if parsed.query else "") + ("#" + parsed.fragment if parsed.fragment else "")
        return "url('" + target_prefix + relative + suffix + "')"

    return re.sub(r"url\(\s*(['\"]?)(.*?)\1\s*\)", replace, css, flags=re.IGNORECASE)


def _rewrite_root_paths(html: str) -> str:
    return re.sub(
        r'(?i)(\b(?:src|href|poster|action)\s*=\s*["\'])/(?!/|__target__/|__design_kit__/)',
        r'\1/__target__/',
        html,
    )


def _read_project(site_root: Path, server_origin: str) -> dict[str, str]:
    html_files = sorted(site_root.rglob("*.html"))
    preferred = site_root / "index.html"
    html_file = preferred if preferred.is_file() else (html_files[0] if html_files else None)
    if html_file is None:
        raise FileNotFoundError("Nenhum arquivo .html foi encontrado no diretório.")

    html_file = _inside(site_root, html_file)
    if html_file is None or not html_file.is_file():
        raise FileNotFoundError("O HTML principal não pôde ser lido com segurança.")

    html = html_file.read_text(encoding="utf-8", errors="replace")
    parser = SiteAssets()
    parser.feed(html)
    target_prefix = server_origin + "/__target__/"
    css_parts = [_rewrite_css_urls(style, html_file, site_root, target_prefix) for style in parser.styles]

    for href in parser.links:
        css_file = _local_css_path(site_root, html_file.parent, href)
        if css_file is None or not css_file.is_file():
            continue
        content = css_file.read_text(encoding="utf-8", errors="replace")
        css_parts.append(_rewrite_css_urls(content, css_file, site_root, target_prefix))

    html_parent = html_file.parent.relative_to(site_root).as_posix()
    base_url = target_prefix + ("" if html_parent == "." else html_parent.strip("/") + "/")
    return {
        "html": _rewrite_root_paths(html),
        "css": "\n".join(css_parts),
        "name": html_file.relative_to(site_root).as_posix(),
        "baseUrl": base_url,
    }


def run_server(
    site_root: Path,
    app_root: Path,
    port: int,
    *,
    open_browser: bool,
    url: str,
    scan_report: dict,
) -> None:
    site_root = site_root.resolve()
    app_root = app_root.resolve()
    token = secrets.token_urlsafe(24)
    server_origin = f"http://127.0.0.1:{port}"

    class Handler(SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(app_root), **kwargs)

        def log_message(self, fmt: str, *args) -> None:
            return

        def translate_path(self, path: str) -> str:
            decoded = unquote(urlsplit(path).path)
            if decoded.startswith("/__target__/"):
                relative = decoded[len("/__target__/"):]
                candidate = _inside(site_root, site_root / relative)
                return str(candidate) if candidate else str(site_root / "__blocked__")
            if decoded == "/__target__":
                return str(site_root)
            relative = decoded.lstrip("/") or "index.html"
            candidate = _inside(app_root, app_root / relative)
            return str(candidate) if candidate else str(app_root / "__blocked__")

        def _send_json(self, payload: dict, status: int = 200) -> None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _authorized(self, parsed) -> bool:
            supplied = parse_qs(parsed.query).get("token", [""])[0]
            return secrets.compare_digest(supplied, token)

        def do_GET(self) -> None:
            parsed = urlsplit(self.path)
            if parsed.path in (
                "/__design_kit__/api/project",
                "/__design_kit__/api/scan",
            ):
                if not self._authorized(parsed):
                    self.send_error(404)
                    return
                if parsed.path == "/__design_kit__/api/scan":
                    self._send_json(scan_report)
                    return
                try:
                    self._send_json(_read_project(site_root, server_origin))
                except (OSError, ValueError) as exc:
                    self._send_json({"error": str(exc)}, 422)
                return
            if parsed.path == "/__design_kit__/launch":
                page = f"""<!doctype html><html lang="pt-BR"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Abrindo HGBits Design Kit</title>
<body style="font:16px system-ui;background:#080808;color:#f5f6fa;padding:3rem">
<p id="message">Lendo o site local…</p>
<script>
(async()=>{{
 const message=document.getElementById('message');
 try{{
  const response=await fetch('/__design_kit__/api/project?token={token}',{{cache:'no-store'}});
  const project=await response.json();
  if(!response.ok) throw new Error(project.error||'Falha ao ler o projeto.');
  localStorage.setItem('designKitSource',JSON.stringify({{...project,version:1,report:null,edited:{{}}}}));
  location.replace('/index.html');
 }}catch(error){{message.textContent='Não foi possível importar o diretório: '+error.message;}}
}})();
</script></body></html>""".encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(page)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(page)
                return
            super().do_GET()

    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.daemon_threads = True
    if open_browser:
        threading.Timer(0.35, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever(poll_interval=0.25)
    finally:
        server.server_close()
