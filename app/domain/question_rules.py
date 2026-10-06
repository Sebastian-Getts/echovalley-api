"""Immutable question type and content structure rules."""

from typing import Any, Dict

from app.core.exceptions import BadRequestException


TYPE_TO_ID = {
    "imitation": 1,
    "listening": 2,
    "answering": 3,
    "retelling": 4,
}
ID_TO_TYPE = {value: key for key, value in TYPE_TO_ID.items()}


def resolve_question_type(type_name: str) -> int:
    try:
        return TYPE_TO_ID[type_name]
    except KeyError as exc:
        allowed = "、".join(TYPE_TO_ID)
        raise BadRequestException(f"不支持的题型：{type_name}；仅允许 {allowed}") from exc


def _require_object(value: Any, path: str) -> Dict[str, Any]:
    if not isinstance(value, dict):
        raise BadRequestException(f"{path} 必须是对象")
    return value


def _require_text(value: Dict[str, Any], key: str, path: str) -> None:
    text = value.get(key)
    if not isinstance(text, str) or not text.strip():
        raise BadRequestException(f"{path}.{key} 不能为空")


def _validate_question_item(value: Any, path: str) -> None:
    item = _require_object(value, path)
    _require_text(item, "content", path)
    audio_url = item.get("audio_url", "")
    if not isinstance(audio_url, str):
        raise BadRequestException(f"{path}.audio_url 必须是字符串")


def validate_question_content(question_type: int, content: Any) -> None:
    """Validate content without exposing any configurable flow parameters."""
    if question_type == 1:
        root = _require_object(content, "content_json")
        _require_text(root, "content", "content_json")
        if not isinstance(root.get("audio_url", ""), str):
            raise BadRequestException("content_json.audio_url 必须是字符串")
        return

    if question_type == 2:
        if not isinstance(content, list) or len(content) != 3:
            raise BadRequestException("听选信息固定包含 3 段对话")
        for dialogue_index, dialogue_value in enumerate(content):
            path = f"content_json[{dialogue_index}]"
            dialogue = _require_object(dialogue_value, path)
            text = _require_object(dialogue.get("text"), f"{path}.text")
            _require_text(text, "content", f"{path}.text")
            questions = dialogue.get("questions")
            if not isinstance(questions, list) or len(questions) != 2:
                raise BadRequestException(f"{path}.questions 固定包含 2 个问题")
            for question_index, question in enumerate(questions):
                _validate_question_item(question, f"{path}.questions[{question_index}]")
        return

    root = _require_object(content, "content_json")
    text = _require_object(root.get("text"), "content_json.text")
    questions = root.get("questions")

    if question_type == 3:
        _require_text(text, "content", "content_json.text")
        if not isinstance(questions, list) or len(questions) != 4:
            raise BadRequestException("回答问题固定包含 4 个问题")
    elif question_type == 4:
        for key in ("theme", "content", "example"):
            _require_text(text, key, "content_json.text")
        if not isinstance(questions, list) or len(questions) != 2:
            raise BadRequestException("短文复述及提问固定包含 2 个提问")
    else:
        raise BadRequestException(f"不支持的题型 ID：{question_type}")

    for question_index, question in enumerate(questions):
        _validate_question_item(question, f"content_json.questions[{question_index}]")
