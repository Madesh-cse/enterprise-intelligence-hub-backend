import uuid
from sqlalchemy import (String,Integer,ForeignKey,UniqueConstraint,Text)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base
from app.models.base import TimestampMixin


class Document(Base, TimestampMixin):
    __tablename__ = "documents"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    knowledge_base_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("knowledge_bases.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    uploaded_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False,)
    storage_key: Mapped[str] = mapped_column( String(500),nullable=False,unique=True,)
    file_type: Mapped[str] = mapped_column(String(20),nullable=False,)
    mime_type: Mapped[str] = mapped_column(String(100),nullable=False,)
    file_size: Mapped[int] = mapped_column( Integer, nullable=False,)
    status: Mapped[str] = mapped_column(String(20),nullable=False,default="UPLOADED",)
    extracted_text: Mapped[str | None] = mapped_column(Text,nullable=True,)
    # Relationships
    knowledge_base = relationship("KnowledgeBase",back_populates="documents",)
    organization = relationship("Organization")
    uploader = relationship("User")
    chunks = relationship("DocumentChunk", back_populates="document", cascade="all, delete-orphan",)
