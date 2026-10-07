"""
Project-wide constants.

Note: question type scores are fixed by the zhongkao oral exam
specification and should not be configurable per paper.
"""
from typing import Final


QUESTION_TYPE_NAMES: Final[dict] = {
    1: "模仿朗读",
    2: "听选信息",
    3: "回答问题",
    4: "短文复述及提问",
}

# Fixed sub-question counts per question type, matches miniprogram PRACTICE_RULES.
REQUIRED_SUBQUESTION_COUNT: Final[dict] = {1: 1, 2: 6, 3: 4, 4: 3}

# Fixed score per question type. Total paper score = sum = 70.
QUESTION_TYPE_MAX_SCORE: Final[dict] = {1: 10.0, 2: 15.0, 3: 20.0, 4: 25.0}

PAPER_TOTAL_SCORE: Final[float] = sum(QUESTION_TYPE_MAX_SCORE.values())

# Grading status for practice_session.grading_status
GRADING_STATUS_PENDING = 0        # 未评分
GRADING_STATUS_IN_PROGRESS = 1    # 评分中
GRADING_STATUS_COMPLETED = 2      # 评分完成（未发布）
GRADING_STATUS_RELEASED = 3       # 已发布
GRADING_STATUS_WITHDRAWN = 4      # 已撤回

# Exam paper categories. These were previously hard-coded on the
# miniprogram side; they now live on t_exam_papers.category so that the
# admin can actually choose one and the list endpoints can filter on it.
PAPER_CATEGORY_UNIT_TEST = "unit_test"
PAPER_CATEGORY_STAGE_TEST = "stage_test"
PAPER_CATEGORY_MOCK_EXAM = "mock_exam"

PAPER_CATEGORIES: Final[dict] = {
    PAPER_CATEGORY_UNIT_TEST: {"title": "单元测试", "icon": "📚"},
    PAPER_CATEGORY_STAGE_TEST: {"title": "阶段测试", "icon": "📊"},
    PAPER_CATEGORY_MOCK_EXAM: {"title": "综合模拟", "icon": "🎯"},
}

PAPER_CATEGORY_ORDER: Final[list] = [
    PAPER_CATEGORY_UNIT_TEST,
    PAPER_CATEGORY_STAGE_TEST,
    PAPER_CATEGORY_MOCK_EXAM,
]