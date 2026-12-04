import zipfile
from pathlib import Path

import pymupdf

A = "http://schemas.openxmlformats.org/drawingml/2006/main"
P = "http://schemas.openxmlformats.org/presentationml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
REL = "http://schemas.openxmlformats.org/package/2006/relationships"
SLIDE_TYPE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide"
NOTES_TYPE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/notesSlide"


def make_pdf(path: Path, pages: list[list[tuple]], title: str = "", password: str = "") -> Path:
    """Each page is a list of (text, font size, bold, x, y) tuples."""
    pdf = pymupdf.open()
    for items in pages:
        page = pdf.new_page(width=595, height=842)
        for text, size, bold, x, y in items:
            page.insert_text((x, y), text, fontsize=size, fontname="hebo" if bold else "helv")
    if title:
        pdf.set_metadata({"title": title})
    if password:
        pdf.save(
            path,
            encryption=pymupdf.PDF_ENCRYPT_AES_256,
            user_pw=password,
            owner_pw=password,
        )
    else:
        pdf.save(path)
    pdf.close()
    return path


def text_shape(text: str, placeholder: str = "", y: int = 0, x: int = 0) -> str:
    ph = f'<p:ph type="{placeholder}"/>' if placeholder else ""
    paragraphs = "".join(f"<a:p><a:r><a:t>{line}</a:t></a:r></a:p>" for line in text.split("\n"))
    return (
        f'<p:sp><p:nvSpPr><p:cNvPr id="1" name="s"/><p:cNvSpPr/><p:nvPr>{ph}</p:nvPr></p:nvSpPr>'
        f'<p:spPr><a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="100" cy="100"/></a:xfrm></p:spPr>'
        f"<p:txBody>{paragraphs}</p:txBody></p:sp>"
    )


def picture_shape(description: str = "", y: int = 0) -> str:
    return (
        f'<p:pic><p:nvPicPr><p:cNvPr id="2" name="p" descr="{description}"/><p:cNvPicPr/><p:nvPr/></p:nvPicPr>'
        f'<p:spPr><a:xfrm><a:off x="0" y="{y}"/><a:ext cx="100" cy="100"/></a:xfrm></p:spPr></p:pic>'
    )


def table_shape(rows: list[list[str]], y: int = 0) -> str:
    body = "".join(
        "<a:tr>"
        + "".join(f"<a:tc><a:txBody><a:p><a:r><a:t>{cell}</a:t></a:r></a:p></a:txBody></a:tc>" for cell in row)
        + "</a:tr>"
        for row in rows
    )
    return (
        f'<p:graphicFrame><p:xfrm><a:off x="0" y="{y}"/></p:xfrm><a:graphic>'
        f'<a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/table"><a:tbl>{body}</a:tbl>'
        "</a:graphicData></a:graphic></p:graphicFrame>"
    )


def make_pptx(path: Path, slides: list[list[str]], title: str = "", notes: dict[int, str] | None = None) -> Path:
    notes = notes or {}
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("[Content_Types].xml", "<Types/>")
        ids = "".join(f'<p:sldId id="{256 + i}" r:id="rId{i + 1}"/>' for i in range(len(slides)))
        archive.writestr(
            "ppt/presentation.xml",
            f'<p:presentation xmlns:p="{P}" xmlns:r="{R}"><p:sldIdLst>{ids}</p:sldIdLst></p:presentation>',
        )
        rels = "".join(
            f'<Relationship Id="rId{i + 1}" Type="{SLIDE_TYPE}" Target="slides/slide{i + 1}.xml"/>'
            for i in range(len(slides))
        )
        archive.writestr("ppt/_rels/presentation.xml.rels", f'<Relationships xmlns="{REL}">{rels}</Relationships>')
        for index, shapes in enumerate(slides, start=1):
            archive.writestr(
                f"ppt/slides/slide{index}.xml",
                f'<p:sld xmlns:p="{P}" xmlns:a="{A}" xmlns:r="{R}"><p:cSld><p:spTree>'
                f'{"".join(shapes)}</p:spTree></p:cSld></p:sld>',
            )
            if index in notes:
                archive.writestr(
                    f"ppt/slides/_rels/slide{index}.xml.rels",
                    f'<Relationships xmlns="{REL}"><Relationship Id="rId1" Type="{NOTES_TYPE}" '
                    f'Target="../notesSlides/notesSlide{index}.xml"/></Relationships>',
                )
                archive.writestr(
                    f"ppt/notesSlides/notesSlide{index}.xml",
                    f'<p:notes xmlns:p="{P}" xmlns:a="{A}"><p:cSld><p:spTree>'
                    f'{text_shape(notes[index], "body")}</p:spTree></p:cSld></p:notes>',
                )
        if title:
            archive.writestr(
                "docProps/core.xml",
                '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
                f'xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>{title}</dc:title></cp:coreProperties>',
            )
    return path
