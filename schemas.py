from typing import Literal
from pydantic import BaseModel, Field


class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=100)
    priority: Literal["low", "medium", "high"]


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=600)


class AskResponse(BaseModel):
    answer: str
