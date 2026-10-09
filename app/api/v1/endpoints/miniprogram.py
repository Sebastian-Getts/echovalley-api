"""
MiniProgram endpoints - for WeChat mini-program
"""
import json
from typing import List, Optional, Dict
from fastapi import APIRouter, HTTPException, status, Depends, Header, Query, UploadFile, File
from sqlalchemy.orm import Session
from sqlalchemy import func, or_
from pydantic import BaseModel
from datetime import datetime, timedelta

from app.core.database import get_db
from app.models.student import StudentUser
from app.models.question import Question
from app.models.question_type import QuestionType
from app.models.exam_paper import ExamPaper
from app.models.paper_question import PaperQuestion
from app.models.answer_record import AnswerRecord
from app.models.practice_session import PracticeSession
from app.schemas.question import QuestionResponse
from app.core.security import verify_password, get_password_hash
from app.services.storage_service import StorageService

router = APIRouter()


def get_current_student(
    authorization: Optional[str] = Header(None),
    db: Session = Depends(get_db)
) -> StudentUser:
    """Get current authenticated student from token"""
    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization header missing"
        )
    
    # Extract token from "Bearer <token>" format
    try:
        scheme, token = authorization.split()
        if scheme.lower() != "bearer":
            raise ValueError("Invalid scheme")
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authorization header format"
        )
    
    # Simple token format: "student_{id}"
    if not token.startswith("student_"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token format"
        )
    
    try:
        student_id = int(token.replace("student_", ""))
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token"
        )
    
    student = db.query(StudentUser).filter(StudentUser.id == student_id).first()
    if not student:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Student not found"
        )
    
    return student


class StudentLoginRequest(BaseModel):
    """Student login request"""
    username: str
    password: str


class StudentLoginResponse(BaseModel):
    """Student login response"""
    success: bool
    message: str
    student_id: Optional[str] = None  # 外部学号
    student_db_id: Optional[int] = None  # 数据库整数ID（用于API调用）
    name: Optional[str] = None
    token: Optional[str] = None


@router.post("/login", response_model=StudentLoginResponse)
async def student_login(
    login_data: StudentLoginRequest,
    db: Session = Depends(get_db),
):
    """Student login endpoint for mini-program"""
    # 查找学生（使用student_id或real_name作为username）
    student = db.query(StudentUser).filter(
        (StudentUser.student_id == login_data.username) | (StudentUser.real_name == login_data.username)
    ).first()
    
    if not student:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password"
        )
    
    # 简单的密码验证（实际项目中应该使用更安全的方式）
    # 这里为了兼容小程序现有的登录逻辑，使用硬编码的密码验证
    valid_password = "1004"
    if login_data.password != valid_password:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password"
        )
    
    return {
        "success": True,
        "message": "Login successful",
        "student_id": student.student_id,
        "student_db_id": student.id,
        "name": student.real_name or "",
        "token": f"student_{student.id}",
    }


