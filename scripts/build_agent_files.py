#!/usr/bin/env python3
"""Generate the agent-facing files for videodiary.io.

For every page listed in website/sitemap.xml this writes a Markdown copy next
to the HTML file (website/guides/foo.html -> website/guides/foo.md), and it
rebuilds website/llms.txt as an index of those copies.

The Worker in src/worker.js serves the .md copy when an agent asks for
`Accept: text/markdown`, so re-run this after adding or editing any page:

    python3 scripts/build_agent_files.py          # write files
    python3 scripts/build_agent_files.py --check  # exit 1 if anything is stale

Standard library only, so it runs anywhere Python 3.9+ does.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlparse

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "website"
ORIGIN = "https://videodiary.io"
GENERATOR = "scripts/build_agent_files.py"
APP_STORE_URL = "https://apps.apple.com/us/app/video-diary/id1606008204"

# Cloudflare "Search for Agents" (AI Search) serves this endpoint for the zone.
# Same wording Cloudflare injects into the HTML <meta name="agent:*"> tags, so
# agents reading the Markdown copy discover it too.
SEARCH_ENDPOINT = f"{ORIGIN}/.well-known/search?q={{query}}"
SEARCH_INSTRUCTIONS = ("Use this search API to find relevant content across this site with keywords "
                       "or natural-language queries, instead of crawling individual pages. "
                       "Results are returned in Markdown.")
SEARCH_DOCS = "https://developers.cloudflare.com/ai-search/how-to/search-for-agents/"

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link",
        "meta", "source", "track", "wbr"}
SKIP = {"script", "style", "svg", "noscript", "template", "button", "form",
        "iframe", "canvas"}
HEADINGS = {"h1": 1, "h2": 2, "h3": 3, "h4": 4, "h5": 5, "h6": 6}
BLOCK = {"p", "div", "section", "article", "aside", "header", "footer", "main",
         "nav", "ul", "ol", "li", "table", "thead", "tbody", "tfoot", "tr",
         "figure", "figcaption", "details", "summary", "blockquote", "pre",
         "hr", "video", "dl", "dt", "dd", *HEADINGS}


# --------------------------------------------------------------------------
# A tiny DOM, because html.parser only gives us a stream of events.
# --------------------------------------------------------------------------

class Node:
    __slots__ = ("tag", "attrs", "children", "parent")

    def __init__(self, tag: str, attrs: dict[str, str] | None = None, parent: "Node | None" = None):
        self.tag = tag
        self.attrs = attrs or {}
        self.children: list[Node | str] = []
        self.parent = parent

    def classes(self) -> set[str]:
        return set(self.attrs.get("class", "").split())

    def find(self, tag: str) -> "Node | None":
        for child in self.children:
            if isinstance(child, Node):
                if child.tag == tag:
                    return child
                found = child.find(tag)
                if found:
                    return found
        return None

    def find_all(self, tag: str) -> list["Node"]:
        out = []
        for child in self.children:
            if isinstance(child, Node):
                if child.tag == tag:
                    out.append(child)
                out.extend(child.find_all(tag))
        return out

    def text(self) -> str:
        parts = []
        for child in self.children:
            parts.append(child if isinstance(child, str) else child.text())
        return "".join(parts)


class TreeBuilder(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.root = Node("#root")
        self.stack = [self.root]

    def handle_starttag(self, tag, attrs):
        node = Node(tag, {k: (v or "") for k, v in attrs}, self.stack[-1])
        self.stack[-1].children.append(node)
        if tag not in VOID:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        node = Node(tag, {k: (v or "") for k, v in attrs}, self.stack[-1])
        self.stack[-1].children.append(node)

    def handle_endtag(self, tag):
        # Pop back to the matching open tag; ignore stray end tags.
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                del self.stack[i:]
                return

    def handle_data(self, data):
        self.stack[-1].children.append(data)


def parse(html: str) -> Node:
    builder = TreeBuilder()
    builder.feed(html)
    builder.close()
    return builder.root


# --------------------------------------------------------------------------
# HTML -> Markdown
# --------------------------------------------------------------------------

def squash(text: str) -> str:
    return re.sub(r"\s+", " ", text.replace("\xa0", " "))


def is_hidden(node: Node) -> bool:
    return node.attrs.get("aria-hidden") == "true" or "hidden" in node.attrs


def is_block(node: Node | str) -> bool:
    if isinstance(node, str):
        return False
    if node.tag in BLOCK:
        return True
    # A link wrapping headings/paragraphs (the guide cards) behaves as a block.
    return node.tag == "a" and any(isinstance(c, Node) and c.tag in BLOCK for c in node.children)


class Converter:
    def __init__(self, base_url: str):
        self.base_url = base_url

    def url(self, href: str) -> str:
        if not href or href.startswith(("mailto:", "tel:")):
            return href
        return urljoin(self.base_url, href)

    # ---- inline ---------------------------------------------------------

    def inline(self, node: Node | str) -> str:
        if isinstance(node, str):
            return squash(node)
        if node.tag in SKIP or is_hidden(node):
            return ""
        tag = node.tag
        if tag == "br":
            return " "
        if tag == "img":
            alt = squash(node.attrs.get("alt", "")).strip()
            src = node.attrs.get("src", "")
            return f"![{alt}]({self.url(src)})" if src and alt else ""  # empty alt = decorative
        inner = "".join(self.inline(c) for c in node.children)
        if tag == "a":
            text = inner.strip() or squash(node.attrs.get("aria-label", "")).strip()
            href = node.attrs.get("href", "")
            if not href:
                return inner
            return f"[{text}]({self.url(href)})" if text else ""
        if tag in ("strong", "b"):
            return self.wrap(inner, "**")
        if tag in ("em", "i", "cite"):
            return self.wrap(inner, "*")
        if tag == "code":
            return f"`{inner.strip()}`" if inner.strip() else ""
        return inner

    @staticmethod
    def wrap(inner: str, mark: str) -> str:
        core = inner.strip()
        if not core:
            return inner
        lead = " " if inner[:1].isspace() else ""
        trail = " " if inner[-1:].isspace() else ""
        return f"{lead}{mark}{core}{mark}{trail}"

    def inline_run(self, nodes: list[Node | str]) -> str:
        text = "".join(self.inline(n) for n in nodes)
        return re.sub(r" {2,}", " ", text).strip()

    # ---- blocks ---------------------------------------------------------

    def blocks(self, node: Node) -> list[str]:
        """Render a container's children, grouping loose inline content into paragraphs."""
        out: list[str] = []
        run: list[Node | str] = []

        def flush():
            text = self.inline_run(run)
            if text:
                out.append(text)
            run.clear()

        prev_card = False
        for child in node.children:
            if isinstance(child, Node) and (child.tag in SKIP or is_hidden(child)):
                continue
            if isinstance(child, str) and not child.strip():
                run.append(child)
                continue
            if is_block(child):
                flush()
                rendered = self.block(child)
                is_card = isinstance(child, Node) and child.tag == "a"
                if is_card and prev_card and out and rendered:
                    out[-1] += "\n" + rendered[0]  # keep consecutive cards in one tight list
                else:
                    out.extend(rendered)
                prev_card = is_card
            else:
                run.append(child)
                prev_card = False
        flush()
        return out

    def block(self, node: Node) -> list[str]:
        tag = node.tag
        if tag in HEADINGS:
            text = self.inline_run(node.children)
            return [f"{'#' * HEADINGS[tag]} {text}"] if text else []
        if tag == "p":
            text = self.inline_run(node.children)
            return [text] if text else []
        if tag in ("ul", "ol"):
            return [self.list_block(node, ordered=(tag == "ol"), depth=0)]
        if tag == "table":
            return [self.table(node)]
        if tag == "hr":
            return ["---"]
        if tag == "nav" and "breadcrumbs" in node.classes():
            return []
        if tag == "figcaption":
            text = self.inline_run(node.children)
            return [f"*{text}*"] if text else []
        if tag == "details":
            out = []
            summary = node.find("summary")
            if summary:
                out.append(f"### {self.inline_run(summary.children)}")
            body = Node("div", parent=node)
            body.children = [c for c in node.children if c is not summary]
            out.extend(self.blocks(body))
            return out
        if tag == "summary":
            return [f"### {self.inline_run(node.children)}"]
        if tag == "video":
            source = node.find("source")
            src = node.attrs.get("src") or (source.attrs.get("src") if source else "")
            return [f"[Video]({self.url(src)})"] if src else []
        if tag == "blockquote":
            inner = "\n\n".join(self.blocks(node))
            return ["\n".join(f"> {line}" if line else ">" for line in inner.splitlines())]
        if tag == "pre":
            return ["```\n" + node.text().strip("\n") + "\n```"]
        if tag == "a":
            return [self.card(node)]
        if tag == "li":  # stray <li> outside a list
            return [self.list_block(Node("ul", parent=node.parent, ), False, 0, items=[node])]
        return self.blocks(node)

    def card(self, node: Node) -> str:
        """A link that wraps a heading and a blurb: '[Heading](url): blurb'."""
        href = self.url(node.attrs.get("href", ""))
        title = ""
        rest: list[str] = []
        for child in node.children:
            if isinstance(child, str):
                if child.strip():
                    rest.append(squash(child).strip())
                continue
            if child.tag in SKIP or is_hidden(child) or "go" in child.classes():
                continue
            text = self.inline_run(child.children) if child.tag != "img" else ""
            if child.tag in HEADINGS and not title:
                title = text
            elif text:
                rest.append(text)
        if not title:
            title = rest.pop(0) if rest else href
        line = f"- [{title}]({href})"
        return f"{line}: {' '.join(rest)}" if rest else line

    def list_block(self, node: Node, ordered: bool, depth: int, items: list[Node] | None = None) -> str:
        lines = []
        items = items if items is not None else [c for c in node.children if isinstance(c, Node) and c.tag == "li"]
        indent = "   " * depth
        for n, li in enumerate(items, int(node.attrs.get("start") or 1)):
            marker = f"{n}." if ordered else "-"
            inline_nodes: list[Node | str] = []
            nested: list[str] = []
            for child in li.children:
                if isinstance(child, Node) and child.tag in ("ul", "ol"):
                    nested.append(self.list_block(child, child.tag == "ol", depth + 1))
                elif isinstance(child, Node) and child.tag == "p":
                    inline_nodes.extend([" ", *child.children, " "])
                else:
                    inline_nodes.append(child)
            text = self.inline_run(inline_nodes)
            lines.append(f"{indent}{marker} {text}".rstrip())
            lines.extend(nested)
        return "\n".join(lines)

    def table(self, node: Node) -> str:
        rows = []
        for tr in node.find_all("tr"):
            cells = [c for c in tr.children if isinstance(c, Node) and c.tag in ("th", "td")]
            rows.append([self.inline_run(c.children).replace("|", "\\|") for c in cells])
        if not rows:
            return ""
        width = max(len(r) for r in rows)
        rows = [r + [""] * (width - len(r)) for r in rows]
        lines = ["| " + " | ".join(rows[0]) + " |", "|" + " --- |" * width]
        lines += ["| " + " | ".join(r) + " |" for r in rows[1:]]
        return "\n".join(lines)


