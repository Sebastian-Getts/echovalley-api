"""
Question model - main question table
"""
from sqlalchemy import Column, Integer, String, SmallInteger, Boolean, DateTime, JSON
from sqlalchemy.sql import func
from app.core.database import Base


class Question(Base):
    """Question model - main question table"""

    __tablename__ = "t_questions"

    id = Column(Integer, primary_key=True, autoincrement=True, index=True, comment="题目ID")
    question_type = Column(SmallInteger, nullable=False, comment="题型：1=模仿朗读, 2=信息获取, 3=信息转述及询问, 4=简短回答")
    usage_type = Column(SmallInteger, default=0, comment="题目用途：0=未指定, 1=专项练习, 2=试卷")
    difficulty = Column(SmallInteger, default=3, comment="难度等级 1-5")
    title = Column(String(200), nullable=False, comment="题目标题")
    content_json = Column(JSON, nullable=False, comment="题目内容和配置")
    is_active = Column(Boolean, default=True, comment="是否启用")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), comment="创建时间")
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), comment="更新时间")
