"""Genetic risk assessment and AI assistant schemas."""

from datetime import datetime
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, ConfigDict, Field


ParentStatusInput = Literal[
    "carrier",
    "affected",
    "non_carrier",
    "unknown",
    "Aa",
    "aa",
    "AA",
]


class GeneticCalculationRequest(BaseModel):
    patient_id: Optional[int] = None
    condition_key: str = Field(..., min_length=2, max_length=80)
    mother_status: ParentStatusInput
    father_status: ParentStatusInput
    save_assessment: bool = True
    notes: Optional[str] = ""


class PunnettCell(BaseModel):
    genotype: str
    phenotype: str
    probability_percent: float
    maternal_allele: str
    paternal_allele: str


class GeneticCalculationResponse(BaseModel):
    assessment_id: Optional[int] = None
    patient_id: Optional[int] = None
    condition_key: str
    condition_name: str
    gene: str
    inheritance_pattern: str
    supported_in_mvp: bool

    calculation_status: str  # "completed" | "insufficient_information" | "unsupported_future_model"
    mother_status_label: str
    father_status_label: str
    mother_genotype: str
    father_genotype: str

    affected_probability: Optional[float] = None
    carrier_probability: Optional[float] = None
    unaffected_non_carrier_probability: Optional[float] = None

    genotype_breakdown: Dict[str, float] = {}
    sex_stratified_summary: Dict[str, float] = {}
    punnett_square: List[List[PunnettCell]] = []
    maternal_alleles: List[str] = []
    paternal_alleles: List[str] = []

    missing_information: List[str] = []
    per_pregnancy_statement: str
    family_history_note: str
    assumptions_and_limitations: List[str]
    screening_options: List[str]
    clinical_summary: str
    disclaimer: str


class AssessmentSummaryResponse(BaseModel):
    id: int
    patient_id: int
    condition_key: str
    condition_name: str
    inheritance_pattern: str
    mother_status: str
    father_status: str
    mother_genotype: str
    father_genotype: str
    affected_probability: Optional[float] = None
    carrier_probability: Optional[float] = None
    unaffected_non_carrier_probability: Optional[float] = None
    status: str
    missing_information: str
    result_summary: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ReportGenerateRequest(BaseModel):
    patient_id: int
    assessment_id: Optional[int] = None


class AssistantQueryRequest(BaseModel):
    patient_id: Optional[int] = None
    question: str = Field(..., min_length=2, max_length=1000)


class AssistantReference(BaseModel):
    id: str
    title: str
    source: str
    year: str
    summary: str
    url: str


class AssistantQueryResponse(BaseModel):
    answer: str
    patient_context_used: Optional[str] = None
    citations: List[AssistantReference]
    is_demo_mode: bool = True
    llm_connected: bool = False
    rag_backend: str = "curated_reference_stub (ChromaDB + LLM integration planned)"
    clinical_notice: str
