import pytest

from app.core.exceptions import BadRequestException
from app.domain.question_rules import resolve_question_type, validate_question_content


def question(content: str = "Question"):
    return {"content": content, "audio_url": ""}


@pytest.mark.parametrize(
    ("name", "expected"),
    [("imitation", 1), ("listening", 2), ("answering", 3), ("retelling", 4)],
)
def test_only_four_question_types_are_supported(name, expected):
    assert resolve_question_type(name) == expected


def test_unknown_question_type_is_rejected():
    with pytest.raises(BadRequestException, match="不支持的题型"):
        resolve_question_type("custom")


def test_listening_requires_three_dialogues_and_two_questions_each():
    dialogue = {
        "text": {"content": "Dialogue", "audio_url": ""},
        "questions": [question("Q1"), question("Q2")],
    }
    validate_question_content(2, [dialogue, dialogue, dialogue])

    with pytest.raises(BadRequestException, match="固定包含 3 段对话"):
        validate_question_content(2, [dialogue, dialogue])


def test_answering_requires_exactly_four_questions():
    valid = {
        "text": {"content": "Passage", "audio_url": ""},
        "questions": [question(f"Q{i}") for i in range(4)],
    }
    validate_question_content(3, valid)

    valid["questions"].pop()
    with pytest.raises(BadRequestException, match="固定包含 4 个问题"):
        validate_question_content(3, valid)


def test_retelling_requires_content_and_exactly_two_questions():
    valid = {
        "text": {
            "theme": "Theme",
            "content": "Passage",
            "example": "Opening",
            "img_url": "",
        },
        "questions": [question("Q1"), question("Q2")],
    }
    validate_question_content(4, valid)

    del valid["text"]["content"]
    with pytest.raises(BadRequestException, match="text.content 不能为空"):
        validate_question_content(4, valid)
