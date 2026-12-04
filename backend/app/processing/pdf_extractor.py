import logging
import re
import time
from collections import Counter
from dataclasses import dataclass, field

import pymupdf

from .cleaning import (
    clean_text,
    ends_sentence,
    is_bullet,
    is_numbered_item,
    join_lines,
    pick_title,
    strip_bullet,
)
from .model import Element, ExtractedDocument, ProcessingError

logger = logging.getLogger(__name__)

MARGIN_RATIO = 0.09
PAGE_NUMBER_PATTERN = re.compile(r"^(?:page\s*)?#(?:\s*(?:of|/)\s*#)?$|^[-–]\s*#\s*[-–]$")
HEADING_NUMBER_PATTERN = re.compile(r"^(\d{1,2}(?:\.\d{1,2}){0,4})\.?\s+\S")
# A contents entry, such as "2 Design ..... 14", ends with its page number.
CONTENTS_ENTRY_PATTERN = re.compile(r"(?:\.{2,}|\s)\s*\d{1,4}$")
TABLE_TIME_BUDGET_SECONDS = 8
OCR_LANGUAGES = {"auto": "eng+urd", "en": "eng", "ur": "urd"}


@dataclass
class Line:
    text: str
    size: float
    bold: bool
    x0: float
    y0: float
    x1: float
    y1: float


@dataclass
class PageItem:
    kind: str  # text, image or table
    x0: float
    y0: float
    x1: float
    y1: float
    lines: list[Line] = field(default_factory=list)
    rows: list[list[str]] = field(default_factory=list)


@dataclass
class Page:
    number: int
    height: float
    items: list[PageItem]
    scanned: bool = False
    failed: bool = False


@dataclass
class Run:
    """Lines next to each other in one text block that share a font size and weight."""

    lines: list[Line]
    whole_block: bool

    @property
    def text(self) -> str:
        text = ""
        for line in self.lines:
            text = join_lines(text, line.text)
        return text

    @property
    def size(self) -> float:
        return self.lines[0].size

    @property
    def bold(self) -> bool:
        return self.lines[0].bold


def extract_pdf(path, filename: str, language: str = "auto", max_pages: int = 200) -> ExtractedDocument:
    try:
        pdf = pymupdf.open(path, filetype="pdf")
    except Exception as error:
        raise ProcessingError("We could not read this file.") from error

    with pdf:
        if pdf.needs_pass:
            raise ProcessingError("This PDF is password protected.")
        if pdf.page_count == 0:
            raise ProcessingError("We could not read this file.")
        if pdf.page_count > max_pages:
            raise ProcessingError(
                f"This document has too many pages. The limit is {max_pages}."
            )

        title = pick_title((pdf.metadata or {}).get("title"), filename)
        reader = _PageReader(language)
        pages = [reader.read(page, number) for number, page in enumerate(pdf, start=1)]
        page_count = pdf.page_count

    remove_repeated_lines(pages)
    elements = build_elements(pages)
    if not any(element.kind != "notice" for element in elements):
        if any(page.scanned for page in pages):
            raise ProcessingError(
                "This PDF looks scanned, so it has no readable text. "
                "Please try a text-based PDF."
            )
        raise ProcessingError("We could not find any readable text in this file.")

    return ExtractedDocument(title, "pdf", page_count, elements)