@router.get("/practice/modules", response_model=List[dict])
async def get_practice_modules(
    db: Session = Depends(get_db),
    current_student: StudentUser = Depends(get_current_student),
):
    """
    Get practice modules for mini-program
    
    返回固定的4个练习模块（从 t_question_types 表获取）：
    1. 模仿朗读 (imitation_reading)
    2. 听选信息 (listening_selection)
    3. 回答问题 (question_answering)
    4. 短文复述及提问 (passage_retelling)
    
    每个模块的题目数量从 t_questions 表统计：
    - question_type: 对应题型的 id
    - usage_type: 1 (专项练习)
    - is_active: True (启用状态)
    """
    # 获取所有题目类型（固定4个题型）
    question_types = db.query(QuestionType).order_by(QuestionType.id).all()
    
    if not question_types:
        # 如果没有题型数据，返回空数组
        return []
    
    modules = []
    for qtype in question_types:
        # 统计该类型的题目数量
        # 查询条件：
        # - question_type == qtype.id: 匹配题型
        # - usage_type == 1: 专项练习（非试卷）
        # - is_active == True: 启用状态
        
        # 调试：先查询所有符合条件的题目
        # 注意：MySQL 中 Boolean 可能存储为 1/0，使用 or_ 同时匹配 True 和 1
        all_questions = db.query(Question).filter(
            Question.question_type == qtype.id,
            Question.usage_type == 1,
            or_(Question.is_active.is_(True), Question.is_active == 1)  # 兼容 True 和 1
        ).all()
        
        # 调试日志
        print(f"[Practice Modules] 题型 {qtype.id} ({qtype.type_code}):")
        print(f"  - 查询条件: question_type={qtype.id}, usage_type=1, is_active=True")
        print(f"  - 找到题目数量: {len(all_questions)}")
        
        # 如果数量为0，进一步调试
        if len(all_questions) == 0:
            # 检查是否有该题型的题目（不限制 usage_type 和 is_active）
            total_count = db.query(Question).filter(
                Question.question_type == qtype.id
            ).count()
            print(f"  - 该题型总题目数（不限条件）: {total_count}")
            
            # 检查 usage_type=1 的题目
            usage_type_count = db.query(Question).filter(
                Question.question_type == qtype.id,
                Question.usage_type == 1
            ).count()
            print(f"  - usage_type=1 的题目数: {usage_type_count}")
            
            # 检查 is_active 的题目（兼容 True 和 1）
            active_count = db.query(Question).filter(
                Question.question_type == qtype.id,
                or_(Question.is_active.is_(True), Question.is_active == 1)
            ).count()
            print(f"  - is_active=True/1 的题目数: {active_count}")
            
            # 检查所有字段的题目详情
            all_type_questions = db.query(Question).filter(
                Question.question_type == qtype.id
            ).all()
            for q in all_type_questions[:5]:  # 只显示前5条
                print(f"  - 题目 id={q.id}: usage_type={q.usage_type}, is_active={q.is_active}")
        
        count = len(all_questions)
        
        # 确保 count 是整数类型
        count = int(count) if count is not None else 0
        
        module_data = {
            "id": int(qtype.id),
            "title": str(qtype.type_name),  # 从 t_question_types.type_name 获取
            "type_code": str(qtype.type_code),  # 从 t_question_types.type_code 获取
            "count": count,  # 从 t_questions 表统计得出
        }
        
        print(f"  - 返回数据: {module_data}")
        modules.append(module_data)
    
    return modules


@router.get("/practice/questions", response_model=List[QuestionResponse])
async def get_practice_questions(
    question_type_id: Optional[int] = None,
    difficulty: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_student: StudentUser = Depends(get_current_student),
):
    """Get practice questions for mini-program"""
    query = db.query(Question).filter(
        Question.usage_type == 1,  # 1=专项练习
        Question.is_active.is_(True)  # 使用 is_() 方法确保 Boolean 比较正确
    )
    
    if question_type_id:
        query = query.filter(Question.question_type == question_type_id)
    
    if difficulty:
        # difficulty is already a SmallInteger (1-5), so we can filter directly
        try:
            difficulty_int = int(difficulty)
            if 1 <= difficulty_int <= 5:
                query = query.filter(Question.difficulty == difficulty_int)
        except ValueError:
            pass
    
    questions = query.order_by(Question.id).offset(skip).limit(limit).all()
    
    # 使用 Pydantic model_validate 确保所有字段正确映射，包括 difficulty
    result = [QuestionResponse.model_validate(q) for q in questions]
    
    return result


@router.get("/exam/categories")
async def get_exam_categories(
    db: Session = Depends(get_db),
    current_student: StudentUser = Depends(get_current_student),
):
    """Get exam categories for mini-program.

    Categories now live on t_exam_papers.category, so the counts here are
    per-category rather than a single global count. Categories with zero
    active papers are still returned (so the UI shows the section), but the
    count reflects reality.
    """
    from app.core.constants import PAPER_CATEGORIES, PAPER_CATEGORY_ORDER

    counts = dict(
        db.query(ExamPaper.category, func.count(ExamPaper.id))
        .filter(ExamPaper.is_active.is_(True))
        .group_by(ExamPaper.category)
        .all()
    )

    categories = []
    for index, category_type in enumerate(PAPER_CATEGORY_ORDER, start=1):
        meta = PAPER_CATEGORIES[category_type]
        categories.append({
            "id": index,
            "title": meta["title"],
            "icon": meta["icon"],
            "count": int(counts.get(category_type, 0)),
            "category_type": category_type,
        })
    return categories


