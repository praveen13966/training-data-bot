"""
Core data models.

Source: PDF Step 3 "The Factory Blueprints (Core Data Models)", Listings 29-40.
Every field below is taken verbatim from the PDF's class listings. Fields the
PDF's later usage (Step 4/5 examples) also require but that are not part of
the class body it printed (e.g. `Document.source_chunk_id` used in Listing 32
step 4, `TextChunk`/`Document` extras used by loaders) are added as
Assumption (from missing detail) and marked inline.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


# --------------------------------------------------------------------------
# Listing 29: BaseEntity (The Master Template)
# --------------------------------------------------------------------------
class BaseEntity(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: Optional[datetime] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


# --------------------------------------------------------------------------
# Listing (25.1): DocumentType - "What Kind of Files Can We Handle?"
# --------------------------------------------------------------------------
class DocumentType(str, Enum):
    PDF = "pdf"
    DOCX = "docx"
    TXT = "txt"
    MD = "md"
    HTML = "html"
    JSON = "json"
    CSV = "csv"
    URL = "url"


# --------------------------------------------------------------------------
# TaskType - "What Jobs Can Our Robots Do?"
# --------------------------------------------------------------------------
class TaskType(str, Enum):
    QA_GENERATION = "qa_generation"
    CLASSIFICATION = "classification"
    SUMMARIZATION = "summarization"
    NER = "named_entity_recognition"
    RED_TEAMING = "red_teaming"
    INSTRUCTION_RESPONSE = "instruction_response"


# --------------------------------------------------------------------------
# QualityMetric - "How Do We Check If Work is Good?"
# --------------------------------------------------------------------------
class QualityMetric(str, Enum):
    TOXICITY = "toxicity"
    BIAS = "bias"
    DIVERSITY = "diversity"
    COHERENCE = "coherence"
    RELEVANCE = "relevance"


# --------------------------------------------------------------------------
# Assumption (from missing detail): `ProcessingJob.status` is typed as
# `ProcessingStatus` in Listing "The Operations Family" but the PDF never
# defines this enum's members. A minimal lifecycle enum is added, matching
# the pizza-delivery analogy used in the PDF ("Status: Out for Delivery").
# --------------------------------------------------------------------------
class ProcessingStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


# Assumption (from missing detail): Step 4/Listing 22 references
# `ExportFormat.JSONL` but the enum itself is never printed in the PDF.
class ExportFormat(str, Enum):
    JSONL = "jsonl"
    JSON = "json"
    CSV = "csv"


# --------------------------------------------------------------------------
# Listing 26.1: Document - The Original Source
# --------------------------------------------------------------------------
class Document(BaseEntity):
    title: str
    content: str
    source: str
    doc_type: DocumentType
    word_count: int
    char_count: int = 0  # Assumption (from missing detail): not computed in
    # the PDF's own listing snippets, defaulted so callers that don't set it
    # (e.g. Step 4/5 examples, which never pass char_count) still validate.


# --------------------------------------------------------------------------
# Listing 26.2: TextChunk - The Bite-Sized Pieces
# --------------------------------------------------------------------------
class TextChunk(BaseEntity):
    document_id: UUID
    content: str
    start_index: int
    end_index: int
    chunk_index: int
    token_count: int


# --------------------------------------------------------------------------
# Listing 27.1: TaskTemplate - The Recipe Card
# --------------------------------------------------------------------------
class TaskTemplate(BaseEntity):
    name: str
    task_type: TaskType
    description: str
    prompt_template: str
    parameters: dict


# --------------------------------------------------------------------------
# Listing 27.2: TaskResult - The Finished Product
# --------------------------------------------------------------------------
class TaskResult(BaseEntity):
    task_id: UUID
    input_chunk_id: UUID
    output: str
    confidence: float
    quality_scores: dict
    processing_time: float


# --------------------------------------------------------------------------
# Listing 28.1: TrainingExample - One Perfect Learning Item
# --------------------------------------------------------------------------
class TrainingExample(BaseEntity):
    input_text: str
    output_text: str
    task_type: TaskType
    source_document_id: UUID
    quality_scores: dict
    # Assumption (from missing detail): Step 3's own worked example
    # (Listing "Step 4: Training Example Creation") passes
    # `source_chunk_id=` even though the class listing omits it. Added as
    # optional so both the class definition and the worked example are
    # satisfied.
    source_chunk_id: Optional[UUID] = None


# --------------------------------------------------------------------------
# Listing 28.2: Dataset - A Complete Collection
# --------------------------------------------------------------------------
class Dataset(BaseEntity):
    name: str
    description: str
    examples: List[TrainingExample] = Field(default_factory=list)
    total_examples: int = 0
    train_split: float = 0.8
    validation_split: float = 0.1
    test_split: float = 0.1


# --------------------------------------------------------------------------
# Listing "QualityReport - The Report Card"
# --------------------------------------------------------------------------
class QualityReport(BaseEntity):
    target_id: UUID
    overall_score: float
    passed: bool
    metric_scores: dict
    issues: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)


# --------------------------------------------------------------------------
# Listing "ProcessingJob - The Work Order"
# --------------------------------------------------------------------------
class ProcessingJob(BaseEntity):
    name: str
    job_type: str
    status: ProcessingStatus
    total_items: int
    processed_items: int = 0
    started_at: datetime = Field(default_factory=datetime.utcnow)
    estimated_completion: Optional[datetime] = None
