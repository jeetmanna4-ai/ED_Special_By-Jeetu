from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class KnowledgeDocumentRecord(BaseModel):
    pdf_number: int
    doc_id: str
    title: str
    author: str = "Unknown"
    filename: str
    file_sha256: str
    total_pages: int
    analyzed_pages: int
    short_text_pages: List[int] = Field(default_factory=list)
    blank_or_unreadable_pages: List[int] = Field(default_factory=list)
    chapters: List[Dict[str, object]] = Field(default_factory=list)
    visual_inspected: bool = False
    limitations: List[str] = Field(default_factory=list)
    ingested_at: str


class KnowledgeTopicEntry(BaseModel):
    entry_id: str
    pdf_number: int
    source_pdf: str
    chapter: str
    topic: str
    subtopic: str
    page_numbers: List[int] = Field(default_factory=list)
    concepts_definitions: str
    construction_principles: str
    methods: List[Dict[str, object]] = Field(default_factory=list)
    step_by_step_procedures: List[str] = Field(default_factory=list)
    formulas: List[str] = Field(default_factory=list)
    geometrical_relationships: List[str] = Field(default_factory=list)
    worked_examples: List[Dict[str, object]] = Field(default_factory=list)
    diagram_inspection_notes: List[str] = Field(default_factory=list)
    common_mistakes: List[str] = Field(default_factory=list)
    verification_methods: List[str] = Field(default_factory=list)
    interpretation_patterns: List[str] = Field(default_factory=list)


class KnowledgeChunk(BaseModel):
    chunk_id: str
    pdf_number: int
    source_pdf: str
    page: int
    chapter: str
    topic: str
    chunk_type: str = "textbook_page"
    text: str
    keywords: List[str] = Field(default_factory=list)


class KnowledgeIngestionReport(BaseModel):
    pdf_number: int
    status_banner: str
    pdf_name: str
    total_pages: int
    pages_analyzed: int
    pages_requiring_inspection: List[int] = Field(default_factory=list)
    topics_identified: List[str] = Field(default_factory=list)
    construction_methods_extracted: List[str] = Field(default_factory=list)
    formulas_identified: List[str] = Field(default_factory=list)
    diagrams_inspected: int = 0
    knowledge_stored: bool = True
    limitations: List[str] = Field(default_factory=list)
    total_documents_in_repository: int = 1