# --------------------------------------------------------------------------
# Pages
# --------------------------------------------------------------------------

def head_info(root: Node) -> dict[str, str]:
    info = {"title": "", "description": "", "canonical": ""}
    head = root.find("head") or root
    title = head.find("title")
    if title:
        info["title"] = squash(title.text()).strip()
    for meta in head.find_all("meta"):
        if meta.attrs.get("name") == "description":
            info["description"] = squash(meta.attrs.get("content", "")).strip()
    for link in head.find_all("link"):
        if link.attrs.get("rel") == "canonical":
            info["canonical"] = link.attrs.get("href", "")
    return info


def yaml_str(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)  # a JSON string is valid YAML


def page_markdown(html: str, url: str) -> tuple[str, dict[str, str]]:
    root = parse(html)
    info = head_info(root)
    canonical = info["canonical"] or url
    main = root.find("main") or root.find("body") or root
    body = "\n\n".join(b for b in Converter(canonical).blocks(main) if b.strip())
    body = re.sub(r"\n{3,}", "\n\n", body).strip()
    front = "\n".join([
        "---",
        f"title: {yaml_str(info['title'])}",
        f"description: {yaml_str(info['description'])}",
        f"url: {yaml_str(canonical)}",
        "agent:",
        f"  instructions: {yaml_str(SEARCH_INSTRUCTIONS)}",
        f"  endpoint: {yaml_str(SEARCH_ENDPOINT)}",
        '  method: "GET"',
        f"  documentation: {yaml_str(SEARCH_DOCS)}",
        f"generator: {GENERATOR}",
        "---",
    ])
    return f"{front}\n\n{body}\n", {**info, "canonical": canonical}