class _PageReader:
    def __init__(self, language: str):
        self.language = language
        self.table_seconds = 0.0
        self.ocr_available = True

    def read(self, page, number: int) -> Page:
        try:
            return self._read(page, number)
        except Exception:
            logger.warning("Could not read page %s", number, exc_info=True)
            return Page(number, page.rect.height, [], failed=True)

    def _read(self, page, number: int) -> Page:
        width, height = page.rect.width, page.rect.height
        data = page.get_text("dict", flags=pymupdf.TEXTFLAGS_DICT)
        items = parse_blocks(data["blocks"], width * height)
        scanned = False

        if not any(item.kind == "text" for item in items) and _has_large_image(items, width * height):
            scanned = True
            ocr_items = self._ocr(page, width * height)
            if ocr_items:
                items = ocr_items
                scanned = False

        tables = self._tables(page, items)
        if tables:
            items = [item for item in items if not _inside_any(item, tables)] + tables

        return Page(number, height, order_items(items, width), scanned=scanned)

    def _ocr(self, page, page_area: float) -> list[PageItem]:
        if not self.ocr_available:
            return []
        try:
            textpage = page.get_textpage_ocr(
                language=OCR_LANGUAGES.get(self.language, "eng"), dpi=200, full=True
            )
        except Exception:
            # Tesseract is optional. Without it, scanned pages become notices.
            self.ocr_available = False
            return []
        data = page.get_text("dict", textpage=textpage)
        return [item for item in parse_blocks(data["blocks"], page_area) if item.kind == "text"]

    def _tables(self, page, items: list[PageItem]) -> list[PageItem]:
        if self.table_seconds > TABLE_TIME_BUDGET_SECONDS or not any(item.kind == "text" for item in items):
            return []
        started = time.perf_counter()
        try:
            found = page.find_tables()
        except Exception:
            return []
        finally:
            self.table_seconds += time.perf_counter() - started

        tables = []
        for table in found.tables:
            rows = [
                [clean_text(cell or "") for cell in row]
                for row in table.extract()
            ]
            rows = [row for row in rows if any(row)]
            if len(rows) < 2 or max(len(row) for row in rows) < 2:
                continue
            x0, y0, x1, y1 = table.bbox
            tables.append(PageItem("table", x0, y0, x1, y1, rows=rows))
        return tables


def parse_blocks(blocks: list[dict], page_area: float) -> list[PageItem]:
    items = []
    for block in blocks:
        x0, y0, x1, y1 = block["bbox"]
        if block["type"] == 1:
            # Ignore tiny pictures such as bullets, rules and icons.
            if (x1 - x0) * (y1 - y0) >= page_area * 0.02:
                items.append(PageItem("image", x0, y0, x1, y1))
            continue

        lines = []
        for line in block.get("lines", []):
            spans = [span for span in line["spans"] if span["text"].strip()]
            if not spans:
                continue
            text = clean_text("".join(span["text"] for span in line["spans"]))
            if not text:
                continue
            size = max(span["size"] for span in spans)
            bold = all(_is_bold(span) for span in spans)
            lx0, ly0, lx1, ly1 = line["bbox"]
            lines.append(Line(text, round(size * 2) / 2, bold, lx0, ly0, lx1, ly1))
        if lines:
            items.append(PageItem("text", x0, y0, x1, y1, lines=lines))
    return items


def _is_bold(span: dict) -> bool:
    font = span.get("font", "").lower()
    return bool(span["flags"] & 16) or any(
        weight in font for weight in ("bold", "black", "heavy", "semibold")
    )


def _has_large_image(items: list[PageItem], page_area: float) -> bool:
    return any(
        item.kind == "image" and (item.x1 - item.x0) * (item.y1 - item.y0) >= page_area * 0.4
        for item in items
    )


def _inside_any(item: PageItem, tables: list[PageItem]) -> bool:
    center_x = (item.x0 + item.x1) / 2
    center_y = (item.y0 + item.y1) / 2
    return item.kind == "text" and any(
        table.x0 <= center_x <= table.x1 and table.y0 <= center_y <= table.y1
        for table in tables
    )


def order_items(items: list[PageItem], page_width: float) -> list[PageItem]:
    """Put page items in reading order and read two columns one after the other."""
    items = sorted(items, key=lambda item: (round(item.y0), item.x0))
    middle = page_width / 2
    tolerance = page_width * 0.05

    def column(item: PageItem) -> str:
        if item.x1 <= middle + tolerance:
            return "left"
        if item.x0 >= middle - tolerance:
            return "right"
        return "full"

    columns = [column(item) for item in items]
    if columns.count("left") < 2 or columns.count("right") < 2:
        return items

    ordered: list[PageItem] = []
    band: list[PageItem] = []

    def flush() -> None:
        ordered.extend(item for item in band if column(item) == "left")
        ordered.extend(item for item in band if column(item) == "right")
        band.clear()

    for item, item_column in zip(items, columns):
        if item_column == "full":
            flush()
            ordered.append(item)
        else:
            band.append(item)
    flush()
    return ordered


