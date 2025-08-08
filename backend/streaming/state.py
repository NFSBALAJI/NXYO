import operator
from typing import List, Literal, Annotated

from pydantic import BaseModel, Field
from typing_extensions import TypedDict

class Category(BaseModel):
    step: Literal["LAW_KPI","GENERAL"] = Field(description="The category of the query")

class QueryType(BaseModel):
    type: Literal['DATABASE','ANALYSIS', 'REPORT'] = Field(description="The type of the query")

class FirmRole(BaseModel):
    role: Literal["CEO","CMO","COO"] = Field(description="The role of the person in the law firm")

class Step(BaseModel):
    description: str = Field(description="Description of the step")

class QueryPlan(BaseModel):
    steps: List[Step] = Field(description="List of steps in the query plan")

class Section(BaseModel):
    description: str = Field(description="Description of the section")
    name: str = Field(description="Name of the section")

class AnalysisStep(BaseModel):
    step_id: int = Field(description="Unique identifier for the step")
    step_type: Literal["database", "web_search", "calculation", "synthesis"] = Field(description="Type of analysis step")
    description: str = Field(description="Description of what this step does")
    tools_needed: List[str] = Field(description="List of tools required for this step")
    dependencies: List[int] = Field(description="List of step IDs this step depends on", default=[])
    expected_output: str = Field(description="Expected output from this step")

class AnalysisPlan(BaseModel):
    plan_id: str = Field(description="Unique identifier for the analysis plan")
    steps: List[AnalysisStep] = Field(description="List of analysis steps")
    parallel_groups: List[List[int]] = Field(description="Groups of step IDs that can run in parallel")
    synthesis_requirements: str = Field(description="Requirements for final synthesis")
    final_deliverable: str = Field(description="Description of final expected deliverable")

class WorkerState(TypedDict):
    step: Step
    completed_sections: Annotated[list, operator.add]

class State(TypedDict):
    query: str
    thread_id: str  # Add thread_id for WebSocket progress updates
    user_id: str  # Add user_id for user-specific pool access
    category: str
    query_type: QueryType
    tables: list[str]
    columns: list[str]
    sql_query: str
    sql_query_result: dict
    answer: str
    role: str
    sections: List[Section]
    complete_context: str
    db_context: str
    db_data: str
    graph: str
    further_questions: str
    is_valid: bool
    error: str | None
    database_considerations_met: str
    validation_reason: str | None
    validation_retry_count: int
    # Analysis workflow fields
    analysis_plan: AnalysisPlan | None
    parallel_execution_groups: List[dict]
    group_execution_results: dict
    analysis_synthesis: str | None
    current_step_index: int
    analysis_context: dict
    # Terminology enhancement fields
    enhanced_query: str
    detected_terms: List[dict]
    context_additions: List[dict]
    query_confidence_score: float
    enhancement_summary: dict
    simple_plan: str
    abbreviations_expanded: bool
    abbreviations_expanded_query: str
    