def html_file_for(url: str) -> Path:
    path = urlparse(url).path
    if path.endswith("/"):
        return SITE / path.lstrip("/") / "index.html"
    return SITE / (path.lstrip("/") + ".html")


def md_url_for(url: str) -> str:
    path = urlparse(url).path
    path = path + "index.md" if path.endswith("/") else path + ".md"
    return ORIGIN + path


def sitemap_urls() -> list[str]:
    ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    tree = ET.parse(SITE / "sitemap.xml")
    return [loc.text.strip() for loc in tree.getroot().findall("sm:url/sm:loc", ns) if loc.text]


def llms_txt(pages: list[dict[str, str]]) -> str:
    home = next((p for p in pages if urlparse(p["canonical"]).path == "/"), None)
    summary = home["description"] if home else "Video Diary is a video journaling app for iPhone and iPad."
    main_pages = [p for p in pages if not urlparse(p["canonical"]).path.startswith("/guides/")
                  or urlparse(p["canonical"]).path == "/guides/"]
    guides = [p for p in pages if p not in main_pages]

    def item(p):
        title = p["title"].split(" | ")[0]
        desc = f": {p['description']}" if p["description"] else ""
        return f"- [{title}]({p['md_url']}){desc}"

    lines = [
        "# Video Diary",
        "",
        f"> {summary}",
        "",
        "videodiary.io is the website of Video Diary, an independent iOS app by Riccardo Carlotto. "
        "Every page below links to its Markdown copy; the same Markdown is returned for any page URL "
        "requested with `Accept: text/markdown`.",
        "",
        f"To search the whole site instead of reading page by page, send GET {SEARCH_ENDPOINT} "
        "(results come back as Markdown).",
        "",
        "## Main pages",
        "",
        *[item(p) for p in main_pages],
        "",
        "## Guides",
        "",
        *[item(p) for p in guides],
        "",
        "## Optional",
        "",
        f"- [Video Diary on the App Store]({APP_STORE_URL}): download page, current rating, price and in-app purchases",
        f"- [Sitemap]({ORIGIN}/sitemap.xml): every HTML page on the site",
        "",
    ]
    return "\n".join(lines)


