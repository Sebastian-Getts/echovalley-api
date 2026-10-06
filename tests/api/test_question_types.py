import json
from unittest.mock import ANY, MagicMock

import pytest

from app.api.v1.endpoints import question_types as endpoint
from app.models.question_type import QuestionType


@pytest.fixture
def fixed_question_types(db_session):
    rows = [
        QuestionType(
            id=1,
            type_code="imitation_reading",
            type_name="模仿朗读",
            score=10,
            section_counts=1,
            preface_text=json.dumps(
                {"title_description": "固定旁白", "audio_url": ""},
                ensure_ascii=False,
            ),
        ),
        QuestionType(id=2, type_code="listening_selection", type_name="听选信息"),
        QuestionType(id=3, type_code="question_answering", type_name="回答问题"),
        QuestionType(id=4, type_code="passage_retelling", type_name="短文复述及提问"),
    ]
    db_session.add_all(rows)
    db_session.commit()
    return rows


def test_lists_the_four_fixed_question_types(client, fixed_question_types):
    response = client.get("/api/v1/question-types/")

    assert response.status_code == 200
    assert [item["type_code"] for item in response.json()] == [
        "imitation_reading",
        "listening_selection",
        "question_answering",
        "passage_retelling",
    ]


@pytest.mark.parametrize(
    ("method", "path", "payload"),
    [
        (
            "post",
            "/api/v1/question-types/",
            {
                "type_code": "custom",
                "type_name": "自定义",
                "score": 1,
                "section_counts": 1,
            },
        ),
        ("put", "/api/v1/question-types/1", {"type_name": "改名"}),
        ("delete", "/api/v1/question-types/1", None),
    ],
)
def test_question_type_definitions_are_immutable(client, method, path, payload):
    call = getattr(client, method)
    response = call(path, json=payload) if payload else call(path)

    assert response.status_code == 405
    assert "不允许" in response.json()["detail"]


def test_synthesize_rejects_non_system_question_type(client):
    response = client.post("/api/v1/question-types/999/preface-items/0/synthesize")

    assert response.status_code == 404


def test_synthesize_rejects_empty_preface(client, fixed_question_types, db_session):
    row = db_session.get(QuestionType, 1)
    row.preface_text = json.dumps({"title_description": "", "audio_url": ""})
    db_session.commit()

    response = client.post("/api/v1/question-types/1/preface-items/0/synthesize")

    assert response.status_code == 400
    assert "no content" in response.json()["detail"]


def test_synthesize_updates_only_audio_metadata(
    client, fixed_question_types, monkeypatch
):
    tts = MagicMock()
    tts.format = "mp3"
    tts.synthesize.return_value = b"test-audio"
    storage = MagicMock()
    storage.upload_file.return_value = "minio://echovalley-dev/preface/1/audio_0.mp3"
    monkeypatch.setattr(endpoint, "get_tts_service", lambda: tts)
    monkeypatch.setattr(endpoint, "StorageService", lambda: storage)

    response = client.post("/api/v1/question-types/1/preface-items/0/synthesize")

    assert response.status_code == 200
    assert response.json()["data"]["audio_url"].startswith("minio://echovalley-dev/")
    tts.synthesize.assert_called_once_with(text="固定旁白", voice=ANY)
