"""Compact Markdown to HTML renderer. Standard library only.

Supports what the brain files use: ATX headings, paragraphs, bold, italic,
strikethrough, inline code, fenced code, links, autolinks, ordered, unordered
and nested lists, task items, blockquotes, pipe tables, horizontal rules and
hard line breaks. Raw HTML in the source is always escaped, never passed on.

Two hooks make the output aware of the brain:

- ``refs``: a mapping of item id (``Q5``, ``D1``, ``REPO-01``) to an href. Any
  such token in running text becomes a link.
- ``resolve_link``: a callable that turns a relative link target (or a bare
  ``path/file.md`` mention) into an href inside the app, or ``None``.
"""

from __future__ import annotations

import html
import re
from typing import Callable, Mapping, NamedTuple, Optional

FENCE_RE = re.compile(r"^(\s*)(`{3,}|~{3,})\s*([^`]*)$")
HEADING_RE = re.compile(r"^( {0,3})(#{1,6})(?:\s+(.*?))?(?:\s+#+)?\s*$")
HR_RE = re.compile(r"^ {0,3}([-*_])(?:\s*\1){2,}\s*$")
LIST_RE = re.compile(r"^(\s*)([-*+]|\d{1,9}[.)])(\s+|$)(.*)$")
BQ_RE = re.compile(r"^ {0,3}>\s?(.*)$")
TABLE_SEP_RE = re.compile(r"^\s*\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)*\|?\s*$")
CODE_RE = re.compile(r"(?<!`)(`+)(?!`)(.+?)(?<!`)\1(?!`)", re.S)
ESCAPE_RE = re.compile(r"\\([\\`*_{}\[\]()#+\-.!|<>~])")
LINK_RE = re.compile(
    r"(!?)\[((?:[^\[\]]|\[[^\[\]]*\])*)\]"
    r"\(\s*(<[^>]*>|[^\s()]*(?:\([^\s()]*\)[^\s()]*)*)(?:\s+\"([^\"]*)\")?\s*\)"
)
AUTOLINK_RE = re.compile(r"<((?:https?://|mailto:)[^\s<>]+)>")
BARE_URL_RE = re.compile(r"(?<![\w/\x00\"=])(https?://[^\s<>\x00]+)")
TOKEN_RE = re.compile(
    r"(?<![\w/.\-#&;])(?:([A-Z]{1,6}-?\d{1,4})(?![\w-])"
    r"|((?:[\w.\-]+/)*[\w.\-]+\.(?:md|txt))(?![\w/]))"
)
PATH_RE = re.compile(r"^(?:\.{1,2}/)*(?:[\w.\-]+/)*[\w.\-]+\.(?:md|txt)(?:#[\w\-]+)?$")
FM_KEY_RE = re.compile(r"^([A-Za-z][\w -]*?)\s*:\s*(.*)$")
SAFE_SCHEMES = ("http://", "https://", "mailto:")


class Rendered(NamedTuple):
    """Result of a render: the HTML and the table of contents.

    Each toc entry is ``{"level", "text", "slug", "line"}``; ``line`` is the
    zero-based line of the heading in the rendered text.
    """

    html: str
    toc: list[dict]


def normalise(text: str) -> str:
    """Strip a BOM, unify line endings, drop NULs and expand tabs."""
    if text.startswith("\ufeff"):
        text = text[1:]
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\x00", "")
    return text.expandtabs(4)


def split_front_matter(text: str) -> tuple[dict[str, str], str, int]:
    """Split a leading ``---`` block off ``text``.

    Returns ``(meta, body, lines_consumed)``. ``meta`` keeps the order of the
    keys; a line without a key continues the previous value. If there is no
    closed front-matter block the text is returned unchanged.
    """
    text = normalise(text)
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        return {}, text, 0
    for end in range(1, min(len(lines), 80)):
        if lines[end].strip() in ("---", "..."):
            break
    else:
        return {}, text, 0
    meta: dict[str, str] = {}
    last: Optional[str] = None
    for raw in lines[1:end]:
        if not raw.strip():
            continue
        m = FM_KEY_RE.match(raw) if not raw.startswith((" ", "\t")) else None
        if m:
            last = m.group(1).strip().lower()
            meta[last] = m.group(2).strip()
        elif last is not None:
            meta[last] = (meta[last] + " " + raw.strip()).strip()
    return meta, "\n".join(lines[end + 1:]), end + 1


