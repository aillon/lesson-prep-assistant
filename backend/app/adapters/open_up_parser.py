"""Turns Open Up Resources student-page HTML into clean curriculum sections.

Pure functions, no network and no files, so they are tested against saved fixture pages.
"""

import re
from dataclasses import dataclass
from urllib.parse import urljoin

from bs4 import BeautifulSoup, Comment, NavigableString, Tag

from app.domain.lesson import Section

# Pre-Unit, Mid-Unit and End-of-Unit Assessments are not CC licensed (D27).
_ASSESSMENT_PATTERN = re.compile(
    r"assessment|(pre|mid)[-_ ]unit|end[-_ ]of[-_ ]unit", re.IGNORECASE
)

_BLOCK_TAGS = {
    "p", "div", "ul", "ol", "li", "section", "figure", "table",
    "dl", "dt", "dd", "h1", "h2", "h3", "h4", "h5", "h6",
}  # fmt: skip
_SKIPPED_TAGS = {"script", "style", "meta", "svg"}
_INDENT = "\ue000"  # one nesting level; survives whitespace tidying, then becomes 3 spaces
_BARE_MARKER = re.compile(rf"{_INDENT}*(\d+\.|[a-z]\.|-)")

# Math is shown as an SVG whose <title> holds the LaTeX source. These make it readable as text.
_LATEX_REPLACEMENTS = [
    (re.compile(r"\\underline\{\\hspace\{[^}]*\}\}"), "____"),
    (re.compile(r"\\boldcdot"), "·"),
    (re.compile(r"\\!"), ""),
]


@dataclass(frozen=True)
class UnitTile:
    """One tile of the unit index page, before we decide whether to load it."""

    label: str  # for example "Lesson 3"
    title: str
    url: str


def is_excluded_assessment(title: str, url: str) -> bool:
    return bool(_ASSESSMENT_PATTERN.search(title) or _ASSESSMENT_PATTERN.search(url))


def parse_unit_index(html: str, index_url: str) -> list[UnitTile]:
    soup = BeautifulSoup(html, "html.parser")
    tiles = []
    for item in soup.select("li.c-nav-tiles__tile"):
        link = item.select_one("a[href]")
        if link is None:
            continue
        label = item.select_one(".c-nav-tiles__hedprefix")
        title = item.select_one("a.c-nav-tiles__lesson-title-students")
        tiles.append(
            UnitTile(
                label=_text(label) if label else "",
                title=_text(title) if title else _text(item),
                url=urljoin(index_url, str(link["href"])),
            )
        )
    return tiles


def parse_lesson(html: str) -> list[Section]:
    soup = BeautifulSoup(html, "html.parser")
    sections: list[Section] = []
    sections.extend(_learning_targets(soup))
    sections.extend(_activities(soup))
    sections.extend(_lesson_summary(soup))
    sections.extend(_glossary(soup))
    sections.extend(_practice_problems(soup))
    return sections


def _learning_targets(soup: BeautifulSoup) -> list[Section]:
    parts = []
    tagline = soup.select_one("div.hed-tagline")
    if tagline:
        parts.append(_text(tagline))
    targets = soup.select('ul[id$="-learning_targets"] > li')
    if targets:
        parts.append("Learning targets:\n" + "\n".join(f"- {_text(target)}" for target in targets))
    if not parts:
        return []
    return [
        Section(
            "learning-targets",
            "Learning targets",
            "learning-targets",
            "\n\n".join(parts),
        )
    ]


def _activities(soup: BeautifulSoup) -> list[Section]:
    sections = []
    for activity in soup.select('section[typeof~="oer:Activity"]'):
        numeral = activity.select_one(".hed-beta_index__numeral")
        title = activity.select_one(".hed-beta_index__hed")
        task = activity.select_one("div.c-activity")
        if numeral is None or title is None or task is None:
            continue
        number = _text(numeral)
        sections.append(
            Section(
                kind="activity",
                name=f"Activity {number}: {_text(title)}",
                slug=f"activity-{number}",
                text=_text(task),
            )
        )
        extension = activity.select_one('section[id$="-extension"]')
        if extension:
            _drop_heading(extension)
            sections.append(
                Section(
                    kind="ready-for-more",
                    name=f"Are you ready for more? (Activity {number})",
                    slug=f"ready-for-more-{number}",
                    text=_text(extension),
                )
            )
    return sections


