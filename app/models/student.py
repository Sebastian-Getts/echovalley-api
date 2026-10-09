"""
Student User model - for students who use the app
"""
from sqlalchemy import Column, Integer, String, DateTime, SmallInteger
from sqlalchemy.sql import func
from app.core.database import Base


class StudentUser(Base):
    """Student user model - uses t_students table"""

    __tablename__ = "t_students"

    id = Column(Integer, primary_key=True, autoincrement=True, index=True, comment="ID")
    student_id = Column(String(50), unique=True, index=True, nullable=False, comment="学号")
    password_hash = Column(String(255), nullable=False, comment="密码哈希")
    real_name = Column(String(50), nullable=True, comment="真实姓名")
    grade = Column(SmallInteger, nullable=True, comment="年级（7-9）")
    class_no = Column(String(32), nullable=True, index=True, comment="班级，如：1班")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), comment="开始时间")
    updated_at = Column(DateTime(timezone=True), onupdate=func.now(), comment="更新时间")
