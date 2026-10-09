"""
Answer record repository - Data access layer for answer records
"""
from typing import List, Optional, Dict, Any, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_

from app.repositories.base_repository import BaseRepository
from app.models.answer_record import AnswerRecord
from app.models.student import StudentUser
from app.models.question import Question
from app.models.practice_session import PracticeSession
from app.models.exam_paper import ExamPaper


class AnswerRecordRepository(BaseRepository[AnswerRecord]):
    """Answer record repository"""

    def __init__(self, db: Session):
        super().__init__(AnswerRecord, db)

    def search(
        self,
        skip: int = 0,
        limit: int = 100,
        question_id: Optional[int] = None,
        grade: Optional[str] = None,
        search: Optional[str] = None,
        mode: Optional[str] = None,
        question_type: Optional[str] = None,
        class_name: Optional[str] = None
    ) -> Tuple[List[Dict[str, Any]], int]:
        """
        Search answer records with filters and join student/question data
        Returns enriched data with student and question information
        """
        query = self.db.query(
            AnswerRecord,
            StudentUser,
            Question,
            PracticeSession,
            ExamPaper,
        ).join(
            StudentUser, AnswerRecord.user_id == StudentUser.id
        ).join(
            Question, AnswerRecord.question_id == Question.id
        ).join(
            PracticeSession, AnswerRecord.session_id == PracticeSession.id
        ).outerjoin(
            ExamPaper, PracticeSession.exam_paper_id == ExamPaper.id
        )

        # Apply filters
        conditions = []

        if question_id:
            conditions.append(AnswerRecord.question_id == question_id)

        if grade:
            # Convert grade format: "初一" -> 7, "初二" -> 8, "初三" -> 9
            grade_map = {"初一": 7, "初二": 8, "初三": 9}
            if grade in grade_map:
                conditions.append(StudentUser.grade == grade_map[grade])

        if search:
            # Search by student name or student_id
            search_conditions = [
                StudentUser.real_name.like(f"%{search}%"),
                StudentUser.student_id.like(f"%{search}%"),
                StudentUser.class_no.like(f"%{search}%")
            ]
            conditions.append(or_(*search_conditions))

        if class_name:
            conditions.append(StudentUser.class_no == class_name)

        if mode == "practice":
            conditions.append(PracticeSession.mode == 1)
        elif mode == "exam":
            conditions.append(PracticeSession.mode == 0)

        # Question type filter
        type_map = {
            "imitation": 1,
            "listening": 2,
            "answering": 3,
            "retelling": 4
        }
        if question_type and question_type in type_map:
            conditions.append(AnswerRecord.question_type == type_map[question_type])

        if conditions:
            query = query.filter(and_(*conditions))

        # Get total count
        total = query.count()

        # Apply pagination
        results = query.order_by(AnswerRecord.created_at.desc()).offset(skip).limit(limit).all()

        # Format results with enriched data
        import json
        items = []
        for answer_record, student, question, session, exam_paper in results:
            # Parse answer_detail and score_detail
            # answer_detail is a JSON array: [{audio_url, duration}, ...]
            audio_url = None
            if answer_record.answer_detail:
                try:
                    answer_data_parsed = json.loads(answer_record.answer_detail)
                    # answer_detail is an array, get first item's audio_url
                    if isinstance(answer_data_parsed, list) and len(answer_data_parsed) > 0:
                        audio_url = answer_data_parsed[0].get("audio_url")
                    elif isinstance(answer_data_parsed, dict):
                        audio_url = answer_data_parsed.get("audio_url")
                except:
                    pass
            
            score = None
            max_score = None
            grade_str = None
            if answer_record.score_detail:
                try:
                    score_data_parsed = json.loads(answer_record.score_detail)
                    score = score_data_parsed.get("score")
                    max_score = score_data_parsed.get("max_score")
                    if score is not None and max_score:
                        score_ratio = score / max_score * 100
                        if score_ratio >= 90:
                            grade_str = "优秀"
                        elif score_ratio >= 60:
                            grade_str = "及格"
                        else:
                            grade_str = "低分"
                except:
                    pass

            # Format grade display
            grade_display = None
            if student.grade:
                grade_map_reverse = {7: "初一", 8: "初二", 9: "初三"}
                grade_display = grade_map_reverse.get(student.grade)

            # Get all audio URLs from answer_detail array
            audio_urls = []
            if answer_record.answer_detail:
                try:
                    answer_data_parsed = json.loads(answer_record.answer_detail)
                    if isinstance(answer_data_parsed, list):
                        for item in answer_data_parsed:
                            if isinstance(item, dict) and item.get("audio_url"):
                                audio_urls.append(item["audio_url"])
                    elif isinstance(answer_data_parsed, dict) and answer_data_parsed.get("audio_url"):
                        audio_urls.append(answer_data_parsed["audio_url"])
                except:
                    pass

            # Convert question_type number to string
            type_map_reverse = {
                1: "imitation",
                2: "listening",
                3: "answering",
                4: "retelling"
            }
            question_type_str = type_map_reverse.get(answer_record.question_type, "")

            item = {
                "id": answer_record.id,
                "student_id": answer_record.user_id,
                "question_id": answer_record.question_id,
                "student_name": student.real_name or "",
                "student_student_id": student.student_id,
                "student_class": f"{grade_display}({student.grade}班)" if grade_display and student.grade else None,
                "question_title": question.title,
                "question_type": question_type_str,
                "mode": "exam" if session.mode == 0 else "practice",
                "exam_paper_id": session.exam_paper_id,
                "exam_paper_title": exam_paper.name if exam_paper else None,
                "score": float(score) if score is not None else None,
                "max_score": float(max_score) if max_score is not None else None,
                "grade": grade_str,
                "audio_url": audio_urls[0] if audio_urls else None,
                "audio_urls": audio_urls,  # All audio URLs for this answer
                "status": "graded" if score is not None else "submitted",
                "submitted_at": answer_record.created_at.isoformat() if answer_record.created_at else None
            }
            items.append(item)

        return items, total