def remove_repeated_lines(pages: list[Page]) -> None:
    """Drop running headers, footers and page numbers found in the page margins."""
    page_count = len(pages)
    seen_on_pages: Counter[str] = Counter()

    for page in pages:
        keys = {
            _margin_key(line.text)
            for item in page.items
            for line in item.lines
            if _in_margin(item, page.height)
        }
        seen_on_pages.update(keys)

    repeat_threshold = max(2, page_count * 0.5)
    for page in pages:
        for item in page.items:
            if item.kind == "text" and _in_margin(item, page.height):
                item.lines = [
                    line
                    for line in item.lines
                    if not PAGE_NUMBER_PATTERN.match(_margin_key(line.text))
                    and not (page_count >= 3 and seen_on_pages[_margin_key(line.text)] >= repeat_threshold)
                ]
        # Repeated logos sit in the margins too and are not worth announcing.
        page.items = [
            item
            for item in page.items
            if (item.kind == "text" and item.lines)
            or (item.kind == "image" and not _in_margin(item, page.height))
            or item.kind == "table"
        ]


def _margin_key(text: str) -> str:
    return re.sub(r"\d+", "#", text.lower()).strip()


def _in_margin(item: PageItem, page_height: float) -> bool:
    margin = page_height * MARGIN_RATIO
    return item.y1 <= margin or item.y0 >= page_height - margin


def build_elements(pages: list[Page]) -> list[Element]:
    runs_by_page = [
        [(item, split_runs(item)) for item in page.items] for page in pages
    ]
    all_runs = []
    run_pages = {}
    for page, page_runs in zip(pages, runs_by_page):
        for _item, runs in page_runs:
            for run in runs:
                all_runs.append(run)
                run_pages[id(run)] = page.number
    levels = heading_levels(all_runs, run_pages)

    builder = _ElementBuilder()
    for page, page_runs in zip(pages, runs_by_page):
        if page.failed:
            builder.notice(f"Page {page.number} could not be read.", page.number)
            continue
        if page.scanned:
            builder.notice(
                f"Page {page.number} looks scanned, so its text could not be read.",
                page.number,
            )
        for item, runs in page_runs:
            if item.kind == "image":
                builder.notice(
                    f"Image on page {page.number}, no description available.",
                    page.number,
                )
            elif item.kind == "table":
                builder.table(item.rows, page.number)
            else:
                builder.start_block()
                for run in runs:
                    level = levels.get(id(run))
                    if level:
                        builder.heading(run.text, level, page.number)
                    else:
                        builder.lines(run.lines, page.number)
    return builder.finish()


def split_runs(item: PageItem) -> list[Run]:
    if item.kind != "text":
        return []
    groups: list[list[Line]] = []
    for line in item.lines:
        previous = groups[-1][-1] if groups else None
        if previous and previous.size == line.size and previous.bold == line.bold:
            groups[-1].append(line)
        else:
            groups.append([line])
    return [Run(lines, whole_block=len(groups) == 1) for lines in groups]


