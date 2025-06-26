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

class WorkerState(TypedDict):
    step: Step
    completed_sections: Annotated[list, operator.add]

class State(TypedDict):
    query: str
    category: str
    query_type: QueryType
    tables: list[str]
    columns: list[str]
    sql_query: str
    sql_query_result: dict
    answer: str
    role: str
    plan: QueryPlan
    sections: List[Section]
    completed_sections: Annotated[list, operator.add]
    complete_context: str
    db_context: str
    db_data: str
    graph: str
    further_questions: str
    is_valid: bool
    error: str | None