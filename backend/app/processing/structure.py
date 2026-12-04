from .model import Element


def build_sections(elements: list[Element], document_title: str) -> list[dict]:
    """Turn elements in reading order into the nested section tree of the API."""
    sections: list[dict] = []
    open_sections: list[dict] = []

    for element in elements:
        if element.kind == "heading":
            section = _new_section(element.text, element.level, element.location)
            while open_sections and open_sections[-1]["level"] >= element.level:
                open_sections.pop()
            siblings = open_sections[-1]["children"] if open_sections else sections
            siblings.append(section)
            open_sections.append(section)
            continue

        text = element.text.strip()
        if not text:
            continue
        if not open_sections:
            # Text before the first heading belongs to a section named after the document.
            section = _new_section(document_title, 1, element.location)
            sections.append(section)
            open_sections.append(section)
        open_sections[-1]["blocks"].append(
            {"kind": element.kind, "text": text, "location": element.location}
        )

    return sections


def _new_section(title: str, level: int, location: int) -> dict:
    return {
        "title": title,
        "level": max(1, min(level, 6)),
        "location": location,
        "blocks": [],
        "children": [],
    }
