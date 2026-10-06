import json
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from app.core.exceptions import BadRequestException, NotFoundException
from app.services.answer_record_service import AnswerRecordService


def _service_with_record(record):
    db = MagicMock()
    service = AnswerRecordService(db)
    service.repository.get = MagicMock(return_value=record)
    return service, db


def _practice_record():
    """A record attached to a practice-mode (mode=1) session with no paper."""
    return SimpleNamespace(
        id=8,
        score_detail=None,
        session=SimpleNamespace(mode=1, exam_paper_id=None,
                                grading_status=0, graded_by=None),
    )


def test_manual_score_is_saved_with_method_and_feedback():
    record = _practice_record()
    service, db = _service_with_record(record)

    result = service.score_answer_record(8, score=18, max_score=25, feedback="发音清楚")

    assert json.loads(record.score_detail) == {
        "score": 18,
        "max_score": 25,
        "feedback": "发音清楚",
        "method": "manual",
    }
    assert result["method"] == "manual"
    db.commit.assert_called_once()


@pytest.mark.parametrize("score,max_score", [(-1, 25), (26, 25), (0, 0)])
def test_manual_score_rejects_invalid_range(score, max_score):
    service, _ = _service_with_record(_practice_record())

    with pytest.raises(BadRequestException):
        service.score_answer_record(8, score=score, max_score=max_score)


def test_manual_score_rejects_missing_record():
    service, _ = _service_with_record(None)

    with pytest.raises(NotFoundException):
        service.score_answer_record(99, score=20, max_score=25)
