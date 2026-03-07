"""
Paper Question model - for exam paper and question relationships
"""
from sqlalchemy import Column, BigInteger, SmallInteger, Integer, Numeric, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base


class PaperQuestion(Base):
    """Paper question relationship model"""

    __tablename__ = "t_paper_questions"

    id = Column(Integer, primary_key=True, autoincrement=True, index=True, comment="关系ID")
    paper_id = Column(Integer, ForeignKey("t_exam_papers.id"), nullable=False, index=True, comment="试卷ID")
    question_id = Column(Integer, ForeignKey("t_questions.id"), nullable=False, index=True, comment="题目ID")
    question_type = Column(SmallInteger, nullable=False, comment="题型")
    section = Column(SmallInteger, nullable=False, comment="试卷部分（1-4对应4种题型）")
    order_num = Column(Integer, nullable=False, comment="在section中的顺序")
    max_score = Column(Numeric(5, 2), nullable=False, comment="该题分值")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), comment="创建时间")
    updated_at = Column(DateTime(timezone=True), nullable=True, onupdate=func.now(), comment="更新时间")

    # Relationships
    exam_paper = relationship("ExamPaper", back_populates="paper_questions")
    question = relationship("Question", backref="paper_questions")


