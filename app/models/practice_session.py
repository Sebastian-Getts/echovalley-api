"""
Practice Session model - for student practice sessions
"""
from sqlalchemy import Column, BigInteger, SmallInteger, Numeric, Integer, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base


class PracticeSession(Base):
    """Practice session model"""

    __tablename__ = "t_practice_sessions"

    id = Column(Integer, primary_key=True, autoincrement=True, index=True, comment="会话ID")
    user_id = Column(Integer, ForeignKey("t_students.id"), nullable=False, index=True, comment="学生ID")
    mode = Column(SmallInteger, nullable=False, comment="0=模拟考试, 1=专项练习")
    exam_paper_id = Column(Integer, ForeignKey("t_exam_papers.id"), nullable=True, index=True, comment="试卷ID（模拟考试时使用）")
    total_score = Column(Numeric(5, 2), default=0.0, comment="总分")
    total_time_spent = Column(Integer, default=0, comment="已用总时间（秒）")
    status = Column(SmallInteger, default=1, comment="1=进行中, 2=已完成")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), comment="创建时间")
    updated_at = Column(DateTime(timezone=True), nullable=True, onupdate=func.now(), comment="更新时间")

    # Relationships
    user = relationship("StudentUser", backref="practice_sessions")
    exam_paper = relationship("ExamPaper", back_populates="practice_sessions")


