"""
Exam Paper model - for exam papers
"""
from sqlalchemy import Column, BigInteger, String, Text, Integer, Boolean, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base


class ExamPaper(Base):
    """Exam paper model"""

    __tablename__ = "t_exam_papers"

    id = Column(Integer, primary_key=True, autoincrement=True, index=True, comment="试卷ID")
    name = Column(String(100), nullable=False, comment="试卷名称")
    description = Column(Text, nullable=True, comment="试卷描述")
    category = Column(String(32), nullable=True, index=True, comment="分类（unit_test/stage_test/mock_exam）")
    section_config = Column(JSON, nullable=False, comment="各题型配置（题数、分值）")
    time_limit = Column(Integer, default=1200, comment="时间限制（秒）")
    total_score = Column(Integer, default=100, comment="试卷总分")
    is_active = Column(Boolean, default=True, comment="是否启用")
    created_by = Column(Integer, ForeignKey("t_users.id"), nullable=True, comment="创建者ID")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), comment="创建时间")
    updated_at = Column(DateTime(timezone=True), nullable=True, onupdate=func.now(), comment="更新时间")

    # Relationships
    creator = relationship("User", backref="created_exam_papers")
    paper_questions = relationship("PaperQuestion", back_populates="exam_paper", cascade="all, delete-orphan")
    practice_sessions = relationship("PracticeSession", back_populates="exam_paper")