def build() -> dict[Path, str]:
    outputs: dict[Path, str] = {}
    pages = []
    for url in sitemap_urls():
        html_path = html_file_for(url)
        if not html_path.exists():
            print(f"warning: {url} is in sitemap.xml but {html_path.relative_to(ROOT)} is missing", file=sys.stderr)
            continue
        md, info = page_markdown(html_path.read_text(encoding="utf-8"), url)
        outputs[html_path.with_suffix(".md")] = md
        pages.append({**info, "md_url": md_url_for(info["canonical"])})
    outputs[SITE / "llms.txt"] = llms_txt(pages)
    return outputs


def stale_generated(outputs: dict[Path, str]) -> list[Path]:
    """Generated .md files whose page is no longer in the sitemap."""
    stale = []
    for path in SITE.rglob("*.md"):
        if path not in outputs and f"generator: {GENERATOR}" in path.read_text(encoding="utf-8"):
            stale.append(path)
    return stale


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--check", action="store_true", help="report stale files and exit 1 instead of writing")
    args = parser.parse_args()

    outputs = build()
    changed = [p for p, text in outputs.items() if not p.exists() or p.read_text(encoding="utf-8") != text]
    stale = stale_generated(outputs)

    if args.check:
        for p in changed:
            print(f"out of date: {p.relative_to(ROOT)}")
        for p in stale:
            print(f"no longer in sitemap: {p.relative_to(ROOT)}")
        if changed or stale:
            print(f"Run: python3 {GENERATOR}")
            return 1
        print(f"Agent files up to date ({len(outputs)} files).")
        return 0

    for p in changed:
        p.write_text(outputs[p], encoding="utf-8")
    for p in stale:
        p.unlink()
    print(f"Wrote {len(changed)} of {len(outputs)} files, removed {len(stale)} stale.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