@router.get("/exam/list")
async def get_exam_list(
    category_id: Optional[int] = None,
    category_type: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_student: StudentUser = Depends(get_current_student),
):
    """Get exam list for mini-program, filtered by real category."""
    from app.core.constants import PAPER_CATEGORIES, PAPER_CATEGORY_ORDER

    query = db.query(ExamPaper).filter(ExamPaper.is_active.is_(True))

    if category_type and category_type in PAPER_CATEGORIES:
        query = query.filter(ExamPaper.category == category_type)
    elif category_id:
        # Legacy callers pass category_id (1/2/3) instead of category_type.
        if 1 <= category_id <= len(PAPER_CATEGORY_ORDER):
            query = query.filter(
                ExamPaper.category == PAPER_CATEGORY_ORDER[category_id - 1]
            )

    exams = query.order_by(ExamPaper.created_at.desc()).offset(skip).limit(limit).all()

    result = []
    for exam in exams:
        effective_category = exam.category or (
            category_type if category_type in PAPER_CATEGORIES else "unit_test"
        )
        result.append({
            "id": exam.id,
            "title": exam.name,
            "category_id": PAPER_CATEGORY_ORDER.index(effective_category) + 1
            if effective_category in PAPER_CATEGORY_ORDER else (category_id or 1),
            "category_type": effective_category,
        })

    return result


def _exam_question_payload(db: Session, paper: ExamPaper) -> List[dict]:
    """Return the fixed four exam sections in their configured order."""
    rows = db.query(PaperQuestion, Question).join(
        Question, Question.id == PaperQuestion.question_id
    ).filter(
        PaperQuestion.paper_id == paper.id,
        Question.is_active.is_(True),
    ).order_by(
        PaperQuestion.section,
        PaperQuestion.order_num,
        PaperQuestion.id,
    ).all()
    return [
        {
            "question_id": question.id,
            "title": question.title,
            "question_type": paper_question.question_type,
            "section": paper_question.section,
            "order_num": paper_question.order_num,
            "max_score": float(paper_question.max_score),
        }
        for paper_question, question in rows
    ]


@router.get("/exam/detail/{exam_id}")
async def get_exam_detail(
    exam_id: int,
    db: Session = Depends(get_db),
    current_student: StudentUser = Depends(get_current_student),
):
    """Return the student-facing exam summary and its fixed four sections."""
    paper = db.query(ExamPaper).filter(
        ExamPaper.id == exam_id,
        ExamPaper.is_active.is_(True),
    ).first()
    if not paper:
        raise HTTPException(status_code=404, detail="Exam paper not found")

    questions = _exam_question_payload(db, paper)
    if len(questions) != 4 or {item["question_type"] for item in questions} != {1, 2, 3, 4}:
        raise HTTPException(status_code=400, detail="Exam paper must contain exactly one question of each fixed type")

    return {
        "id": paper.id,
        "title": paper.name,
        "description": paper.description,
        "time_limit": paper.time_limit,
        "total_score": paper.total_score,
        "questions": questions,
    }


@router.post("/exam/{exam_id}/session")
async def start_exam_session(
    exam_id: int,
    db: Session = Depends(get_db),
    current_student: StudentUser = Depends(get_current_student),
):
    """Create or resume the student's active session for one exam paper."""
    paper = db.query(ExamPaper).filter(
        ExamPaper.id == exam_id,
        ExamPaper.is_active.is_(True),
    ).first()
    if not paper:
        raise HTTPException(status_code=404, detail="Exam paper not found")

    questions = _exam_question_payload(db, paper)
    if len(questions) != 4 or {item["question_type"] for item in questions} != {1, 2, 3, 4}:
        raise HTTPException(status_code=400, detail="Exam paper resources are incomplete")

    session = db.query(PracticeSession).filter(
        PracticeSession.user_id == current_student.id,
        PracticeSession.mode == 0,
        PracticeSession.exam_paper_id == exam_id,
        PracticeSession.status == 0,
    ).order_by(PracticeSession.id.desc()).first()
    if not session:
        session = PracticeSession(
            user_id=current_student.id,
            mode=0,
            exam_paper_id=exam_id,
            status=0,
        )
        db.add(session)
        db.commit()
        db.refresh(session)

    answer_counts = {}
    for record in db.query(AnswerRecord).filter(AnswerRecord.session_id == session.id).all():
        count = 0
        if record.answer_detail:
            try:
                answers = json.loads(record.answer_detail)
                count = len(answers) if isinstance(answers, list) else 1
            except (json.JSONDecodeError, TypeError):
                count = 0
        answer_counts[record.question_id] = max(
            answer_counts.get(record.question_id, 0), count
        )
    return {
        "session_id": session.id,
        "status": session.status,
        "answer_counts": answer_counts,
    }


