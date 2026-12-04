import re
import unicodedata
from pathlib import PurePath

LIGATURES = {
    "ﬀ": "ff",
    "ﬁ": "fi",
    "ﬂ": "fl",
    "ﬃ": "ffi",
    "ﬄ": "ffl",
    "ﬅ": "st",
    "ﬆ": "st",
}

BULLET_PATTERN = re.compile(r"^[•●○◦▪▫■□‣⁃∙·➢–*-]\s+")
NUMBERED_ITEM_PATTERN = re.compile(r"^(?:\d{1,3}|[a-zA-Z]|[ivxIVX]{1,4})[.)]\s+\S")
CONTROL_CHARACTERS = re.compile(r"[\x00-\x08\x0b-\x1f\x7f­​﻿]")

GENERIC_TITLES = {
    "untitled",
    "powerpoint presentation",
    "presentation",
    "slide 1",
    "document",
    "microsoft word",
}


def clean_text(text: str) -> str:
    text = unicodedata.normalize("NFC", text)
    for ligature, replacement in LIGATURES.items():
        text = text.replace(ligature, replacement)
    text = CONTROL_CHARACTERS.sub("", text)
    return re.sub(r"\s+", " ", text).strip()


def join_lines(first: str, second: str) -> str:
    """Join two lines of the same paragraph and repair a word broken by a hyphen."""
    if not first:
        return second
    if not second:
        return first
    if (
        first.endswith("-")
        and len(first) > 1
        and first[-2].isalpha()
        and second[0].islower()
    ):
        return first[:-1] + second
    return f"{first} {second}"


def is_bullet(text: str) -> bool:
    return bool(BULLET_PATTERN.match(text))


def is_numbered_item(text: str) -> bool:
    return bool(NUMBERED_ITEM_PATTERN.match(text))


def strip_bullet(text: str) -> str:
    return BULLET_PATTERN.sub("", text, count=1).strip()


def ends_sentence(text: str) -> bool:
    return text.rstrip().endswith((".", "!", "?", ":", "۔", '"', "”"))


def title_from_filename(filename: str) -> str:
    stem = PurePath(filename.replace("\\", "/")).stem
    title = clean_text(stem.replace("_", " "))
    return title[:255] or "Untitled document"


def pick_title(metadata_title: str | None, filename: str) -> str:
    title = clean_text(metadata_title or "")
    title = re.sub(r"^microsoft (word|powerpoint) - ", "", title, flags=re.IGNORECASE)
    title = re.sub(r"\.(docx?|pptx?|pdf)$", "", title, flags=re.IGNORECASE)
    if len(title) < 3 or title.lower() in GENERIC_TITLES:
        return title_from_filename(filename)
    return title[:255]
