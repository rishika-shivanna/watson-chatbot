import uuid
from sqlalchemy import Column, String, Text
from sqlalchemy.dialects.postgresql import UUID
from pgvector.sqlalchemy import Vector
from backend.db import Base

class CourseChunk(Base):
    __tablename__ = "course_chunks"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title = Column(Text)
    category = Column(Text)
    dates = Column(Text)
    delivery_mode = Column(Text)
    registration_status = Column(Text)
    description = Column(Text)
    source_url = Column(Text)
    chunk_text = Column(Text, nullable=False)
    embedding = Column(Vector(1536))