@router.post("/exam/{exam_id}/complete")
async def complete_exam_session(
    exam_id: int,
    session_id: int = Query(...),
    db: Session = Depends(get_db),
    current_student: StudentUser = Depends(get_current_student),
):
    """Complete an exam only after every fixed sub-answer has been submitted."""
    session = db.query(PracticeSession).filter(
        PracticeSession.id == session_id,
        PracticeSession.user_id == current_student.id,
        PracticeSession.mode == 0,
        PracticeSession.exam_paper_id == exam_id,
    ).first()
    if not session:
        raise HTTPException(status_code=404, detail="Exam session not found")
    if session.status == 1:
        return {"status": "completed", "session_id": session.id}

    expected_counts = {1: 1, 2: 6, 3: 4, 4: 3}
    paper_questions = _exam_question_payload(db, session.exam_paper)
    records = {
        record.question_id: record
        for record in db.query(AnswerRecord).filter(AnswerRecord.session_id == session.id).all()
    }
    incomplete = []
    for item in paper_questions:
        record = records.get(item["question_id"])
        answer_count = 0
        if record and record.answer_detail:
            try:
                answers = json.loads(record.answer_detail)
                answer_count = len(answers) if isinstance(answers, list) else 1
            except (json.JSONDecodeError, TypeError):
                answer_count = 0
        required = expected_counts[item["question_type"]]
        if answer_count < required:
            incomplete.append({
                "question_id": item["question_id"],
                "required": required,
                "submitted": answer_count,
            })
    if incomplete:
        raise HTTPException(status_code=400, detail={"message": "Exam answers are incomplete", "items": incomplete})

    session.status = 1
    db.commit()
    return {"status": "completed", "session_id": session.id}


@router.get("/exam/{exam_id}/result")
async def get_exam_result(
    exam_id: int,
    db: Session = Depends(get_db),
    current_student: StudentUser = Depends(get_current_student),
):
    """Return the student's view of an exam paper's scoring status.

    * grading_status in {0, 1, 2, 4}: total_score is null. The miniprogram
      shows "等待评分 / 评分中 / 评分完成 / 评分已撤回".
    * grading_status == 3 (已发布): total_score, paper_total_score, and
      overall_feedback are returned so the student sees their grade.
    """
    from app.services.exam_grading_service import ExamGradingService

    result = ExamGradingService(db).get_student_result(
        student_id=current_student.id, paper_id=exam_id
    )
    if not result:
        raise HTTPException(status_code=404, detail="Exam session not found")
    return result


@router.get("/exam/questions", response_model=List[QuestionResponse])
async def get_exam_questions(
    exam_id: Optional[int] = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_student: StudentUser = Depends(get_current_student),
):
    """Get exam questions for mini-program"""
    if exam_id:
        # Get questions from specific exam paper
        paper_questions = db.query(PaperQuestion).filter(
            PaperQuestion.paper_id == exam_id
        ).all()
        question_ids = [pq.question_id for pq in paper_questions]
        
        if question_ids:
            questions = db.query(Question).filter(
                Question.id.in_(question_ids),
                Question.is_active.is_(True)
            ).order_by(Question.id).offset(skip).limit(limit).all()
        else:
            questions = []
    else:
        # Get all exam questions (usage_type == 2)
        questions = db.query(Question).filter(
            Question.usage_type == 2,  # 2=试卷
            Question.is_active.is_(True)
        ).order_by(Question.id).offset(skip).limit(limit).all()
    
    # 使用 Pydantic model_validate 确保所有字段正确映射，包括 difficulty
    result = [QuestionResponse.model_validate(q) for q in questions]
    return result


