from app.models.exam_paper import ExamPaper
from app.models.paper_question import PaperQuestion
from app.models.question import Question
from app.core.constants import QUESTION_TYPE_MAX_SCORE


def _seed_paper(db_session):
    paper = ExamPaper(
        name="九年级口语模拟卷",
        description="固定四类题型",
        section_config={
            f"section{index}": {"count": 1}
            for index in range(1, 5)
        },
        time_limit=1200,
        total_score=int(sum(QUESTION_TYPE_MAX_SCORE.values())),
        is_active=True,
    )
    db_session.add(paper)
    db_session.flush()
    for question_type in range(1, 5):
        question = Question(
            question_type=question_type,
            usage_type=2,
            difficulty=3,
            title=f"题型 {question_type}",
            content_json={},
            is_active=True,
        )
        db_session.add(question)
        db_session.flush()
        db_session.add(
            PaperQuestion(
                paper_id=paper.id,
                question_id=question.id,
                question_type=question_type,
                section=question_type,
                order_num=1,
                max_score=QUESTION_TYPE_MAX_SCORE[question_type],
            )
        )
    db_session.commit()
    return paper


def test_lists_exam_papers(client, db_session):
    paper = _seed_paper(db_session)

    response = client.get("/api/v1/exam-papers?page=1&page_size=20")

    assert response.status_code == 200
    payload = response.json()
    assert payload["data"]["total"] == 1
    assert payload["data"]["items"][0]["id"] == paper.id
    assert payload["data"]["items"][0]["name"] == "九年级口语模拟卷"
    assert payload["data"]["items"][0]["total_score"] == int(sum(QUESTION_TYPE_MAX_SCORE.values()))


def test_gets_exam_paper_with_fixed_four_sections(client, db_session):
    paper = _seed_paper(db_session)

    response = client.get(f"/api/v1/exam-papers/{paper.id}")

    assert response.status_code == 200
    data = response.json()["data"]
    assert [item["question_type"] for item in data["questions"]] == [
        "imitation",
        "listening",
        "answering",
        "retelling",
    ]
    assert sum(item["max_score"] for item in data["questions"]) == int(
        sum(QUESTION_TYPE_MAX_SCORE.values())
    )


def test_create_exam_paper_normalizes_section_config_and_pins_total_score(
    client, db_session
):
    response = client.post(
        "/api/v1/exam-papers/",
        json={
            "name": "中考题型固定卷",
            "description": "题型分由后端常量决定",
            "time_limit": 1200,
            "total_score": 999,  # ignored — total is fixed
            "section_config": {
                "section1": {"count": 1},
                "section2": {"count": 1},
                "section3": {"count": 1},
                "section4": {"count": 1},
            },
        },
    )
    assert response.status_code == 201
    data = response.json()["data"]
    assert data["total_score"] == int(sum(QUESTION_TYPE_MAX_SCORE.values()))
    assert data["section_config"]["section1"] == {"count": 1}
    assert data["section_config"]["section2"] == {"count": 1}


def test_create_exam_paper_rejects_score_field_in_section_config(client,
                                                               db_session):
    response = client.post(
        "/api/v1/exam-papers/",
        json={
            "name": "非法 section_config",
            "time_limit": 1200,
            "section_config": {
                "section1": {"count": 1, "score": 10},
            },
        },
    )
    body = response.json()
    assert body["code"] != 200
    assert "score" in body["message"]


def test_create_paper_question_uses_type_max_score(client, db_session):
    paper = _seed_paper(db_session)
    question = Question(
        question_type=1,
        usage_type=2,
        difficulty=3,
        title="另一道模仿朗读",
        content_json={},
        is_active=True,
    )
    db_session.add(question)
    db_session.commit()
    db_session.refresh(question)

    response = client.post(
        "/api/v1/paper-questions/",
        json={
            "paper_id": paper.id,
            "question_id": question.id,
            "question_type": 1,
            "section": 1,
            "order_num": 2,
            "max_score": 999,  # ignored — derived from question_type
        },
    )
    assert response.status_code == 201
    data = response.json()["data"]
    assert float(data["max_score"]) == QUESTION_TYPE_MAX_SCORE[1]
