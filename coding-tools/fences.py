from __future__ import annotations

import functools
import html
from bisect import bisect_right
from html.parser import HTMLParser

from markdown_it import MarkdownIt
from markdown_it.common.html_blocks import block_names
from markdown_it.parser_inline import ParserInline
from markdown_it.rules_inline import StateInline, backtick


class _LocatedState(StateInline):

    def __init__(self, *args) -> None:
        super().__init__(*args)
        self._starts = [0] + [i + 1 for i, c in enumerate(self.src) if c == "\n"]

    def pushPending(self):
        token = super().pushPending()
        line = bisect_right(self._starts, self.pos) - 1
        token.map = [line - token.content.count("\n"), line + 1]
        return token

    def push(self, *args):
        token = super().push(*args)
        line = bisect_right(self._starts, self.pos) - 1
        token.map = [line, line + 1]
        return token


class _LocatedInline(ParserInline):
    def parse(self, src, md, env, tokens):
        state = _LocatedState(src, md, env, tokens)
        self.tokenize(state)
        for rule in self.ruler2.getRules(""):
            rule(state)
        return state.tokens


def _located_backtick(state, silent):
    start, count = state.pos, len(state.tokens)
    matched = backtick(state, silent)
    if matched and not silent and len(state.tokens) > count:
        token = state.tokens[-1]
        if token.type == "code_inline":
            width = len(token.markup)
            token.meta["source_lines"] = state.src[start + width:state.pos - width].split("\n")
    return matched


_MD = MarkdownIt("commonmark")
_MD.inline = _LocatedInline()
_MD.configure("commonmark", {"html": True}).enable(["table", "strikethrough"])
_MD.inline.ruler.at("backticks", _located_backtick)
_MD.normalizeLink = lambda url: url
_MD.validateLink = lambda url: True


@functools.lru_cache(maxsize=256)
def _tokens(text: str) -> tuple:
    return tuple(_MD.parse(text))


def fence_mask(lines: list[str]) -> list[bool]:
    mask = [False] * len(lines)
    for tok in _tokens("\n".join(lines)):
        if tok.type in ("fence", "code_block") and tok.map:
            for i in range(tok.map[0], min(tok.map[1], len(lines))):
                mask[i] = True
    return mask


def leading_code(text: str, linked: bool = False) -> set[tuple[str, str]]:
    found = set()
    tokens = _tokens(text)
    for i, tok in enumerate(tokens):
        if tok.type == "heading_open":
            kind = "heading"
        elif tok.type in ("th_open", "td_open") and tokens[i - 1].type == "tr_open":
            kind = "row"
        else:
            continue
        children = [c for c in tokens[i + 1].children or []
                    if not (c.type == "text" and not c.content.strip())
                    and not (c.type == "html_inline" and c.content.startswith("<!--"))
                    and not (linked and c.type in ("link_open", "link_close"))]
        if children and children[0].type == "code_inline" and (
                kind == "heading" or len(children) == 1):
            found.add((kind, children[0].content))
    return found


def blocks(lines: list[str]) -> list[list[str]]:
    return [tok.content.removesuffix("\n").split("\n")
            for tok in _tokens("\n".join(lines)) if tok.type == "fence"]


def h2_lines(lines: list[str]) -> dict[int, str]:
    toks = _tokens("\n".join(lines))
    return {tok.map[0]: _title(toks[i + 1])
            for i, tok in enumerate(toks)
            if tok.type == "heading_open" and tok.tag == "h2" and tok.level == 0
            and tok.map}


_WORD_BREAKS = {*block_names, "br"}


class _Words(HTMLParser):

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.words: list[str] = []
        self.hidden = 0

    def handle_starttag(self, tag, attrs) -> None:
        if tag in _WORD_BREAKS:
            self.words.append(" ")
        if tag in ("script", "style"):
            self.hidden += 1

    def handle_endtag(self, tag) -> None:
        if tag in _WORD_BREAKS:
            self.words.append(" ")
        if tag in ("script", "style") and self.hidden:
            self.hidden -= 1

    handle_startendtag = handle_starttag

    def handle_data(self, data) -> None:
        if not self.hidden:
            self.words.append(data)


def _title(inline) -> str:
    parts = []

    def collect(children) -> None:
        for child in children or []:
            if child.type in ("text", "code_inline"):
                parts.append(html.escape(child.content))
            elif child.type in ("softbreak", "hardbreak"):
                parts.append(" ")
            elif child.type == "html_inline":
                parts.append(_empty_comments(child.content))
            elif child.type == "image":
                collect(child.children)
    collect(inline.children)
    words = _Words()
    words.feed("".join(parts))
    words.close()
    return " ".join("".join(words.words).split())


def marker_lines(lines: list[str], marker: str) -> list[int]:
    return [i for i, (line, code) in enumerate(zip(lines, fence_mask(lines)))
            if line.strip() == marker and not code]