def heading_levels(runs: list[Run], run_pages: dict[int, int] | None = None) -> dict[int, int]:
    """Return heading levels by run id, ranked by font size and weight."""
    run_pages = run_pages or {}
    characters: Counter[float] = Counter()
    style_characters: Counter[tuple[float, bool]] = Counter()
    for run in runs:
        length = len(run.text)
        characters[run.size] += length
        style_characters[(run.size, run.bold)] += length
    if not characters:
        return {}

    body_size = characters.most_common(1)[0][0]
    total = sum(characters.values())
    candidates = []
    for run in runs:
        # Bold text at body size is a heading only when the style is rare.
        common_style = style_characters[(run.size, run.bold)] > total * 0.3
        if _looks_like_heading(run, body_size, common_style):
            candidates.append(run)

    # Title page styles would push every real heading down, so they do not get a rank.
    last_page = max(run_pages.values(), default=1)
    style_pages: dict[tuple[float, bool], set[int]] = {}
    for run in candidates:
        style_pages.setdefault((run.size, run.bold), set()).add(run_pages.get(id(run), 1))
    cover_styles = {
        style for style, numbers in style_pages.items() if last_page > 2 and numbers == {1}
    }
    styles = sorted({(run.size, run.bold) for run in candidates} - cover_styles, reverse=True)
    style_levels = {style: min(index + 1, 6) for index, style in enumerate(styles)}
    style_levels.update({style: 1 for style in cover_styles})

    depths = {}
    for run in candidates:
        match = HEADING_NUMBER_PATTERN.match(run.text)
        if match:
            depths[id(run)] = match.group(1).count(".") + 1

    numbered_levels = [style_levels[(run.size, run.bold)] for run in candidates if id(run) in depths]
    base = min(numbered_levels) if numbered_levels else 1

    levels = {}
    for run in candidates:
        level = style_levels[(run.size, run.bold)]
        if id(run) in depths:
            level = base + depths[id(run)] - 1
        levels[id(run)] = max(1, min(level, 6))
    return levels


def _looks_like_heading(run: Run, body_size: float, common_style: bool) -> bool:
    text = run.text
    words = len(text.split())
    if not text or words > 20 or len(text) > 160 or len(run.lines) > 3:
        return False
    if not any(character.isalpha() for character in text) or is_bullet(text):
        return False
    numbered = bool(HEADING_NUMBER_PATTERN.match(text))
    if numbered and CONTENTS_ENTRY_PATTERN.search(text):
        return False
    if run.size >= body_size * 1.15:
        return True
    return (
        not common_style
        and run.bold
        and run.size >= body_size * 0.95
        and words <= 14
        and not text.endswith((".", ",", ";"))
        and (run.whole_block or numbered)
    )


class _ElementBuilder:
    def __init__(self):
        self.elements: list[Element] = []
        self.current: Element | None = None
        self.current_x0 = 0.0
        self.last_line: Line | None = None

    def start_block(self) -> None:
        self.last_line = None

    def heading(self, text: str, level: int, page: int) -> None:
        self._flush()
        self.elements.append(Element("heading", text[:500], page, level))
        self.last_line = None

    def notice(self, text: str, page: int) -> None:
        self._flush()
        self.elements.append(Element("notice", text, page))

    def table(self, rows: list[list[str]], page: int) -> None:
        columns = max(len(row) for row in rows)
        self.notice(
            f"Table on page {page}, {len(rows)} rows and {columns} columns. "
            "Each row is read as one line.",
            page,
        )
        for number, row in enumerate(rows, start=1):
            cells = ", ".join(cell for cell in row if cell)
            self.elements.append(Element("paragraph", f"Row {number}: {cells}", page))

    def lines(self, lines: list[Line], page: int) -> None:
        for line in lines:
            self._add_line(line, page)

    def _add_line(self, line: Line, page: int) -> None:
        text = line.text
        if is_bullet(text) or is_numbered_item(text):
            self._flush()
            item_text = strip_bullet(text) if is_bullet(text) else text
            self.current = Element("list_item", item_text, page)
            self.current_x0 = line.x0
        elif self.current and self._continues(line):
            self.current.text = join_lines(self.current.text, text)
        else:
            self._flush()
            self.current = Element("paragraph", text, page)
            self.current_x0 = line.x0
        self.last_line = line

    def _continues(self, line: Line) -> bool:
        current = self.current
        if current.kind == "list_item":
            return self.last_line is not None and line.x0 > self.current_x0 + 2
        if self.last_line is None:
            # A new block continues the paragraph only when the sentence was cut,
            # for example by a page or column break.
            return not ends_sentence(current.text) and line.text[:1].islower()
        line_height = max(self.last_line.y1 - self.last_line.y0, 1)
        return line.y0 - self.last_line.y1 < line_height * 0.8

    def _flush(self) -> None:
        if self.current and self.current.text.strip():
            self.elements.append(self.current)
        self.current = None

    def finish(self) -> list[Element]:
        self._flush()
        return self.elements