def plain_text(md: str) -> str:
    """Reduce inline Markdown to plain text (for titles, slugs, tooltips)."""
    s = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", md)
    s = re.sub(r"[`*~]|(?<!\w)_|_(?!\w)", "", s)
    return re.sub(r"\s+", " ", s).strip()


def slugify(text: str) -> str:
    """Make a URL-safe slug from heading text."""
    slug = re.sub(r"[^\w]+", "-", plain_text(text).lower()).strip("-")
    return slug or "section"


def _indent(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


def _split_row(line: str) -> list[str]:
    """Split a table row on pipes, honouring ``\\|`` and code spans."""
    s = line.strip()
    cells: list[str] = []
    cur: list[str] = []
    in_code = False
    i = 0
    while i < len(s):
        ch = s[i]
        if ch == "\\" and i + 1 < len(s) and s[i + 1] == "|":
            cur.append("|")
            i += 2
            continue
        if ch == "`":
            in_code = not in_code
        if ch == "|" and not in_code:
            cells.append("".join(cur).strip())
            cur = []
        else:
            cur.append(ch)
        i += 1
    cells.append("".join(cur).strip())
    if s.startswith("|"):
        cells = cells[1:]
    if s.endswith("|") and not s.endswith("\\|") and cells:
        cells = cells[:-1]
    return cells


class Renderer:
    """Markdown renderer. Create one per document; ``render`` may be reused."""

    def __init__(
        self,
        refs: Optional[Mapping[str, str]] = None,
        resolve_link: Optional[Callable[[str], Optional[str]]] = None,
        id_prefix: str = "h-",
    ) -> None:
        self.refs = refs or {}
        self.resolve_link = resolve_link
        self.id_prefix = id_prefix
        self._stash: list[str] = []
        self._slugs: dict[str, int] = {}
        self._toc: list[dict] = []

    # ------------------------------------------------------------ public

    def render(self, text: str) -> Rendered:
        """Render a Markdown document (without front matter) to HTML."""
        self._stash, self._slugs, self._toc = [], {}, []
        out = self._blocks(normalise(text).split("\n"), top=True)
        return Rendered(self._unstash(out), self._toc)

    def render_inline(self, text: str) -> str:
        """Render a single run of inline Markdown, without a wrapping tag."""
        self._stash = []
        return self._unstash(self._inline(normalise(text)))

    # ------------------------------------------------------------ blocks

    def _is_block_start(self, line: str) -> bool:
        return bool(
            FENCE_RE.match(line) or HEADING_RE.match(line) or HR_RE.match(line)
            or BQ_RE.match(line) or LIST_RE.match(line)
        )

    def _blocks(self, lines: list[str], top: bool) -> str:
        out: list[str] = []
        para: list[str] = []
        i, n = 0, len(lines)

        def flush() -> None:
            if para:
                out.append("<p>" + self._inline("\n".join(para)) + "</p>")
                para.clear()

        while i < n:
            line = lines[i]
            if not line.strip():
                flush()
                i += 1
                continue
            m = FENCE_RE.match(line)
            if m:
                flush()
                i = self._fence(lines, i, m, out)
                continue
            m = HEADING_RE.match(line)
            if m:
                flush()
                out.append(self._heading(m, i, top))
                i += 1
                continue
            if HR_RE.match(line):
                flush()
                out.append("<hr>")
                i += 1
                continue
            if BQ_RE.match(line):
                flush()
                buf: list[str] = []
                while i < n:
                    bm = BQ_RE.match(lines[i])
                    if bm:
                        buf.append(bm.group(1))
                    elif (lines[i].strip() and buf and buf[-1].strip()
                          and not self._is_block_start(lines[i])):
                        buf.append(lines[i])
                    else:
                        break
                    i += 1
                out.append("<blockquote>" + self._blocks(buf, False) + "</blockquote>")
                continue
            if ("|" in line and i + 1 < n and "|" in lines[i + 1]
                    and TABLE_SEP_RE.match(lines[i + 1])):
                head = _split_row(line)
                seps = _split_row(lines[i + 1])
                if len(head) == len(seps):
                    flush()
                    i = self._table(lines, i, head, seps, out)
                    continue
            m = LIST_RE.match(line)
            if m:
                ordered = m.group(2)[0].isdigit()
                interrupts = not para or (
                    m.group(4).strip() and (not ordered or m.group(2)[:-1] == "1")
                )
                if interrupts:
                    flush()
                    i = self._list(lines, i, out)
                    continue
            para.append(line.lstrip())
            i += 1
        flush()
        return "\n".join(out)

    def _fence(self, lines: list[str], i: int, m: re.Match, out: list[str]) -> int:
        indent, fence, info = len(m.group(1)), m.group(2), m.group(3).strip()
        close = re.compile(r"^\s*" + re.escape(fence[0]) + "{" + str(len(fence)) + r",}\s*$")
        code: list[str] = []
        i += 1
        while i < len(lines):
            cur = lines[i]
            i += 1
            if close.match(cur):
                break
            code.append(cur[min(indent, _indent(cur)):])
        lang = re.sub(r"[^\w+\-#.]", "", info.split()[0]) if info else ""
        attr = f' class="lang-{html.escape(lang)}"' if lang else ""
        out.append(f"<pre><code{attr}>" + html.escape("\n".join(code), quote=False) + "</code></pre>")
        return i

    def _heading(self, m: re.Match, line_no: int, top: bool) -> str:
        level, text = len(m.group(2)), (m.group(3) or "").strip()
        inner = self._inline(text)
        if not (top and not m.group(1)):
            return f"<h{level}>{inner}</h{level}>"
        slug = slugify(text)
        count = self._slugs.get(slug, 0) + 1
        self._slugs[slug] = count
        if count > 1:
            slug = f"{slug}-{count}"
        self._toc.append({"level": level, "text": plain_text(text), "slug": slug, "line": line_no})
        return f'<h{level} id="{html.escape(self.id_prefix + slug)}">{inner}</h{level}>'

    def _table(self, lines: list[str], i: int, head: list[str], seps: list[str],
               out: list[str]) -> int:
        aligns = []
        for sep in seps:
            left, right = sep.startswith(":"), sep.endswith(":")
            aligns.append("al-c" if left and right else "al-r" if right else "al-l" if left else "")

        def row(cells: list[str], tag: str) -> str:
            cells = (cells + [""] * len(head))[: len(head)]
            tds = []
            for cell, align in zip(cells, aligns):
                cls = f' class="{align}"' if align else ""
                tds.append(f"<{tag}{cls}>{self._inline(cell)}</{tag}>")
            return "<tr>" + "".join(tds) + "</tr>"

        parts = ['<div class="table-wrap"><table><thead>', row(head, "th"), "</thead><tbody>"]
        i += 2
        while i < len(lines) and lines[i].strip() and "|" in lines[i]:
            parts.append(row(_split_row(lines[i]), "td"))
            i += 1
        parts.append("</tbody></table></div>")
        out.append("".join(parts))
        return i

    def _list(self, lines: list[str], i: int, out: list[str]) -> int:
        n = len(lines)
        first = LIST_RE.match(lines[i])
        assert first is not None
        base = len(first.group(1))
        ordered = first.group(2)[0].isdigit()
        start = int(first.group(2)[:-1]) if ordered else 1
        items: list[str] = []
        while i < n:
            m = LIST_RE.match(lines[i])
            if not m or HR_RE.match(lines[i]):
                break
            if len(m.group(1)) < base or len(m.group(1)) > base + 1:
                break
            if m.group(2)[0].isdigit() != ordered:
                break
            gap = len(m.group(3))
            offset = len(m.group(1)) + len(m.group(2)) + (gap if 1 <= gap <= 4 else 1)
            item = [(" " * (gap - 1) if gap > 4 else "") + m.group(4)]
            i += 1
            fence: Optional[re.Pattern] = None
            while i < n:
                cur = lines[i]
                lead = _indent(cur)
                if fence is not None:
                    item.append(cur[min(lead, offset):])
                    if fence.match(cur):
                        fence = None
                    i += 1
                    continue
                if not cur.strip():
                    j = i
                    while j < n and not lines[j].strip():
                        j += 1
                    if j < n and _indent(lines[j]) >= min(offset, base + 2):
                        item.extend([""] * (j - i))
                        i = j
                        continue
                    break
                if lead >= min(offset, base + 2):
                    stripped = cur[min(lead, offset):]
                    fm = FENCE_RE.match(stripped)
                    if fm:
                        fence = re.compile(
                            r"^\s*" + re.escape(fm.group(2)[0]) + "{" + str(len(fm.group(2))) + r",}\s*$")
                    item.append(stripped)
                elif self._is_block_start(cur):
                    break
                else:
                    item.append(cur.strip())  # lazy continuation of a paragraph
                i += 1
            items.append(self._item(item))
            j = i
            while j < n and not lines[j].strip():
                j += 1
            nxt = LIST_RE.match(lines[j]) if j < n else None
            if j > i and nxt and len(nxt.group(1)) in (base, base + 1) \
                    and nxt.group(2)[0].isdigit() == ordered and not HR_RE.match(lines[j]):
                i = j
        tag = "ol" if ordered else "ul"
        attr = f' start="{start}"' if ordered and start != 1 else ""
        out.append(f"<{tag}{attr}>\n" + "\n".join(items) + f"\n</{tag}>")
        return i

    def _item(self, item: list[str]) -> str:
        while item and not item[-1].strip():
            item.pop()
        box = ""
        task = re.match(r"^\[([ xX])\]\s+", item[0]) if item else None
        if task:
            checked = " checked" if task.group(1) != " " else ""
            box = f'<input type="checkbox" disabled{checked}> '
            item[0] = item[0][task.end():]
        inner = self._blocks(item, False)
        tight = not any(not ln.strip() for ln in item)
        if tight and inner.startswith("<p>"):
            inner = inner.replace("<p>", "", 1).replace("</p>", "", 1)
        cls = ' class="task"' if task else ""
        return f"<li{cls}>{box}{inner}</li>"

    # ------------------------------------------------------------ inline

    def _put(self, fragment: str) -> str:
        self._stash.append(fragment)
        return f"\x00{len(self._stash) - 1}\x00"

    def _unstash(self, text: str) -> str:
        pattern = re.compile(r"\x00(\d+)\x00")
        for _ in range(12):
            if "\x00" not in text:
                break
            text = pattern.sub(lambda m: self._stash[int(m.group(1))], text)
        return text.replace("\x00", "")

    def _code(self, m: re.Match) -> str:
        content = m.group(2).replace("\n", " ")
        if len(content) > 2 and content[0] == " " and content[-1] == " " and content.strip():
            content = content[1:-1]
        code = "<code>" + html.escape(content, quote=False) + "</code>"
        if self.resolve_link and PATH_RE.match(content):
            href = self.resolve_link(content)
            if href:
                code = f'<a class="filelink" href="{html.escape(href)}">{code}</a>'
        return self._put(code)

    def _link(self, m: re.Match) -> str:
        image, label_md, url, title = m.group(1), m.group(2), m.group(3), m.group(4)
        url = self._unstash(url.strip("<>").strip())
        url = html.unescape(url)
        label = self._inline(label_md, links=False)
        if image:
            label = "image: " + (label or html.escape(url))
        title_attr = f' title="{html.escape(title)}"' if title else ""
        if url.lower().startswith(SAFE_SCHEMES):
            return self._put(
                f'<a class="ext" href="{html.escape(url)}" target="_blank" '
                f'rel="noopener noreferrer"{title_attr}>{label}</a>')
        href = self.resolve_link(url) if self.resolve_link and ":" not in url.split("#")[0] else None
        if href:
            return self._put(f'<a class="filelink" href="{html.escape(href)}"{title_attr}>{label}</a>')
        return self._put(
            f'<span class="deadlink" title="{html.escape(url)} (not in the brain)">{label}</span>')

    def _bare_url(self, m: re.Match) -> str:
        url = m.group(1)
        tail = ""
        while url and (url[-1] in ".,;:!?'\"" or (url[-1] == ")" and url.count("(") < url.count(")"))):
            tail = url[-1] + tail
            url = url[:-1]
        esc = html.escape(url)
        link = f'<a class="ext" href="{esc}" target="_blank" rel="noopener noreferrer">{esc}</a>'
        return self._put(link) + tail

    def _token(self, m: re.Match) -> str:
        ident, path = m.group(1), m.group(2)
        if ident:
            href = self.refs.get(ident)
            if href:
                return self._put(
                    f'<a class="ref" data-ref="{html.escape(ident)}" href="{html.escape(href)}">'
                    f"{html.escape(ident)}</a>")
            return m.group(0)
        href = self.resolve_link(path) if self.resolve_link else None
        if href:
            return self._put(f'<a class="filelink" href="{html.escape(href)}">{html.escape(path)}</a>')
        return m.group(0)

    def _inline(self, text: str, links: bool = True) -> str:
        """Render inline Markdown. Returns HTML that may still hold stash keys."""
        text = text.replace("\\`", self._put("`"))  # an escaped backtick never opens a code span
        text = CODE_RE.sub(self._code, text)
        text = re.sub(r"\\\n", lambda m: self._put("<br>") + "\n", text)
        text = ESCAPE_RE.sub(lambda m: self._put(html.escape(m.group(1))), text)
        if links:
            text = LINK_RE.sub(self._link, text)
            text = AUTOLINK_RE.sub(
                lambda m: self._put(
                    f'<a class="ext" href="{html.escape(m.group(1))}" target="_blank" '
                    f'rel="noopener noreferrer">{html.escape(m.group(1))}</a>'), text)
            text = BARE_URL_RE.sub(self._bare_url, text)
        text = html.escape(text, quote=False)
        if links:
            text = TOKEN_RE.sub(self._token, text)
        text = re.sub(r"\*\*(?=\S)(.+?)(?<=\S)\*\*", r"<strong>\1</strong>", text, flags=re.S)
        text = re.sub(r"(?<!\w)__(?=\S)(.+?)(?<=\S)__(?!\w)", r"<strong>\1</strong>", text, flags=re.S)
        text = re.sub(r"(?<!\*)\*(?=[^\s*])(.+?)(?<=[^\s*])\*(?!\*)", r"<em>\1</em>", text, flags=re.S)
        text = re.sub(r"(?<!\w)_(?=[^\s_])(.+?)(?<=[^\s_])_(?!\w)", r"<em>\1</em>", text, flags=re.S)
        text = re.sub(r"~~(?=\S)(.+?)(?<=\S)~~", r"<del>\1</del>", text, flags=re.S)
        return re.sub(r" {2,}\n", "<br>\n", text)


def render(text: str, **kwargs) -> Rendered:
    """Convenience wrapper: render ``text`` with a fresh :class:`Renderer`."""
    return Renderer(**kwargs).render(text)