class _Visible(HTMLParser):

    HIDDEN = ("script", "style", "code", "pre")
    BREAKS = {*block_names, "br", "img", "code", "pre"}

    def __init__(self, source: str, code=None) -> None:
        super().__init__(convert_charrefs=True)
        self.src = source
        self.starts = [0]
        for line in source.split("\n"):
            self.starts.append(self.starts[-1] + len(line) + 1)
        self.text_from: int | None = None
        self.hidden: list[str] = []
        self.out: dict[int, str] = {}
        self.html_code: dict[int, str] = {}
        self.links: list[tuple[int, str]] = []
        self._code = code or {}
        self.code: list[tuple[int, str, list[str]]] = []

    def _offset(self) -> int:
        line, col = self.getpos()
        return self.starts[line - 1] + col

    def _flush(self, end: int) -> None:
        if self.text_from is None:
            return
        first = self.src.count("\n", 0, self.text_from)
        output = self.html_code if self.hidden else self.out
        for i, raw in enumerate(self.src[self.text_from:end].split("\n")):
            shown = html.unescape(raw).replace("\n", " ").replace("\r", " ")
            if shown:
                output[first + i] = output.get(first + i, "") + shown
        self.text_from = None

    def handle_data(self, data: str) -> None:
        if self.text_from is None and not any(t in ("script", "style") for t in self.hidden):
            self.text_from = self._offset()

    def _boundary(self, *_args) -> None:
        self._flush(self._offset())

    def _separate(self, tag: str) -> None:
        if tag in self.BREAKS:
            line = self.getpos()[0] - 1
            output = self.html_code if self.hidden else self.out
            output[line] = output.get(line, "") + " "

    def handle_starttag(self, tag: str, attrs) -> None:
        self._boundary()
        self._separate(tag)
        if tag in ("a", "img") and not any(t in ("script", "style") for t in self.hidden):
            attribute = "href" if tag == "a" else "src"
            target = next((value for key, value in attrs if key == attribute), None)
            if target is not None:
                self.links.append((self.getpos()[0] - 1, target))
        if tag in self.HIDDEN:
            self.hidden.append(tag)

    def handle_endtag(self, tag: str) -> None:
        self._boundary()
        self._separate(tag)
        if tag in self.hidden:
            i = len(self.hidden) - 1 - self.hidden[::-1].index(tag)
            del self.hidden[i:]

    def handle_comment(self, _data) -> None:
        self._boundary()
        code = self._code.get(self._offset())
        if code is not None and not any(t in ("script", "style") for t in self.hidden):
            self.code.append(code)

    handle_startendtag = handle_starttag
    handle_decl = handle_pi = unknown_decl = _boundary

    def close(self) -> None:
        super().close()
        self._flush(len(self.src))


def _empty_comments(raw: str) -> str:
    return raw.replace("<!--->", "<!---->").replace("<!-->", "<!---->")


def _escape(text: str) -> str:
    return html.escape(text).replace("\n", "&#10;").replace("\r", "&#13;")


@functools.lru_cache(maxsize=256)
def _visible(text: str) -> _Visible:
    parts: list[str] = []
    code = {}
    line = size = 0

    def emit(fragment: str, start: int | None = None) -> int:
        nonlocal line, size
        if start is not None and start > line:
            parts.append("\n" * (start - line))
            size += start - line
            line = start
        offset = size
        parts.append(fragment)
        size += len(fragment)
        line += fragment.count("\n")
        return offset

    for tok in _tokens(text):
        start = tok.map[0] if tok.map else None
        if tok.type == "html_block" and tok.map:
            emit(_empty_comments(tok.content), start)
        elif tok.type in ("fence", "code_block"):
            emit(" ", start)
        elif tok.type == "inline" and tok.map:
            for child in tok.children or []:
                at = tok.map[0] + (child.map[0] if child.map else 0)
                if child.type == "text":
                    emit(_escape(child.content), at)
                elif child.type == "html_inline":
                    emit(_empty_comments(child.content), at)
                elif child.type == "code_inline":
                    offset = emit("<!-- --> ", at)
                    code[offset] = (at, child.content, child.meta["source_lines"])
                elif child.type in ("softbreak", "hardbreak"):
                    emit(" ", at)
                elif child.type == "link_open":
                    emit(f'<a href="{_escape(child.attrs.get("href", ""))}">', at)
                elif child.type == "link_close":
                    emit("</a>", at)
                elif child.type == "image":
                    emit(f'<img src="{_escape(child.attrs.get("src", ""))}">', at)
        elif tok.nesting:
            emit(f"<{'/' if tok.nesting < 0 else ''}{tok.tag}>", start)
        elif tok.type == "hr":
            emit("<hr>", start)
    source = "".join(parts)
    parser = _Visible(source, code)
    parser.feed(source)
    parser.close()
    return parser


def live_text(text: str) -> dict[int, str]:
    return dict(_visible(text).out)


def links(text: str, *, line_range: tuple[int, int] | None = None) -> list[str]:
    return [target for line, target in _visible(text).links
            if line_range is None or line_range[0] <= line < line_range[1]]


def code_spans(text: str, *, line_range: tuple[int, int] | None = None,
               include_html: bool = False) -> list[str]:
    visible = _visible(text)
    found = []
    for line, content, source_lines in visible.code:
        if line_range is None:
            found.append(content)
        else:
            for offset, fragment in enumerate(source_lines):
                if line_range[0] <= line + offset < line_range[1]:
                    found.append(fragment)
    if include_html:
        found.extend(shown for line, shown in visible.html_code.items()
                     if line_range is None or line_range[0] <= line < line_range[1])
    return found
