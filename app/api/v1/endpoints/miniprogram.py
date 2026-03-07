"""
MiniProgram endpoints - for WeChat mini-program
"""
from typing import List, Optional
from fastapi import APIRouter, HTTPException, status, Depends, Header
from sqlalchemy.orm import Session
from sqlalchemy import or_
from pydantic import BaseModel
from datetime import datetime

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
    student_id: Optional[str] = None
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
        "name": student.real_name or "",
        "token": f"student_{student.id}",  # 简单的token，实际应该使用JWT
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
    """Get exam categories for mini-program"""
    # Since database doesn't have category field, we return fixed categories
    # In a real scenario, you might want to add a category field to ExamPaper table
    categories = [
        {
            "id": 1,
            "title": "单元测试",
            "icon": "📚",
            "count": db.query(ExamPaper).filter(ExamPaper.is_active.is_(True)).count(),
            "category_type": "unit_test"
        },
        {
            "id": 2,
            "title": "阶段测试",
            "icon": "📊",
            "count": db.query(ExamPaper).filter(ExamPaper.is_active.is_(True)).count(),
            "category_type": "stage_test"
        },
        {
            "id": 3,
            "title": "综合模拟",
            "icon": "🎯",
            "count": db.query(ExamPaper).filter(ExamPaper.is_active.is_(True)).count(),
            "category_type": "mock_exam"
        }
    ]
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
    """Get exam list for mini-program"""
    query = db.query(ExamPaper).filter(ExamPaper.is_active.is_(True))
    
    # Note: Since we don't have category field in database, 
    # we return all exams for any category filter
    # In production, you should add category field to ExamPaper table
    
    exams = query.order_by(ExamPaper.created_at.desc()).offset(skip).limit(limit).all()
    
    result = []
    for exam in exams:
        result.append({
            "id": exam.id,
            "title": exam.name,
            "category_id": category_id or 1,  # Default to first category
            "category_type": category_type or "unit_test"
        })
    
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
    
    # 使用 Pydantic model_validate 确保所有字段正确映射，包括 difficulty
    return QuestionResponse.model_validate(question)


class AnswerSubmitRequest(BaseModel):
    """Answer submission request"""
    question_id: int
    answer_text: Optional[str] = None
    audio_url: Optional[str] = None
    selected_options: Optional[str] = None  # JSON string


class AnswerSubmitResponse(BaseModel):
    """Answer submission response"""
    id: int
    student_id: int
    question_id: int
    answer_text: Optional[str] = None
    audio_url: Optional[str] = None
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
    """Submit answer for mini-program"""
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
    
    # Create or get practice session
    # For simplicity, we create a new session for each answer
    # In production, you might want to reuse sessions
    import json
    session = PracticeSession(
        user_id=student_id,
        mode=0 if question.usage_type == 2 else 1,  # 0=模拟考试, 1=专项练习
        exam_paper_id=None,  # TODO: Set exam_paper_id if mode is 0
        status=2  # 2=已完成
    )
    db.add(session)
    db.flush()
    
    # Create answer record
    # Calculate score (simplified - in production, use AI scoring)
    score = None
    max_score = 100.0
    grade = None
    
    # Simple scoring logic (in production, use AI)
    if answer_data.audio_url or answer_data.answer_text:
        # Placeholder score - in production, use AI to score
        score = 85.0
    
    if score is not None:
        score_ratio = score / max_score * 100
        if score_ratio >= 90:
            grade = "优秀"
        elif score_ratio >= 60:
            grade = "及格"
        else:
            grade = "低分"
    
    # Format answer_detail and score_detail as JSON strings
    answer_detail = json.dumps({"audio_url": answer_data.audio_url}) if answer_data.audio_url else None
    score_detail = json.dumps({"score": score, "max_score": max_score}) if score is not None else None
    
    answer_record = AnswerRecord(
        session_id=session.id,
        user_id=student_id,
        question_id=answer_data.question_id,
        question_type=question.question_type,
        answer_detail=answer_detail,
        score_detail=score_detail
    )
    db.add(answer_record)
    db.commit()
    db.refresh(answer_record)
    
    # Parse answer_detail and score_detail for response
    audio_url = answer_data.audio_url
    if answer_record.answer_detail:
        try:
            answer_data_parsed = json.loads(answer_record.answer_detail)
            audio_url = answer_data_parsed.get("audio_url", answer_data.audio_url)
        except:
            pass
    
    score_value = score
    if answer_record.score_detail:
        try:
            score_data_parsed = json.loads(answer_record.score_detail)
            score_value = score_data_parsed.get("score")
        except:
            pass
    
    return {
        "id": answer_record.id,
        "student_id": answer_record.user_id,
        "question_id": answer_record.question_id,
        "answer_text": answer_data.answer_text,
        "audio_url": audio_url,
        "selected_options": answer_data.selected_options,
        "score": float(score_value) if score_value else None,
        "grade": grade,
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
        audio_url = None
        if record.answer_detail:
            try:
                answer_data_parsed = json.loads(record.answer_detail)
                audio_url = answer_data_parsed.get("audio_url")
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
            "audio_url": audio_url,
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