@router.get("/questions/{question_id}", response_model=QuestionResponse)
async def get_question_detail(
    question_id: int,
    db: Session = Depends(get_db),
    current_student: StudentUser = Depends(get_current_student),
):
    """Get question detail for mini-program"""
    question = db.query(Question).filter(
        Question.id == question_id,
        Question.is_active.is_(True)
    ).first()

    if not question:
        raise HTTPException(status_code=404, detail="Question not found")

    # 查询对应的题型，获取旁白语音数据
    preface_audio_url = None
    preface_audio_duration = None  # 🔥 新增：旁白语音时长
    preface_description = None
    preface_items = None  # 🔥 完整旁白数组

    if question.question_type:
        question_type = db.query(QuestionType).filter(
            QuestionType.id == question.question_type
        ).first()

        if question_type and question_type.preface_text:
            try:
                raw_preface_items = json.loads(question_type.preface_text)
                if isinstance(raw_preface_items, dict):
                    raw_preface_items = [raw_preface_items]

                # 规范化旁白字段名，与 _parse_preface_items 保持一致
                # title_description/title_content/audio_content -> content
                # 同时提取 duration
                preface_items = []
                for idx, item in enumerate(raw_preface_items):
                    if not isinstance(item, dict):
                        continue
                    content = (
                        item.get("title_description")
                        or item.get("title_content")
                        or item.get("audio_content")
                        or ""
                    )
                    audio_url = item.get("audio_url") or ""
                    duration = item.get("duration")
                    preface_items.append({
                        "index": idx,
                        "content": content,
                        "audio_url": audio_url,
                        "duration": duration
                    })

                if preface_items and len(preface_items) > 0:
                    first_item = preface_items[0]
                    preface_audio_url = first_item.get("audio_url")
                    preface_audio_duration = first_item.get("duration")  # 🔥 获取时长
                    preface_description = first_item.get("content")
            except (json.JSONDecodeError, TypeError) as e:
                print(f"[Miniprogram] Failed to parse preface_text: {e}")

    # 构建返回数据（注意：Question模型没有mode和type字段，这些字段在schema中是可选的）
    result_dict = {
        "id": question.id,
        "title": question.title,
        "mode": None,  # Question模型没有此字段
        "type": None,  # Question模型没有此字段
        "difficulty": question.difficulty,
        "content_json": question.content_json,
        "created_at": question.created_at.isoformat() if question.created_at else None,
        "preface_audio_url": preface_audio_url,
        "preface_audio_duration": preface_audio_duration,  # 🔥 返回时长
        "preface_description": preface_description,
        "preface_items": preface_items  # 🔥 返回完整旁白数组
    }

    return QuestionResponse(**result_dict)


class AnswerSubmitRequest(BaseModel):
    """Answer submission request"""
    session_id: int
    question_id: int
    # answer_detail 改为数组格式，按子题顺序追加
    answers: Optional[List[dict]] = None  # [{audio_url: str, duration: int}, ...]
    answer_text: Optional[str] = None
    selected_options: Optional[str] = None  # JSON string


class AnswerSubmitResponse(BaseModel):
    """Answer submission response"""
    id: int
    session_id: int
    student_id: int
    question_id: int
    answer_detail: Optional[str] = None
    selected_options: Optional[str] = None
    score: Optional[float] = None
    grade: Optional[str] = None
    status: str
    submitted_at: datetime


