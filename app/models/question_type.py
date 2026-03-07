"""
Question Type model - for managing question types
"""
from sqlalchemy import Column, Integer, String, Text, DateTime, SmallInteger
from sqlalchemy.sql import func
from app.core.database import Base


class QuestionType(Base):
    """Question Type model"""

    __tablename__ = "t_question_types"

    id = Column(Integer, primary_key=True, index=True, comment="题型ID")
    type_code = Column(String(50), unique=True, nullable=False, index=True, comment="题型代码")
    type_name = Column(String(100), nullable=False, comment="题型名称")
    score = Column(SmallInteger, default=0, comment="默认分值")
    section_counts = Column(SmallInteger, default=0, comment="题组数量")
    preface_text = Column(Text, nullable=True, comment="题目前置文本")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), comment="创建时间")
    updated_at = Column(DateTime(timezone=True), nullable=True, onupdate=func.now(), comment="更新时间")