def _lesson_summary(soup: BeautifulSoup) -> list[Section]:
    summary = soup.select_one('section[id$="-student_lesson_summary"]')
    if summary is None:
        return []
    _drop_heading(summary)
    return [Section("lesson-summary", "Lesson summary", "lesson-summary", _text(summary))]


def _glossary(soup: BeautifulSoup) -> list[Section]:
    entries = []
    for group in soup.select('section[id$="-glossary_terms"] div.c-unit-glossary__group'):
        term = group.select_one("dt")
        definition = group.select_one("dd")
        if term and definition:
            entries.append(f"{_text(term)}: {' '.join(_text(definition).split())}")
    if not entries:
        return []
    return [Section("glossary", "Glossary terms", "glossary", "\n".join(entries))]


def _practice_problems(soup: BeautifulSoup) -> list[Section]:
    problems = soup.select('section[id$="-practice_problems"] li.c-problem')
    if not problems:
        return []
    text = "\n\n".join(
        f"Problem {number}:\n{_text(problem)}" for number, problem in enumerate(problems, 1)
    )
    return [Section("practice-problems", "Practice problems", "practice-problems", text)]


def _drop_heading(section: Tag) -> None:
    heading = section.find(["h2", "h3"])
    if heading:
        heading.decompose()


def _text(node: Tag) -> str:
    """Readable text of an element's content: one line per block, numbered lists, tables as rows."""
    parts: list[str] = []
    for child in node.children:
        _collect_text(child, parts)
    lines: list[str] = []
    for raw_line in "".join(parts).split("\n"):
        line = " ".join(raw_line.split())
        if not line:
            continue
        if lines and _BARE_MARKER.fullmatch(lines[-1]):
            lines[-1] = f"{lines[-1]} {line}"  # a list item whose text starts in a nested block
        else:
            lines.append(line)
    return "\n".join(lines).replace(_INDENT, "   ")


def _collect_text(node: Tag | NavigableString, parts: list[str]) -> None:
    if isinstance(node, Comment):
        return
    if isinstance(node, NavigableString):
        parts.append(str(node).replace("\n", " "))
        return
    if node.name in _SKIPPED_TAGS:
        return
    if "mjpage" in (node.get("class") or []):
        title = node.find("title")
        parts.append(_clean_latex(title.get_text()) if title else "")
        return
    if node.name == "img":
        alt = node.get("alt")
        parts.append(f"[Image: {alt}]" if alt else "[Image]")
        return
    if node.name == "br":
        parts.append("\n")
        return
    if node.name == "tr":
        cells = [" ".join(_text(cell).split()) for cell in node.find_all(["th", "td"])]
        while cells and not cells[-1]:
            cells.pop()  # blank answer cells at the end of a row
        if cells:
            parts.append("\n" + " | ".join(cells) + "\n")
        return
    if node.name == "li":
        parts.append("\n" + _list_marker(node))
    elif node.name in _BLOCK_TAGS:
        parts.append("\n")
    for child in node.children:
        _collect_text(child, parts)
    if node.name in _BLOCK_TAGS:
        parts.append("\n")


def _list_marker(item: Tag) -> str:
    """Top-level steps are numbered (1.); nested ones are lettered (a.) and indented."""
    depth = len(item.find_parents("li"))
    if item.parent is not None and item.parent.name == "ol":
        position = len(item.find_previous_siblings("li"))
        label = chr(ord("a") + position) if depth else str(position + 1)
        return f"{_INDENT * depth}{label}. "
    return f"{_INDENT * depth}- "


def _clean_latex(latex: str) -> str:
    for pattern, replacement in _LATEX_REPLACEMENTS:
        latex = pattern.sub(replacement, latex)
    return latex
