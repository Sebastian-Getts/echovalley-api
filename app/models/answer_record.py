"""
Answer Record model - for storing student answer records
"""
from sqlalchemy import Column, Integer, Text, ForeignKey, SmallInteger, DateTime
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base


class AnswerRecord(Base):
    """Answer record model"""

    __tablename__ = "t_answer_records"

    id = Column(Integer, primary_key=True, autoincrement=True, index=True, comment="记录ID")
    session_id = Column(Integer, ForeignKey("t_practice_sessions.id"), nullable=False, index=True, comment="会话ID")
    user_id = Column(Integer, ForeignKey("t_students.id"), nullable=False, index=True, comment="学生ID")
    question_id = Column(Integer, ForeignKey("t_questions.id"), nullable=False, index=True, comment="题目ID")
    question_type = Column(SmallInteger, nullable=False, comment="题型")
    answer_detail = Column(Text, nullable=True, comment="学生录音URL详情")
    score_detail = Column(Text, nullable=True, comment="得分详情")
    time_used = Column(Integer, nullable=True, comment="用时（秒）")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), comment="创建时间")
    updated_at = Column(DateTime(timezone=True), nullable=True, onupdate=func.now(), comment="更新时间")

    # Relationships
    session = relationship("PracticeSession", backref="answer_records")
    user = relationship("StudentUser", backref="answer_records")
    question = relationship("Question", backref="answer_records")


