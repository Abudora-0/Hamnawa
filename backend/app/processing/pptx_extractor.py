import posixpath
import zipfile
from xml.etree.ElementTree import Element as XmlElement

from defusedxml import ElementTree

from .cleaning import clean_text, pick_title
from .model import Element, ExtractedDocument, ProcessingError

NS = {
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "rel": "http://schemas.openxmlformats.org/package/2006/relationships",
    "dc": "http://purl.org/dc/elements/1.1/",
    "cp": "http://schemas.openxmlformats.org/package/2006/metadata/core-properties",
}
TITLE_PLACEHOLDERS = {"title", "ctrTitle"}
SKIPPED_PLACEHOLDERS = {"sldNum", "dt", "ftr", "hdr"}
MAX_PART_BYTES = 30 * 1024 * 1024
NOTES_TYPE = "/notesSlide"


def extract_pptx(path, filename: str, max_pages: int = 200, include_notes: bool = False) -> ExtractedDocument:
    try:
        archive = zipfile.ZipFile(path)
    except (zipfile.BadZipFile, OSError) as error:
        raise ProcessingError("We could not read this file.") from error

    with archive:
        package = _Package(archive)
        try:
            slide_paths = package.slide_paths()
        except (KeyError, ElementTree.ParseError) as error:
            raise ProcessingError("We could not read this file.") from error

        if not slide_paths:
            raise ProcessingError("This presentation has no slides.")
        if len(slide_paths) > max_pages:
            raise ProcessingError(
                f"This document has too many pages. The limit is {max_pages}."
            )

        title = pick_title(package.core_title(), filename)
        elements = []
        for number, slide_path in enumerate(slide_paths, start=1):
            elements.extend(package.slide_elements(slide_path, number, include_notes))

    if not any(element.kind not in ("heading", "notice") for element in elements) and all(
        element.text == f"Slide {element.location}"
        for element in elements
        if element.kind == "heading"
    ):
        raise ProcessingError("We could not find any readable text in this file.")

    return ExtractedDocument(title, "pptx", len(slide_paths), elements)


class _Package:
    def __init__(self, archive: zipfile.ZipFile):
        self.archive = archive

    def xml(self, name: str) -> XmlElement:
        info = self.archive.getinfo(name)
        if info.file_size > MAX_PART_BYTES:
            raise ProcessingError("We could not read this file.")
        return ElementTree.fromstring(self.archive.read(info))

    def relationships(self, part: str) -> dict[str, tuple[str, str]]:
        folder, name = posixpath.split(part)
        rels_name = posixpath.join(folder, "_rels", f"{name}.rels")
        if rels_name not in self.archive.namelist():
            return {}
        relationships = {}
        for rel in self.xml(rels_name).findall("rel:Relationship", NS):
            target = posixpath.normpath(posixpath.join(folder, rel.get("Target", "")))
            relationships[rel.get("Id")] = (rel.get("Type", ""), target)
        return relationships

    def slide_paths(self) -> list[str]:
        presentation = self.xml("ppt/presentation.xml")
        relationships = self.relationships("ppt/presentation.xml")
        paths = []
        for slide_id in presentation.findall("p:sldIdLst/p:sldId", NS):
            rel_id = slide_id.get(f"{{{NS['r']}}}id")
            if rel_id in relationships:
                paths.append(relationships[rel_id][1])
        return paths

    def core_title(self) -> str | None:
        if "docProps/core.xml" not in self.archive.namelist():
            return None
        try:
            title = self.xml("docProps/core.xml").find("dc:title", NS)
        except ElementTree.ParseError:
            return None
        return title.text if title is not None else None

    def slide_elements(self, path: str, number: int, include_notes: bool) -> list[Element]:
        try:
            slide = self.xml(path)
        except (KeyError, ElementTree.ParseError):
            return [
                Element("heading", f"Slide {number}", number),
                Element("notice", f"Slide {number} could not be read.", number),
            ]

        tree = slide.find("p:cSld/p:spTree", NS)
        title = ""
        body: list[Element] = []
        for shape in _shapes_in_reading_order(tree):
            tag = shape.tag.split("}")[1]
            if tag == "sp":
                placeholder = shape.find("p:nvSpPr/p:nvPr/p:ph", NS)
                kind = placeholder.get("type", "body") if placeholder is not None else ""
                if kind in SKIPPED_PLACEHOLDERS:
                    continue
                paragraphs = _paragraphs(shape.find("p:txBody", NS))
                if kind in TITLE_PLACEHOLDERS and not title:
                    title = " ".join(paragraphs)
                    continue
                body.extend(Element("slide_text", text, number) for text in paragraphs)
            elif tag == "pic":
                body.append(Element("notice", _image_notice(shape, number), number))
            elif tag == "graphicFrame":
                body.extend(_graphic_elements(shape, number))

        elements = [Element("heading", title[:500] or f"Slide {number}", number)]
        elements.extend(body)
        if include_notes:
            elements.extend(self._notes(path, number))
        return elements

    def _notes(self, slide_path: str, number: int) -> list[Element]:
        for rel_type, target in self.relationships(slide_path).values():
            if not rel_type.endswith(NOTES_TYPE):
                continue
            try:
                notes = self.xml(target)
            except (KeyError, ElementTree.ParseError):
                return []
            paragraphs = []
            for shape in notes.iter(f"{{{NS['p']}}}sp"):
                placeholder = shape.find("p:nvSpPr/p:nvPr/p:ph", NS)
                if placeholder is not None and placeholder.get("type") == "body":
                    paragraphs.extend(_paragraphs(shape.find("p:txBody", NS)))
            if not paragraphs:
                return []
            return [Element("notice", f"Speaker notes for slide {number}.", number)] + [
                Element("slide_text", text, number) for text in paragraphs
            ]
        return []


