from dataclasses import dataclass, field


class ProcessingError(Exception):
    """A file problem the user can act on. The message is shown to them as is."""


@dataclass
class Element:
    """One piece of a document in reading order, before it is put into sections."""

    kind: str  # heading, paragraph, list_item, slide_text or notice
    text: str
    location: int
    level: int = 1


@dataclass
class ExtractedDocument:
    title: str
    file_type: str
    page_count: int
    elements: list[Element] = field(default_factory=list)
