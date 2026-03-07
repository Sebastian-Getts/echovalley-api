"""
Student schemas
"""
from typing import Optional
from datetime import datetime
from pydantic import BaseModel, Field


class StudentCreate(BaseModel):
    """Schema for creating a student"""
    student_id: str
    name: str
    grade: str  # 初一、初二、初三
    class_name: str = Field(alias="class", description="班级，如：1班")  # 1班

    class Config:
        populate_by_name = True


class StudentUpdate(BaseModel):
    """Schema for updating a student"""
    student_id: Optional[str] = None
    name: Optional[str] = None
    grade: Optional[str] = None
    class_name: Optional[str] = Field(None, alias="class", description="班级，如：1班")

    class Config:
        populate_by_name = True


class StudentResponse(BaseModel):
    """Schema for student response"""
    id: int
    student_id: str
    name: str
    grade: Optional[str] = None
    class_name: Optional[str] = Field(None, alias="class", description="班级，如：1班")
    created_at: Optional[str] = None

    class Config:
        from_attributes = True
        populate_by_name = True
