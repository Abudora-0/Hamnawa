import zipfile

import pytest

from app.processing import ProcessingError, detect_file_type, process_file
from app.processing.cleaning import clean_text, join_lines, pick_title, strip_bullet
from app.processing.model import Element
from app.processing.pdf_extractor import PageItem, order_items
from app.processing.structure import build_sections
from helpers import make_pdf, make_pptx, picture_shape, table_shape, text_shape


def body_page(number, heading=None):
    items = [("Course Notes Header", 9, False, 72, 40), (f"Page {number}", 9, False, 280, 820)]
    if heading:
        items.append((heading, 18, True, 72, 120))
    items += [
        ("Testing checks that software works as expected. It is a", 11, False, 72, 200),
        ("core part of every project and helps find bugs early.", 11, False, 72, 214),
        ("\u2022 Unit tests check small parts.", 11, False, 90, 240),
        ("\u2022 Integration tests check how parts work together.", 11, False, 90, 254),
        ("A well tested program is easier to change. Hyphen-", 11, False, 72, 290),
        ("ated words are joined again.", 11, False, 72, 304),
    ]
    return items


def all_blocks(sections):
    for section in sections:
        yield from section["blocks"]
        yield from all_blocks(section["children"])


def test_pdf_headings_lists_and_cleanup(tmp_path):
    path = make_pdf(
        tmp_path / "notes.pdf",
        [body_page(1, "Chapter One"), body_page(2, "Chapter Two"), body_page(3)],
        title="Testing Notes",
    )
    document, sections = process_file(path, "pdf", "notes.pdf")

    assert document.title == "Testing Notes"
    assert document.page_count == 3
    assert [section["title"] for section in sections] == ["Chapter One", "Chapter Two"]
    texts = [block["text"] for block in all_blocks(sections)]
    assert not any("Course Notes Header" in text or text.startswith("Page ") for text in texts)
    assert "Testing checks that software works as expected. It is a core part of every project and helps find bugs early." in texts
    assert "A well tested program is easier to change. Hyphenated words are joined again." in texts
    kinds = [block["kind"] for block in sections[0]["blocks"]]
    assert kinds.count("list_item") == 2
    assert sections[1]["location"] == 2


def test_pdf_without_headings_uses_document_title(tmp_path):
    path = make_pdf(tmp_path / "plain_notes.pdf", [[("Just one plain sentence here.", 11, False, 72, 100)]])
    document, sections = process_file(path, "pdf", "plain_notes.pdf")

    assert document.title == "plain notes"
    assert len(sections) == 1
    assert sections[0]["title"] == "plain notes"
    assert sections[0]["level"] == 1
    assert sections[0]["blocks"][0]["text"] == "Just one plain sentence here."


def test_pdf_numbered_headings_nest_by_depth(tmp_path):
    page = [
        ("1 Introduction", 14, True, 72, 100),
        ("Opening text for the chapter.", 11, False, 72, 130),
        ("1.1 Background", 14, True, 72, 170),
        ("Background text goes here.", 11, False, 72, 200),
        ("2 Method", 14, True, 72, 240),
        ("Method text goes here.", 11, False, 72, 270),
    ]
    _, sections = process_file(make_pdf(tmp_path / "n.pdf", [page]), "pdf", "n.pdf")

    assert [section["title"] for section in sections] == ["1 Introduction", "2 Method"]
    assert sections[0]["children"][0]["title"] == "1.1 Background"
    assert sections[0]["children"][0]["level"] == 2


def test_contents_entries_and_cover_styles(tmp_path):
    cover = [("Course Report", 30, True, 72, 200), ("Prepared for the teacher.", 11, False, 72, 260)]
    contents = [
        ("Contents", 18, True, 72, 100),
        ("1 Introduction 3", 11, True, 72, 140),
        ("2 Design 5", 11, True, 72, 160),
    ]
    chapter = [
        ("1 Introduction", 18, True, 72, 100),
        ("The report starts here and explains the plan.", 11, False, 72, 140),
        ("It has enough body text to set the body size.", 11, False, 72, 154),
    ]
    _, sections = process_file(make_pdf(tmp_path / "r.pdf", [cover, contents, chapter]), "pdf", "r.pdf")

    titles = [section["title"] for section in sections]
    assert titles == ["Course Report", "Contents", "1 Introduction"]
    assert all(section["level"] == 1 for section in sections)
    assert [block["text"] for block in sections[1]["blocks"]] == ["1 Introduction 3", "2 Design 5"]


def test_password_protected_pdf(tmp_path):
    path = make_pdf(tmp_path / "secret.pdf", [[("Secret", 11, False, 72, 100)]], password="pass")
    with pytest.raises(ProcessingError, match="password protected"):
        process_file(path, "pdf", "secret.pdf")


def test_pdf_page_limit(tmp_path):
    path = make_pdf(tmp_path / "long.pdf", [[("Text", 11, False, 72, 100)]] * 3)
    with pytest.raises(ProcessingError, match="limit is 2"):
        process_file(path, "pdf", "long.pdf", max_pages=2)


def test_pdf_without_text(tmp_path):
    path = make_pdf(tmp_path / "empty.pdf", [[]])
    with pytest.raises(ProcessingError, match="readable text"):
        process_file(path, "pdf", "empty.pdf")


