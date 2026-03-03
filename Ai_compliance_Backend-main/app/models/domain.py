from sqlalchemy import Column, String, Integer, Float, DateTime, Text, JSON, ForeignKey, func
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID
from pgvector.sqlalchemy import Vector
from app.core.database import Base
import uuid

class Document(Base):
    __tablename__ = "documents"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    doc_type = Column(String, index=True) # "plan" or "regulation"
    source_name = Column(String)
    metadata_json = Column(JSON, nullable=True) # Any other metadata
    created_at = Column(DateTime, server_default=func.now())

    chunks = relationship("DocumentChunk", back_populates="document", cascade="all, delete-orphan")

class DocumentChunk(Base):
    __tablename__ = "document_chunks"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    document_id = Column(UUID(as_uuid=True), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False)
    page = Column(Integer)
    section = Column(String, nullable=True)
    chunk_index = Column(Integer)
    text = Column(String)
    embedding = Column(Vector(384)) # sentence-transformers default gives dimension 384
    
    document = relationship("Document", back_populates="chunks")

class RuleCard(Base):
    __tablename__ = "rule_cards"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    document_id = Column(UUID(as_uuid=True), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False) # The regulation it came from
    rule_id = Column(String)
    requirement = Column(Text)
    severity = Column(String)
    effective_date = Column(String, nullable=True)
    applicability = Column(JSON, nullable=True)
    citation_source = Column(String)
    citation_page = Column(Integer)
    citation_quote = Column(Text)
    check_type = Column(String, default="llm_grounded")
    created_at = Column(DateTime, server_default=func.now())

    document = relationship("Document")

class ComplianceRun(Base):
    __tablename__ = "compliance_runs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    plan_document_id = Column(UUID(as_uuid=True), ForeignKey("documents.id"), nullable=False)
    run_timestamp = Column(DateTime, server_default=func.now())
    total_rules = Column(Integer, default=0)
    pass_count = Column(Integer, default=0)
    fail_count = Column(Integer, default=0)
    needs_review_count = Column(Integer, default=0)

    results = relationship("ComplianceResult", back_populates="run", cascade="all, delete-orphan")
    issues = relationship("ComplianceIssue", back_populates="run", cascade="all, delete-orphan")

class ComplianceResult(Base):
    __tablename__ = "compliance_results"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    run_id = Column(UUID(as_uuid=True), ForeignKey("compliance_runs.id", ondelete="CASCADE"), nullable=False)
    rule_id = Column(UUID(as_uuid=True), ForeignKey("rule_cards.id"))
    status = Column(String) # Pass, Fail, NeedsReview
    explanation = Column(Text)
    evidence_pointer = Column(JSON, nullable=True) # stores the evidence references

    run = relationship("ComplianceRun", back_populates="results")
    rule = relationship("RuleCard")

class ComplianceIssue(Base):
    __tablename__ = "compliance_issues"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    run_id = Column(UUID(as_uuid=True), ForeignKey("compliance_runs.id", ondelete="CASCADE"), nullable=False)
    rule_id = Column(UUID(as_uuid=True), ForeignKey("rule_cards.id"))
    status = Column(String, default="Open") # Open, In progress, Resolved
    severity = Column(String)
    explanation = Column(Text)
    evidence_pointer = Column(JSON, nullable=True)
    owner = Column(String, nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    run = relationship("ComplianceRun", back_populates="issues")