@router.post("/answers/{student_id}", response_model=AnswerSubmitResponse)
async def submit_answer(
    student_id: int,
    answer_data: AnswerSubmitRequest,
    db: Session = Depends(get_db),
    current_student: StudentUser = Depends(get_current_student),
):
    """Submit answer for mini-program.

    - session_id: 由前端从 /miniprogram/session/{question_id} 获取
    - answers: 本次提交的录音数组 [{audio_url, duration}, ...]，按子题顺序
    - 前端每完成一子题立即提交一次，answers 数组长度为1
    """
    import json

    # Verify student_id matches current student
    if current_student.id != student_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot submit answer for another student"
        )

    # Verify question exists
    question = db.query(Question).filter(Question.id == answer_data.question_id).first()
    if not question:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Question not found"
        )

    # Verify session exists and belongs to this student
    session = db.query(PracticeSession).filter(
        PracticeSession.id == answer_data.session_id,
        PracticeSession.user_id == student_id
    ).first()
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found"
        )

    # Find or create answer record for this (session, question)
    answer_record = db.query(AnswerRecord).filter(
        AnswerRecord.session_id == session.id,
        AnswerRecord.question_id == answer_data.question_id
    ).first()

    if answer_record:
        existing_answers: List[Dict] = []
        if answer_record.answer_detail:
            try:
                parsed = json.loads(answer_record.answer_detail)
                if isinstance(parsed, list):
                    existing_answers = parsed
            except (json.JSONDecodeError, TypeError):
                pass

        # Idempotency dedup (P2-1):
        # If the client retries submit_answer with the same audio_url
        # (network timeout, double-tap, audio-end + countdown-end firing
        # back to back), do not append a duplicate entry. Treat audio_url
        # as the natural idempotency key per (session, question).
        if answer_data.answers:
            existing_urls = {
                item.get("audio_url")
                for item in existing_answers
                if isinstance(item, dict)
            }
            for new_item in answer_data.answers:
                if not isinstance(new_item, dict):
                    continue
                new_url = new_item.get("audio_url")
                if new_url and new_url in existing_urls:
                    continue
                existing_answers.append(new_item)
                if new_url:
                    existing_urls.add(new_url)

        answer_record.answer_detail = json.dumps(existing_answers) if existing_answers else None
    else:
        # 新建 answer_record
        answer_record = AnswerRecord(
            session_id=session.id,
            user_id=student_id,
            question_id=answer_data.question_id,
            question_type=question.question_type,
            answer_detail=json.dumps(answer_data.answers) if answer_data.answers else None,
            score_detail=None
        )
        db.add(answer_record)

    db.commit()
    db.refresh(answer_record)

    return {
        "id": answer_record.id,
        "session_id": session.id,
        "student_id": answer_record.user_id,
        "question_id": answer_record.question_id,
        "answer_detail": answer_record.answer_detail,
        "selected_options": answer_data.selected_options,
        "score": None,
        "grade": None,
        "status": "submitted",
        "submitted_at": answer_record.created_at or datetime.utcnow()
    }


@router.get("/answers")
async def get_student_answers(
    question_id: Optional[int] = None,
    skip: int = 0,
    limit: int = 20,
    db: Session = Depends(get_db),
    current_student: StudentUser = Depends(get_current_student),
):
    """Get student answer history for mini-program"""
    query = db.query(AnswerRecord).filter(
        AnswerRecord.user_id == current_student.id
    )
    
    if question_id:
        query = query.filter(AnswerRecord.question_id == question_id)
    
    total = query.count()
    answer_records = query.order_by(AnswerRecord.created_at.desc()).offset(skip).limit(limit).all()
    
    import json
    result = []
    for record in answer_records:
        question = db.query(Question).filter(Question.id == record.question_id).first()
        
        # Parse answer_detail and score_detail
        # answer_detail 新格式: [{audio_url, duration}, ...] (list)
        # 旧格式兼容: {audio_url} (dict)
        answer_detail_list = None
        if record.answer_detail:
            try:
                answer_data_parsed = json.loads(record.answer_detail)
                if isinstance(answer_data_parsed, list):
                    answer_detail_list = answer_data_parsed
                elif isinstance(answer_data_parsed, dict):
                    # 兼容旧格式: 包装成列表
                    answer_detail_list = [answer_data_parsed]
            except:
                pass

        score = None
        max_score = None
        grade = None
        if record.score_detail:
            try:
                score_data_parsed = json.loads(record.score_detail)
                score = score_data_parsed.get("score")
                max_score = score_data_parsed.get("max_score")
                if score is not None and max_score:
                    score_ratio = score / max_score * 100
                    if score_ratio >= 90:
                        grade = "优秀"
                    elif score_ratio >= 60:
                        grade = "及格"
                    else:
                        grade = "低分"
            except:
                pass
        
        result.append({
            "id": record.id,
            "student_id": record.user_id,
            "question_id": record.question_id,
            "question_title": question.title if question else None,
            "answer_detail": answer_detail_list,
            "score": float(score) if score else None,
            "max_score": float(max_score) if max_score else None,
            "grade": grade,
            "status": "submitted",
            "submitted_at": record.created_at.isoformat() if record.created_at else None
        })
    
    return result


@router.get("/student/info")
async def get_student_info(
    current_student: StudentUser = Depends(get_current_student),
):
    """Get student information for mini-program"""
    grade_map = {7: "初一", 8: "初二", 9: "初三"}
    grade_str = grade_map.get(current_student.grade) if current_student.grade else None
    
    return {
        "id": current_student.id,
        "student_id": current_student.student_id,
        "name": current_student.real_name or "",
        "grade": grade_str
    }


