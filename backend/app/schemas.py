# -*- coding: utf-8 -*-
"""请求/响应模型与异常结构。"""
from typing import Optional

from pydantic import BaseModel, Field


class RegisterIn(BaseModel):
    username: str = Field(..., min_length=3, max_length=24)
    password: str = Field(..., min_length=6, max_length=32)
    name: str = Field("", max_length=24)
    student_no: str = Field("", max_length=20)


class LoginIn(BaseModel):
    username: str
    password: str


class SearchIn(BaseModel):
    query: str = Field(..., min_length=1, max_length=200)
    top_k: int = Field(5, ge=1, le=20)
    mode: str = Field("hybrid", pattern="^(keyword|vector|hybrid)$")
    category: Optional[str] = None


class QAIn(BaseModel):
    question: str = Field(..., min_length=1, max_length=300)
    top_k: int = Field(5, ge=1, le=10)
    mode: str = Field("hybrid", pattern="^(keyword|vector|hybrid)$")
    use_llm: bool = True
    temperature: float = Field(0.2, ge=0.0, le=1.0)


class EvalIn(BaseModel):
    modes: list = ["keyword", "vector", "hybrid"]


class APIError(Exception):
    def __init__(self, code: int, message: str):
        self.code, self.message = code, message