def _shapes_in_reading_order(tree: XmlElement | None) -> list[XmlElement]:
    if tree is None:
        return []
    shapes = []

    def collect(parent: XmlElement) -> None:
        for child in parent:
            tag = child.tag.split("}")[1]
            if tag == "grpSp":
                collect(child)
            elif tag in ("sp", "pic", "graphicFrame"):
                shapes.append(child)

    collect(tree)
    # Shapes are stored in drawing order, so sort them top to bottom, left to right.
    positions = {id(shape): _position(shape, index) for index, shape in enumerate(shapes)}
    return sorted(shapes, key=lambda shape: positions[id(shape)])


def _position(shape: XmlElement, index: int) -> tuple[int, int, int]:
    offset = shape.find(".//a:xfrm/a:off", NS)
    if offset is None:
        offset = shape.find(".//p:xfrm/a:off", NS)
    if offset is None:
        # Placeholders without a position take it from the layout; keep file order.
        return (0, 0, index)
    # Round so shapes on the same row are read left to right.
    return (int(offset.get("y", 0)) // 200000, int(offset.get("x", 0)), index)


def _paragraphs(body: XmlElement | None) -> list[str]:
    if body is None:
        return []
    paragraphs = []
    for paragraph in body.findall("a:p", NS):
        parts = []
        for node in paragraph:
            tag = node.tag.split("}")[1]
            if tag in ("r", "fld"):
                parts.append("".join(text.text or "" for text in node.findall("a:t", NS)))
            elif tag == "br":
                parts.append(" ")
        text = clean_text("".join(parts))
        if text:
            paragraphs.append(text)
    return paragraphs


def _image_notice(shape: XmlElement, number: int) -> str:
    properties = shape.find("p:nvPicPr/p:cNvPr", NS)
    description = clean_text(properties.get("descr", "")) if properties is not None else ""
    if description:
        return f"Image on slide {number}: {description}"
    return f"Image on slide {number}, no description available."


def _graphic_elements(shape: XmlElement, number: int) -> list[Element]:
    data = shape.find("a:graphic/a:graphicData", NS)
    uri = data.get("uri", "") if data is not None else ""
    if uri.endswith("/table"):
        rows = []
        for row in data.iter(f"{{{NS['a']}}}tr"):
            cells = [" ".join(_paragraphs(cell.find("a:txBody", NS))) for cell in row.findall("a:tc", NS)]
            if any(cells):
                rows.append(cells)
        if not rows:
            return [Element("notice", f"Table on slide {number} was skipped.", number)]
        columns = max(len(row) for row in rows)
        elements = [
            Element(
                "notice",
                f"Table on slide {number}, {len(rows)} rows and {columns} columns. "
                "Each row is read as one line.",
                number,
            )
        ]
        for index, row in enumerate(rows, start=1):
            cells = ", ".join(cell for cell in row if cell)
            elements.append(Element("slide_text", f"Row {index}: {cells}", number))
        return elements
    if uri.endswith("/chart"):
        return [Element("notice", f"Chart on slide {number}, no description available.", number)]
    if "diagram" in uri:
        return [Element("notice", f"Diagram on slide {number}, no description available.", number)]
    return []