def test_corrupted_pdf(tmp_path):
    path = tmp_path / "broken.pdf"
    path.write_bytes(b"%PDF-1.7\nthis is not really a pdf")
    with pytest.raises(ProcessingError):
        process_file(path, "pdf", "broken.pdf")


def test_two_columns_are_read_one_after_the_other():
    def item(x0, y0, x1, label):
        return PageItem("text", x0, y0, x1, y0 + 10, lines=[label])

    items = [
        item(50, 50, 550, "title"),
        item(50, 100, 280, "left 1"),
        item(320, 100, 550, "right 1"),
        item(50, 200, 280, "left 2"),
        item(320, 200, 550, "right 2"),
    ]
    ordered = [entry.lines[0] for entry in order_items(items, 600)]
    assert ordered == ["title", "left 1", "left 2", "right 1", "right 2"]


def test_pptx_slides_titles_tables_images_and_notes(tmp_path):
    path = make_pptx(
        tmp_path / "deck.pptx",
        [
            [text_shape("Welcome", "title"), text_shape("First point\nSecond point", "body", y=2000000)],
            [text_shape("No title here", y=100), picture_shape("A cat", y=3000000)],
            [table_shape([["Name", "Score"], ["Ali", "90"]], y=500000), picture_shape(y=900000)],
        ],
        title="Lecture 1",
        notes={1: "Remember to smile"},
    )
    document, sections = process_file(path, "pptx", "deck.pptx", include_notes=True)

    assert document.title == "Lecture 1"
    assert document.page_count == 3
    assert [section["title"] for section in sections] == ["Welcome", "Slide 2", "Slide 3"]
    first = [(block["kind"], block["text"]) for block in sections[0]["blocks"]]
    assert first == [
        ("slide_text", "First point"),
        ("slide_text", "Second point"),
        ("notice", "Speaker notes for slide 1."),
        ("slide_text", "Remember to smile"),
    ]
    assert sections[1]["blocks"][1]["text"] == "Image on slide 2: A cat"
    third = [block["text"] for block in sections[2]["blocks"]]
    assert third[0].startswith("Table on slide 3, 2 rows and 2 columns")
    assert third[1:3] == ["Row 1: Name, Score", "Row 2: Ali, 90"]
    assert third[3] == "Image on slide 3, no description available."


def test_pptx_notes_are_optional(tmp_path):
    path = make_pptx(tmp_path / "deck.pptx", [[text_shape("Hello", "title"), text_shape("Body")]], notes={1: "Hidden"})
    _, sections = process_file(path, "pptx", "deck.pptx")
    assert [block["text"] for block in sections[0]["blocks"]] == ["Body"]


def test_pptx_page_limit_and_broken_files(tmp_path):
    path = make_pptx(tmp_path / "deck.pptx", [[text_shape("Text")]] * 3)
    with pytest.raises(ProcessingError, match="too many pages"):
        process_file(path, "pptx", "deck.pptx", max_pages=2)

    broken = tmp_path / "broken.pptx"
    with zipfile.ZipFile(broken, "w") as archive:
        archive.writestr("ppt/other.xml", "<x/>")
    with pytest.raises(ProcessingError):
        process_file(broken, "pptx", "broken.pptx")


def test_detect_file_type(tmp_path):
    pdf = make_pdf(tmp_path / "a.bin", [[("Hi", 11, False, 72, 100)]])
    pptx = make_pptx(tmp_path / "b.bin", [[text_shape("Hi")]])
    other_zip = tmp_path / "c.zip"
    with zipfile.ZipFile(other_zip, "w") as archive:
        archive.writestr("word/document.xml", "<x/>")
    text = tmp_path / "d.pdf"
    text.write_text("hello")

    assert detect_file_type(pdf) == "pdf"
    assert detect_file_type(pptx) == "pptx"
    assert detect_file_type(other_zip) is None
    assert detect_file_type(text) is None


def test_build_sections_nests_and_skips_empty_text():
    elements = [
        Element("paragraph", "Intro text", 1),
        Element("heading", "Part A", 1, level=1),
        Element("heading", "Detail", 2, level=3),
        Element("paragraph", "  ", 2),
        Element("list_item", "Item", 2),
        Element("heading", "Part B", 3, level=1),
    ]
    sections = build_sections(elements, "Doc")

    assert [section["title"] for section in sections] == ["Doc", "Part A", "Part B"]
    assert sections[1]["children"][0]["title"] == "Detail"
    assert sections[1]["children"][0]["blocks"] == [{"kind": "list_item", "text": "Item", "location": 2}]
    assert sections[2]["blocks"] == [] and sections[2]["children"] == []


def test_cleaning_helpers():
    assert clean_text("e\ufb03cient  \n work\u00ad") == "efficient work"
    assert join_lines("soft-", "ware") == "software"
    assert join_lines("COVID-", "19") == "COVID- 19"
    assert strip_bullet("\u2022 point") == "point"
    assert pick_title("Microsoft Word - Report.docx", "x.pdf") == "Report"
    assert pick_title("", "C:\\fake\\my_notes.pdf") == "my notes"
    assert pick_title("Untitled", "lecture.pptx") == "lecture"
