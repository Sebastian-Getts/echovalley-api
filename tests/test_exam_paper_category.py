"""Exam paper category tests (#7 + #8).

Covers:
  * POST /exam-papers/ accepts a valid category and rejects an invalid one.
  * GET /exam-papers/ returns the category in list and detail responses.
  * GET /miniprogram/exam/categories returns per-category counts from the DB
    (not a single global count repeated three times).
  * GET /miniprogram/exam/list?category_type=X filters by category.
  * GET /miniprogram/exam/list?category_id=N (legacy) maps to category_type.
"""
import json

import pytest
from fastapi.testclient import TestClient

from app.api.v1.endpoints import miniprogram as miniprogram_endpoint
from app.core.constants import PAPER_CATEGORIES, PAPER_CATEGORY_ORDER
from app.main import app
from app.models.exam_paper import ExamPaper
from app.models.student import StudentUser


def _seed_student(db_session, sid: str = "cat_student") -> StudentUser:
    student = StudentUser(student_id=sid, password_hash="x", real_name="Cat")
    db_session.add(student)
    db_session.commit()
    db_session.refresh(student)
    return student


def _seed_paper(db_session, name: str, category: str, active: bool = True) -> int:
    paper = ExamPaper(
        name=name,
        description=name,
        category=category,
        section_config={f"section{i}": {"count": 1} for i in range(1, 5)},
        time_limit=1200,
        total_score=70,
        is_active=active,
    )
    db_session.add(paper)
    db_session.commit()
    db_session.refresh(paper)
    return paper.id


def test_create_paper_accepts_valid_category(db_session, client):
    response = client.post(
        "/api/v1/exam-papers/",
        json={
            "name": "带分类的卷",
            "category": "unit_test",
            "time_limit": 1200,
            "section_config": {"section1": {"count": 1}},
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert body["code"] == 200
    assert body["data"]["category"] == "unit_test"


def test_create_paper_rejects_invalid_category(db_session, client):
    response = client.post(
        "/api/v1/exam-papers/",
        json={
            "name": "非法分类",
            "category": "not_a_category",
            "time_limit": 1200,
            "section_config": {"section1": {"count": 1}},
        },
    )
    body = response.json()
    assert body["code"] != 200
    assert "分类" in body["message"]


def test_paper_list_and_detail_expose_category(db_session, client):
    paper_id = _seed_paper(db_session, "分类查询卷", "stage_test")

    listing = client.get("/api/v1/exam-papers?page=1&page_size=20").json()
    item = next(
        i for i in listing["data"]["items"] if i["id"] == paper_id
    )
    assert item["category"] == "stage_test"

    detail = client.get(f"/api/v1/exam-papers/{paper_id}").json()
    assert detail["data"]["category"] == "stage_test"


def test_miniprogram_categories_return_real_per_category_counts(
    db_session, client
):
    student = _seed_student(db_session)
    _seed_paper(db_session, "单元A", "unit_test")
    _seed_paper(db_session, "单元B", "unit_test")
    _seed_paper(db_session, "阶段A", "stage_test")
    _seed_paper(db_session, "模拟A", "mock_exam")
    # inactive papers must not be counted
    _seed_paper(db_session, "停用卷", "mock_exam", active=False)

    app.dependency_overrides[miniprogram_endpoint.get_current_student] = (
        lambda: student
    )
    try:
        response = client.get("/api/v1/miniprogram/exam/categories")
    finally:
        app.dependency_overrides.pop(
            miniprogram_endpoint.get_current_student, None
        )

    assert response.status_code == 200
    categories = response.json()
    counts = {c["category_type"]: c["count"] for c in categories}
    assert counts["unit_test"] == 2
    assert counts["stage_test"] == 1
    assert counts["mock_exam"] == 1  # inactive excluded


def test_miniprogram_exam_list_filters_by_category(db_session, client):
    student = _seed_student(db_session, sid="cat_student_2")
    unit_id = _seed_paper(db_session, "单元卷", "unit_test")
    stage_id = _seed_paper(db_session, "阶段卷", "stage_test")

    app.dependency_overrides[miniprogram_endpoint.get_current_student] = (
        lambda: student
    )
    try:
        unit_list = client.get(
            "/api/v1/miniprogram/exam/list?category_type=unit_test"
        ).json()
        stage_list = client.get(
            "/api/v1/miniprogram/exam/list?category_type=stage_test"
        ).json()
        # legacy callers use category_id=1 for the first category
        legacy_list = client.get(
            "/api/v1/miniprogram/exam/list?category_id=1"
        ).json()
    finally:
        app.dependency_overrides.pop(
            miniprogram_endpoint.get_current_student, None
        )

    unit_ids = {item["id"] for item in unit_list}
    stage_ids = {item["id"] for item in stage_list}

    assert unit_id in unit_ids
    assert unit_id not in stage_ids
    assert stage_id in stage_ids
    assert stage_id not in unit_ids

    legacy_ids = {item["id"] for item in legacy_list}
    assert legacy_ids == unit_ids