class ChangePasswordRequest(BaseModel):
    """Change password request"""
    old_password: str
    new_password: str


@router.post("/student/change-password")
async def change_password(
    password_data: ChangePasswordRequest,
    db: Session = Depends(get_db),
    current_student: StudentUser = Depends(get_current_student),
):
    """Change student password for mini-program"""
    # Verify old password
    # For now, using simple password check (hardcoded "1004")
    # In production, verify against password_hash
    valid_password = "1004"
    if password_data.old_password != valid_password:
        # Also try to verify against hash if it exists
        if current_student.password_hash:
            if not verify_password(password_data.old_password, current_student.password_hash):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Old password is incorrect"
                )
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Old password is incorrect"
            )
    
    # Update password
    current_student.password_hash = get_password_hash(password_data.new_password)
    db.commit()

    return {
        "success": True,
        "message": "Password changed successfully"
    }


class PresignedUrlRequest(BaseModel):
    """Presigned URL request"""
    url: str  # MinIO public URL


@router.post("/audio/presigned")
async def get_presigned_audio_url(
    request: PresignedUrlRequest,
    current_student: StudentUser = Depends(get_current_student),
):
    """
    Generate presigned MinIO URL for authenticated student.

    This endpoint allows miniprogram to get temporary access to audio files
    without requiring HTTP authentication headers (which InnerAudioContext cannot send).

    - If the URL is from our MinIO bucket, returns a temporary signed URL
    - If the URL is external (not MinIO), returns the original URL unchanged
    """
    try:
        storage = StorageService()

        # Try to parse as MinIO public URL
        parsed = storage.parse_object_from_public_url(request.url)

        if parsed:
            # Buckets are private in development and production. InnerAudioContext
            # cannot attach an Authorization header, so give it a short-lived URL.
            _, object_name = parsed
            return {
                "url": storage.generate_presigned_url(object_name),
                "expires_in": 3600,
                "type": "presigned"
            }
        else:
            # Not a MinIO URL - return original URL (for external URLs like example.com)
            return {
                "url": request.url,
                "expires_in": 0,
                "type": "original"
            }

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process audio URL: {str(e)}"
        )


# ---------------------------------------------------------------------------
# Session management
# ---------------------------------------------------------------------------

class SessionStatusResponse(BaseModel):
    """Session status for a question"""
    session_id: int
    status: int  # 0=进行中, 1=已完成
    has_answer_record: bool
    answer_count: int  # 已提交的子题数量
    answer_detail: Optional[str] = None  # JSON array


@router.get("/session/{question_id}", response_model=SessionStatusResponse)
async def get_or_create_session(
    question_id: int,
    db: Session = Depends(get_db),
    current_student: StudentUser = Depends(get_current_student),
):
    """Get or create a practice session for the given question.

    Flow:
    1. Query answer_record for this (student, question) pair to find session_id
    2. If none found -> create new session + empty answer_record (to prevent duplicates)
    3. If found with answer_detail -> session is in progress or completed
    4. If found with no answer_detail and status=0 -> session is empty/in progress

    Frontend uses response to decide which dialog to show.
    """
    import json

    # Find existing answer record for this student+question
    existing_record = db.query(AnswerRecord).filter(
        AnswerRecord.user_id == current_student.id,
        AnswerRecord.question_id == question_id
    ).first()

    if existing_record:
        session = db.query(PracticeSession).filter(
            PracticeSession.id == existing_record.session_id
        ).first()

        if session:
            answer_count = 0
            answer_detail = None
            if existing_record.answer_detail:
                try:
                    answers = json.loads(existing_record.answer_detail)
                    if isinstance(answers, list):
                        answer_count = len(answers)
                        answer_detail = existing_record.answer_detail
                except (json.JSONDecodeError, TypeError):
                    answer_count = 1  # old format, treat as 1

            return {
                "session_id": session.id,
                "status": session.status,
                "has_answer_record": answer_count > 0,
                "answer_count": answer_count,
                "answer_detail": answer_detail
            }

    # No existing answer_record -> create new session + empty answer_record
    # This ensures next time user enters the same question, we reuse the same session
    question = db.query(Question).filter(Question.id == question_id).first()
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")

    session = PracticeSession(
        user_id=current_student.id,
        mode=0 if question.usage_type == 2 else 1,
        exam_paper_id=None,
        status=0  # 进行中
    )
    db.add(session)
    db.commit()
    db.refresh(session)

    # Create empty answer_record immediately to reserve this session for this question
    answer_record = AnswerRecord(
        session_id=session.id,
        user_id=current_student.id,
        question_id=question_id,
        question_type=question.question_type,
        answer_detail=None,
        score_detail=None
    )
    db.add(answer_record)
    db.commit()

    return {
        "session_id": session.id,
        "status": 0,
        "has_answer_record": False,
        "answer_count": 0,
        "answer_detail": None
    }


