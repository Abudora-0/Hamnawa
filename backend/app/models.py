from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, SmallInteger, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

# Mirrors database/schema.sql so the same code runs on MySQL and SQLite.


class Base(DeclarativeBase):
    pass


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    title: Mapped[str] = mapped_column(String(255))
    original_filename: Mapped[str] = mapped_column(String(255))
    fingerprint: Mapped[str] = mapped_column(String(64), default="")
    file_type: Mapped[str] = mapped_column(Enum("pdf", "pptx", name="file_type"))
    page_count: Mapped[int] = mapped_column(Integer, default=0)
    storage_path: Mapped[str] = mapped_column(String(500))
    status: Mapped[str] = mapped_column(
        Enum("processing", "ready", "failed", name="document_status"),
        default="ready",
    )
    created_at: Mapped[datetime] = mapped_column(DateTime)
    expires_at: Mapped[datetime] = mapped_column(DateTime, index=True)

    sections: Mapped[list["Section"]] = relationship(
        back_populates="document",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class Section(Base):
    __tablename__ = "sections"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    document_id: Mapped[str] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE"), index=True
    )
    parent_id: Mapped[int | None] = mapped_column(
        ForeignKey("sections.id", ondelete="CASCADE"), nullable=True
    )
    title: Mapped[str] = mapped_column(String(500))
    level: Mapped[int] = mapped_column(SmallInteger)
    order_no: Mapped[int] = mapped_column(Integer)
    start_location: Mapped[int] = mapped_column(Integer, default=1)

    document: Mapped[Document] = relationship(back_populates="sections")
    parent: Mapped["Section | None"] = relationship(remote_side=[id])
    blocks: Mapped[list["ContentBlock"]] = relationship(
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="ContentBlock.order_no",
    )


class ContentBlock(Base):
    __tablename__ = "content_blocks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    section_id: Mapped[int] = mapped_column(
        ForeignKey("sections.id", ondelete="CASCADE"), index=True
    )
    kind: Mapped[str] = mapped_column(
        Enum("paragraph", "list_item", "slide_text", "notice", name="block_kind")
    )
    text: Mapped[str] = mapped_column(Text)
    location: Mapped[int] = mapped_column(Integer, default=1)
    order_no: Mapped[int] = mapped_column(Integer)
