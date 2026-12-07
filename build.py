#!/usr/bin/env python3
"""Build estático do HGBits Design Kit.

O conversor Markdown acompanha o subconjunto auditável usado por
HGBits/hgbits.github.io (build.py: inline_md, render_paragraph e
markdown_to_html), mantendo a sintaxe e a estrutura HTML das páginas.
"""
from pathlib import Path
import html
import re
import shutil

ROOT = Path(__file__).parent
OUT = ROOT / "_site"
IMG_INLINE_RE = re.compile(r'!\[([^\]]*)\]\(([^)\s]+)(?:\s+"([^"]*)")?\)')
IMG_BLOCK_RE = re.compile(r'^!\[([^\]]*)\]\(([^)\s]+)(?:\s+"([^"]*)")?\)\s*$')
TABLE_SEP_RE = re.compile(r'^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$')

def inline_md(text, root=""):
    text = html.escape(text, quote=False)
    def render_image(match):
        alt, src, title = match.group(1), match.group(2), match.group(3)
        return f'<img src="{html.escape(root + src, quote=True)}" alt="{html.escape(alt, quote=True)}" loading="lazy">'
    text = IMG_INLINE_RE.sub(render_image, text)
    text = re.sub(chr(96) + r'([^' + chr(96) + r']+)' + chr(96), r'<code>\1</code>', text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", text)
    def render_link(match):
        label, href = match.group(1), match.group(2)
        return f'<a href="{href.replace(chr(34), "&quot;")}">{label}</a>'
    return re.sub(r"\[([^\]]+)\]\(([^)]+)\)", render_link, text)

def render_paragraph(lines, root="", hard_breaks=False):
    chunks, current = [], []
    for n, raw in enumerate(lines):
        last = n == len(lines) - 1
        explicit = not last and raw.endswith(("  ", chr(92)))
        current.append(raw.rstrip().rstrip(chr(92)).rstrip() if explicit else raw.rstrip())
        if not last and (hard_breaks or explicit):
            chunks.append(current)
            current = []
    chunks.append(current)
    return "<br>\n".join(inline_md(" ".join(chunk), root) for chunk in chunks)

def markdown_to_html(md, root="", hard_breaks=False):
    lines = md.strip("\n").split("\n")
    out, i, in_list, task_index = [], 0, False, 0
    fence = chr(96) * 3
    while i < len(lines):
        line = lines[i]
        if line.strip().startswith(fence):
            code_lines = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith(fence):
                code_lines.append(lines[i])
                i += 1
            i += 1
            out.append("<pre><code>" + html.escape("\n".join(code_lines)) + "</code></pre>")
            continue
        image = IMG_BLOCK_RE.match(line.strip())
        if image:
            alt, src, caption = image.groups()
            out.append(f'<figure><img src="{html.escape(root + src, quote=True)}" alt="{html.escape(alt or "", quote=True)}" loading="lazy">')
            if caption:
                out.append(f"<figcaption>{inline_md(caption, root)}</figcaption>")
            out.append("</figure>")
            i += 1
            continue
        if "|" in line and i + 1 < len(lines) and TABLE_SEP_RE.match(lines[i + 1]):
            headers = [c.strip() for c in line.strip().strip("|").split("|")]
            aligns = [c.strip() for c in lines[i + 1].strip().strip("|").split("|")]
            i += 2
            rows = []
            while i < len(lines) and lines[i].strip() and "|" in lines[i]:
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            def cell(tag, value, alignment):
                left, right = alignment.startswith(":"), alignment.endswith(":")
                align = "center" if left and right else "right" if right else "left" if left else ""
                style = f' style="text-align:{align}"' if align else ""
                return f"<{tag}{style}>{inline_md(value, root)}</{tag}>"
            out.append("<div class=\"table-wrap\"><table><thead><tr>" + "".join(cell("th", v, aligns[n] if n < len(aligns) else "") for n,v in enumerate(headers)) + "</tr></thead><tbody>")
            for row in rows:
                out.append("<tr>" + "".join(cell("td", v, aligns[n] if n < len(aligns) else "") for n,v in enumerate(row)) + "</tr>")
            out.append("</tbody></table></div>")
            continue
        if line.startswith("# "):
            out.append(f'<h2 class="body-title">{inline_md(line[2:], root)}</h2>')
            i += 1
            continue
        if line.startswith("## "):
            out.append(f"<h2>{inline_md(line[3:], root)}</h2>")
            i += 1
            continue
        if line.startswith("### "):
            out.append(f"<h3>{inline_md(line[4:], root)}</h3>")
            i += 1
            continue
        if line.startswith("> "):
            quote_lines = []
            while i < len(lines) and lines[i].startswith("> "):
                quote_lines.append(lines[i][2:])
                i += 1
            out.append(f"<blockquote><p>{inline_md(' '.join(quote_lines), root)}</p></blockquote>")
            continue
        if line.startswith("- "):
            if not in_list:
                out.append("<ul>")
                in_list = True
            task = re.match(r"^- \[([ xX])\]\s+(.*)$", line)
            if task:
                checked = task.group(1).lower() == "x"
                checked_attr = " checked" if checked else ""
                task_id = str(task_index)
                task_index += 1
                out.append(f'<li class="task-item"><label class="task-label"><input class="task-checkbox" type="checkbox" data-task-checkbox data-task-id="{task_id}"{checked_attr}><span>{inline_md(task.group(2), root)}</span></label></li>')
            else:
                out.append(f"<li>{inline_md(line[2:], root)}</li>")
            i += 1
            continue
        elif in_list:
            out.append("</ul>")
            in_list = False
        if not line.strip():
            i += 1
            continue
        paragraph = [line]
        i += 1
        while i < len(lines) and lines[i].strip() and not lines[i].startswith(("# ", "## ", "### ", "> ", "- ", fence)):
            paragraph.append(lines[i])
            i += 1
        out.append(f"<p>{render_paragraph(paragraph, root, hard_breaks)}</p>")
    if in_list:
        out.append("</ul>")
    return "\n".join(out)

def parse_frontmatter(source):
    match = re.match(r"^---\s*\n(.*?)\n---\s*\n(.*)$", source, re.DOTALL)
    if not match:
        return {}, source
    metadata = {}
    for line in match.group(1).splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            metadata[key.strip()] = value.strip().strip('"').strip("'")
    return metadata, match.group(2)

def main():
    OUT.mkdir(exist_ok=True)
    shutil.copytree(ROOT / "assets", OUT / "assets", dirs_exist_ok=True)
    index_path = ROOT / "index.html"
    index_html = index_path.read_text(encoding="utf-8")
    (OUT / "index.html").write_text(index_html, encoding="utf-8")
    components_path = ROOT / "componentes.html"
    (OUT / "componentes.html").write_text(components_path.read_text(encoding="utf-8"), encoding="utf-8")
    styles = re.search(r"<style>(.*?)</style>", index_html, re.DOTALL).group(1)
    pages_dir = ROOT / "pages"
    for markdown_file in sorted(pages_dir.glob("*.md")):
        metadata, body = parse_frontmatter(markdown_file.read_text(encoding="utf-8"))
        title = html.escape(metadata.get("title", markdown_file.stem.replace("-", " ").title()))
        description = html.escape(metadata.get("description", title))
        content = markdown_to_html(body)
        slug = markdown_file.stem
        page = f'''<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="dark"><meta name="description" content="{description}">
<title>{title} · HGBits Design Kit</title><style>{styles}
.about-wrap{{max-width:900px;margin:54px auto;padding:0 28px 70px}}
.about-panel{{background:var(--surface);border:1px solid #343b4d;border-radius:18px;padding:clamp(24px,5vw,54px);box-shadow:0 18px 55px #0005}}
.about-panel h1{{font-size:clamp(2rem,5vw,3.5rem);margin:0 0 28px;color:var(--text)}}
.about-panel h2{{margin:34px 0 12px;color:#ffd600;font-size:1.35rem}}
.about-panel h3{{margin:24px 0 9px;color:var(--text)}}
.about-panel p,.about-panel li{{color:var(--muted);line-height:1.8}}
.about-panel a{{color:#00a8ff}}.about-panel pre{{overflow:auto;background:#080b12;padding:16px;border-radius:10px}}
.about-panel code{{color:#ffd600}}.about-panel blockquote{{border-left:3px solid #00a8ff;padding-left:16px}}
.about-panel table{{border-collapse:collapse;width:100%}}.about-panel th,.about-panel td{{border:1px solid #343b4d;padding:9px;text-align:left}}
.about-nav{{display:flex;justify-content:space-between;align-items:center;max-width:900px;margin:0 auto;padding:24px 28px}}
.about-nav a{{color:#ffd600;text-decoration:none;font-weight:700}}
.about-footer{{border-top:1px solid #343b4d;padding:22px 28px;color:var(--muted);text-align:center;font-size:.8rem}}
</style></head><body>
<header class="about-nav"><a href="index.html">HGBits <span style="color:#ffd600">DESIGN KIT</span></a><a href="index.html">← Início</a></header>
<main class="about-wrap"><article class="about-panel"><h1>{title}</h1>{content}</article></main>
<footer class="about-footer">HGBits Design Kit · Feito com 💛 por HGBits</footer>
</body></html>'''
        (OUT / f"{slug}.html").write_text(page, encoding="utf-8")

if __name__ == "__main__":
    main()
