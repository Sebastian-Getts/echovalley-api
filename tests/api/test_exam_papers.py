from app.models.exam_paper import ExamPaper
from app.models.paper_question import PaperQuestion
from app.models.question import Question


def _seed_paper(db_session):
    paper = ExamPaper(
        name="九年级口语模拟卷",
        description="固定四类题型",
        section_config={
            f"section{index}": {"count": 1, "score": 25}
            for index in range(1, 5)
        },
        time_limit=1200,
        total_score=100,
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
                max_score=25,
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
    assert sum(item["max_score"] for item in data["questions"]) == 100
