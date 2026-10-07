"""
Exam Paper service - Business logic layer for exam papers
"""
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from decimal import Decimal

from app.repositories.exam_paper_repository import ExamPaperRepository
from app.repositories.paper_question_repository import PaperQuestionRepository
from app.repositories.question_repository import QuestionRepository
from app.core.constants import (
    PAPER_CATEGORIES,
    QUESTION_TYPE_MAX_SCORE,
    PAPER_TOTAL_SCORE,
)
from app.core.exceptions import NotFoundException, BadRequestException
from app.models.exam_paper import ExamPaper


class ExamPaperService:
    """Exam Paper service"""

    def __init__(self, db: Session):
        self.exam_paper_repository = ExamPaperRepository(db)
        self.paper_question_repository = PaperQuestionRepository(db)
        self.question_repository = QuestionRepository(db)
        self.db = db

    def create_exam_paper(self, exam_paper_data: Dict[str, Any], created_by: Optional[int] = None) -> Dict[str, Any]:
        """Create a new exam paper.

        Section scores are fixed by the zhongkao oral exam specification and
        defined in app.core.constants.QUESTION_TYPE_MAX_SCORE, so callers no
        longer pass ``total_score`` or per-section ``score``. ``section_config``
        is reduced to ``{sectionN: {count: N}}`` for each section that the
        paper uses.
        """
        section_config = exam_paper_data.get("section_config")
        if not section_config or not isinstance(section_config, dict):
            raise BadRequestException("section_config 必须是有效的JSON对象")

        normalized_section_config: Dict[str, Dict[str, int]] = {}
        for section_key in ["section1", "section2", "section3", "section4"]:
            if section_key not in section_config:
                continue
            section_data = section_config[section_key]
            if not isinstance(section_data, dict):
                raise BadRequestException(f"{section_key} 必须是对象")
            if "score" in section_data:
                raise BadRequestException(
                    f"{section_key} 不接受 score 字段；题型分值由后端常量决定，仅保留 count"
                )
            if "count" not in section_data:
                raise BadRequestException(f"{section_key} 必须包含 count 字段")
            count = section_data["count"]
            if not isinstance(count, int) or count < 0:
                raise BadRequestException(f"{section_key}.count 必须是非负整数")
            normalized_section_config[section_key] = {"count": count}

        paper_data = {
            "name": exam_paper_data["name"],
            "description": exam_paper_data.get("description"),
            "category": self._normalize_category(exam_paper_data.get("category")),
            "section_config": normalized_section_config,
            "time_limit": exam_paper_data.get("time_limit", 1200),
            "total_score": int(PAPER_TOTAL_SCORE),
            "is_active": True,
            "created_by": created_by
        }

        exam_paper = self.exam_paper_repository.create(paper_data)

        return self._format_exam_paper(exam_paper)

    @staticmethod
    def _normalize_category(value: Optional[str]) -> Optional[str]:
        """Validate the category against PAPER_CATEGORIES; empty means unset."""
        if value is None:
            return None
        cleaned = str(value).strip()
        if not cleaned:
            return None
        if cleaned not in PAPER_CATEGORIES:
            raise BadRequestException(
                f"试卷分类无效：{cleaned}；可选值 {', '.join(PAPER_CATEGORIES.keys())}"
            )
        return cleaned

    def get_exam_papers(
        self,
        skip: int = 0,
        limit: int = 10,
        is_active: Optional[bool] = None
    ) -> Dict[str, Any]:
        """Get exam paper list with filters"""
        filters = {}
        if is_active is not None:
            filters["is_active"] = is_active

        items = self.exam_paper_repository.get_all(
            skip=skip,
            limit=limit,
            filters=filters,
            order_by=[self.exam_paper_repository.model.created_at.desc()]
        )
        total = self.exam_paper_repository.count(filters)

        # Format response data
        formatted_items = []
        for paper in items:
            formatted_items.append({
                "id": paper.id,
                "name": paper.name,
                "description": paper.description,
                "category": paper.category,
                "section_config": paper.section_config,
                "time_limit": paper.time_limit,
                "total_score": paper.total_score,
                "is_active": paper.is_active,
                "created_by": paper.created_by,
                "created_at": paper.created_at.isoformat() if paper.created_at else None,
                "updated_at": paper.updated_at.isoformat() if paper.updated_at else None
            })

        return {
            "total": total,
            "items": formatted_items
        }

    def _format_exam_paper(self, exam_paper: ExamPaper) -> Dict[str, Any]:
        """Build the response dict for a single exam paper."""
        return {
            "id": exam_paper.id,
            "name": exam_paper.name,
            "description": exam_paper.description,
            "category": exam_paper.category,
            "section_config": exam_paper.section_config,
            "time_limit": exam_paper.time_limit,
            "total_score": exam_paper.total_score,
            "is_active": exam_paper.is_active,
            "created_by": exam_paper.created_by,
            "created_at": exam_paper.created_at.isoformat() if exam_paper.created_at else None,
            "updated_at": exam_paper.updated_at.isoformat() if exam_paper.updated_at else None
        }

    def get_exam_paper(self, paper_id: int) -> Dict[str, Any]:
        """Get a single exam paper by ID"""
        paper = self.exam_paper_repository.get(paper_id)
        if not paper:
            raise NotFoundException("试卷不存在")

        # Get paper questions
        paper_questions = self.paper_question_repository.get_by_paper_id(paper_id)
        
        # Format questions
        questions_info = []
        for pq in paper_questions:
            question = self.question_repository.get(pq.question_id)
            if question:
                type_map = {1: "imitation", 2: "listening", 3: "answering", 4: "retelling"}
                type_str = type_map.get(question.question_type, "unknown")
                difficulty_float = (question.difficulty - 1) / 4.0 if question.difficulty else 0.0
                
                questions_info.append({
                    "paper_question_id": pq.id,
                    "question_id": question.id,
                    "question_title": question.title,
                    "question_type": type_str,
                    "section": pq.section,
                    "order_num": pq.order_num,
                    "max_score": float(pq.max_score),
                    "difficulty": difficulty_float
                })

        return {
            "id": paper.id,
            "name": paper.name,
            "description": paper.description,
            "category": paper.category,
            "section_config": paper.section_config,
            "time_limit": paper.time_limit,
            "total_score": paper.total_score,
            "is_active": paper.is_active,
            "created_by": paper.created_by,
            "created_at": paper.created_at.isoformat() if paper.created_at else None,
            "updated_at": paper.updated_at.isoformat() if paper.updated_at else None,
            "questions": questions_info
        }

    def create_paper_question(self, paper_question_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a paper question relationship.

        ``max_score`` is fixed per question type by the zhongkao oral exam
        specification and read from app.core.constants.QUESTION_TYPE_MAX_SCORE.
        Callers may still pass ``max_score`` for backwards compatibility, but
        the value is ignored.
        """
        # Validate paper exists
        paper = self.exam_paper_repository.get(paper_question_data["paper_id"])
        if not paper:
            raise NotFoundException("试卷不存在")

        # Validate question exists
        question = self.question_repository.get(paper_question_data["question_id"])
        if not question:
            raise NotFoundException("题目不存在")

        # Validate question_type matches
        expected_question_type = paper_question_data.get("question_type")
        if question.question_type != expected_question_type:
            raise BadRequestException(f"题目题型（{question.question_type}）与指定的题型（{expected_question_type}）不匹配")

        if expected_question_type not in QUESTION_TYPE_MAX_SCORE:
            raise BadRequestException(f"未知题型: {expected_question_type}")

        # Create paper question
        pq_data = {
            "paper_id": paper_question_data["paper_id"],
            "question_id": paper_question_data["question_id"],
            "question_type": paper_question_data["question_type"],
            "section": paper_question_data["section"],
            "order_num": paper_question_data["order_num"],
            "max_score": Decimal(str(QUESTION_TYPE_MAX_SCORE[expected_question_type]))
        }

        paper_question = self.paper_question_repository.create(pq_data)

        # Format response
        return {
            "id": paper_question.id,
            "paper_id": paper_question.paper_id,
            "question_id": paper_question.question_id,
            "question_type": paper_question.question_type,
            "section": paper_question.section,
            "order_num": paper_question.order_num,
            "max_score": float(paper_question.max_score),
            "created_at": paper_question.created_at.isoformat() if paper_question.created_at else None,
            "updated_at": paper_question.updated_at.isoformat() if paper_question.updated_at else None
        }

