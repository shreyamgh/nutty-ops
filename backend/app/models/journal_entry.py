import uuid

from sqlalchemy import (
    Column,
    Date,
    DateTime,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.database.db import Base


class JournalEntry(Base):
    __tablename__ = "journal_entries"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    entry_number = Column(
        String(50),
        nullable=False,
        unique=True,
        index=True,
    )

    entry_date = Column(
        Date,
        nullable=False,
        index=True,
    )

    source_type = Column(
        String(50),
        nullable=False,
        index=True,
    )

    source_id = Column(
        UUID(as_uuid=True),
        nullable=True,
        index=True,
    )

    description = Column(
        Text,
        nullable=False,
    )

    status = Column(
        String(20),
        nullable=False,
        default="POSTED",
        server_default="POSTED",
        index=True,
    )

    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    lines = relationship(
        "JournalEntryLine",
        back_populates="journal_entry",
        cascade="all, delete-orphan",
    )