@router.post("/session/{question_id}/reset")
async def reset_session(
    question_id: int,
    db: Session = Depends(get_db),
    current_student: StudentUser = Depends(get_current_student),
):
    """Reset session and answer record for restart.

    Deletes existing answer_record and creates a fresh session.
    Called when user chooses to restart after completion or partial progress.
    """
    question = db.query(Question).filter(Question.id == question_id).first()
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")

    # Find old session_id before deleting answer_record
    old_record = db.query(AnswerRecord).filter(
        AnswerRecord.user_id == current_student.id,
        AnswerRecord.question_id == question_id
    ).first()
    old_session_id = old_record.session_id if old_record else None

    # Delete existing answer record
    db.query(AnswerRecord).filter(
        AnswerRecord.user_id == current_student.id,
        AnswerRecord.question_id == question_id
    ).delete()

    # Delete old session if any
    if old_session_id:
        db.query(PracticeSession).filter(
            PracticeSession.id == old_session_id
        ).delete()

    # Create new session
    session = PracticeSession(
        user_id=current_student.id,
        mode=0 if question.usage_type == 2 else 1,
        exam_paper_id=None,
        status=0  # 进行中
    )
    db.add(session)
    db.commit()
    db.refresh(session)

    return {
        "session_id": session.id,
        "status": 0,
        "message": "Session reset successfully"
    }


# ---------------------------------------------------------------------------
# Audio upload
# ---------------------------------------------------------------------------


@router.post("/audio/upload")
async def upload_audio(
    file: UploadFile = File(...),
    current_student: StudentUser = Depends(get_current_student),
):
    """Upload recorded audio from mini-program to MinIO.

    Path format: recordings/{student_id}/{question_id}/{timestamp}.mp3
    Returns the MinIO public URL.
    """
    import uuid
    from datetime import datetime

    # Validate content type
    allowed_types = ["audio/mpeg", "audio/mp3", "audio/wav", "audio/x-wav", "audio/pcm"]
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type: {file.content_type}"
        )

    # Read file data
    file_data = await file.read()
    if not file_data:
        raise HTTPException(status_code=400, detail="Empty file")

    # Determine extension
    ext = "mp3"
    if file.content_type == "audio/wav" or file.content_type == "audio/x-wav":
        ext = "wav"
    elif file.content_type == "audio/pcm":
        ext = "pcm"

    # Generate object name
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    object_name = f"recordings/{current_student.id}/{uuid.uuid4().hex}/{timestamp}.{ext}"

    # Upload to MinIO
    storage = StorageService()
    content_type = file.content_type if file.content_type else "audio/mpeg"
    audio_url = storage.upload_file(file_data, object_name, content_type)

    return {
        "audio_url": audio_url,
        "object_name": object_name,
        "size": len(file_data)
    }


@router.post("/session/{question_id}/complete")
async def complete_session(
    question_id: int,
    db: Session = Depends(get_db),
    current_student: StudentUser = Depends(get_current_student),
):
    """Mark session as completed. Called when all sub-questions are done."""
    # Find session by looking up answer_record
    answer_record = db.query(AnswerRecord).filter(
        AnswerRecord.user_id == current_student.id,
        AnswerRecord.question_id == question_id
    ).first()

    if not answer_record:
        raise HTTPException(status_code=404, detail="No answer record found")

    session = db.query(PracticeSession).filter(
        PracticeSession.id == answer_record.session_id
    ).first()

    if session:
        session.status = 1  # 已完成
        db.commit()

    return {"status": "completed", "session_id": session.id if session else None}
