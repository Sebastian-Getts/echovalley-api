"""
Practice Session model - for student practice sessions
"""
from sqlalchemy import Column, BigInteger, SmallInteger, Numeric, Integer, DateTime, ForeignKey, JSON, Text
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
    total_score = Column(Numeric(5, 2), default=0.0, comment="总分（评分完成时聚合写入）")
    total_time_spent = Column(Integer, default=0, comment="已用总时间（秒）")
    status = Column(SmallInteger, default=0, comment="0=进行中, 1=已完成")
    grading_status = Column(SmallInteger, default=0, comment="0=未评分;1=评分中;2=评分完成(未发布);3=已发布;4=已撤回")
    overall_feedback = Column(Text, nullable=True, comment="整卷评语")
    graded_at = Column(DateTime(timezone=True), nullable=True, comment="评分完成时间")
    released_at = Column(DateTime(timezone=True), nullable=True, comment="发布时间")
    graded_by = Column(Integer, ForeignKey("t_users.id"), nullable=True, comment="最后评分人 user_id")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), comment="创建时间")
    updated_at = Column(DateTime(timezone=True), nullable=True, onupdate=func.now(), comment="更新时间")

    # Relationships
    user = relationship("StudentUser", backref="practice_sessions")
    exam_paper = relationship("ExamPaper", back_populates="practice_sessions")

