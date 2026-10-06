"""
API v1 router
"""
from fastapi import APIRouter

from app.api.v1.endpoints import (
    auth, users, students, questions, question_types, miniprogram,
    student_answers, exam_papers, paper_questions, audio, tts,
    exam_grading,
)

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(audio.router, prefix="/audio", tags=["Audio"])
api_router.include_router(tts.router, prefix="/tts", tags=["TTS"])
api_router.include_router(users.router, prefix="/users", tags=["Users"])
api_router.include_router(students.router, prefix="/students", tags=["Students"])
api_router.include_router(questions.router, prefix="/questions", tags=["Questions"])
api_router.include_router(question_types.router, prefix="/question-types", tags=["Question Types"])
api_router.include_router(miniprogram.router, prefix="/miniprogram", tags=["MiniProgram"])
api_router.include_router(student_answers.router, prefix="/student-answers", tags=["Student Answers"])
api_router.include_router(exam_papers.router, prefix="/exam-papers", tags=["Exam Papers"])
api_router.include_router(paper_questions.router, prefix="/paper-questions", tags=["Paper Questions"])
api_router.include_router(exam_grading.router, prefix="/exam-grading", tags=["Exam Grading"])



