"""Create one complete development question for each immutable question type.

This is an explicit development-data installer. It synthesizes missing audio,
uploads a retelling mind map, validates all generated objects, and only then
commits the four question payloads to the configured database.
"""

from __future__ import annotations

import argparse
import copy
import os
import tempfile
from pathlib import Path
from typing import Any

import sys

from minio.error import S3Error
from tinytag import TinyTag

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.database import SessionLocal
from app.domain.question_rules import validate_question_content
from app.models.question import Question
from app.services.storage_service import StorageService
from app.services.tts_factory import get_tts_service


QUESTIONS: dict[int, Any] = {
    2: {
        "content": (
            "Hello, everyone! Welcome to our school. Our school is very beautiful. "
            "We have a big library, a modern gym, and many classrooms. Students here "
            "are friendly and teachers are kind. We study hard and enjoy our school life every day."
        )
    },
    5: [
        {
            "text": {
                "content": (
                    "Woman: Who is the boy in the photo? Man: He is my friend Tom. "
                    "Woman: How old is he? Man: He is thirteen years old."
                )
            },
            "questions": [
                {"content": "Question 1. Who is the boy in the photo?"},
                {"content": "Question 2. How old is Tom?"},
            ],
        },
        {
            "text": {
                "content": (
                    "Boy: This is a photo of my family. Girl: Wow, you have a big family, Mary. "
                    "Boy: Yes, there are six people in my family. Girl: Cool. What does your father do? "
                    "Boy: He is a doctor."
                )
            },
            "questions": [
                {"content": "Question 3. How many people are there in Mary's family?"},
                {"content": "Question 4. What is Mary's father?"},
            ],
        },
        {
            "text": {
                "content": (
                    "Girl: What's your favorite subject, Jim? Boy: I like science best. It is very useful. "
                    "Boy: What about you, Jane? Girl: My favorite subject is Chinese. "
                    "Boy: Why do you like Chinese? Girl: I think it's very interesting. "
                    "I want to be a Chinese teacher in the future. Boy: That's great!"
                )
            },
            "questions": [
                {"content": "Question 5. What is Jim's favorite subject?"},
                {"content": "Question 6. What does Jane want to be in the future?"},
            ],
        },
    ],
    9: {
        "text": {
            "content": (
                "Jason is twelve years old. He is a middle school student. On weekdays, he studies hard "
                "and does not play computer games. He has two sisters, and they often read together after "
                "school. Jason wants to be a computer engineer when he grows up because he enjoys creating "
                "useful programs."
            )
        },
        "questions": [
            {"content": "Question 7. How old is Jason?"},
            {"content": "Question 8. Does Jason play computer games on weekdays?"},
            {"content": "Question 9. How many sisters does Jason have?"},
            {"content": "Question 10. What is Jason's dream?"},
        ],
    },
    12: {
        "text": {
            "theme": "Mandy介绍她的个人情况",
            "content": (
                "My name is Mandy. I am eleven years old. My hobby is reading. I go to the library every "
                "day after school. I have a big family. We live in a small town in England. I have three "
                "sisters and two brothers. They are all very friendly. In the future, I want to be a doctor "
                "because I want to help more people."
            ),
            "example": (
                "Mandy is eleven years old and lives in England. She likes reading and goes to the library "
                "after school. She has three sisters and two brothers. She wants to be a doctor to help people."
            ),
        },
        "questions": [
            {"content": "你想知道Mandy每天什么时候去图书馆，你问Mandy：", "audio_url": ""},
            {"content": "你想知道Mandy为什么想成为医生，你问Mandy：", "audio_url": ""},
        ],
    },
}


def duration_of(data: bytes, suffix: str) -> float:
    path = ""
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as stream:
            stream.write(data)
            path = stream.name
        return round(float(TinyTag.get(path).duration or 0), 3)
    finally:
        if path:
            os.unlink(path)


def exists(storage: StorageService, name: str) -> bool:
    try:
        storage.client.stat_object(storage.bucket_name, name)
        return True
    except S3Error as exc:
        if exc.code in {"NoSuchKey", "NoSuchObject"}:
            return False
        raise


def synthesize(storage: StorageService, tts: Any, question_id: int, index: int, text: str, overwrite: bool) -> dict[str, Any]:
    extension = tts.format or "mp3"
    name = f"questions/{question_id}/audio_{index}.{extension}"
    if exists(storage, name) and not overwrite:
        raise RuntimeError(f"Refusing to overwrite existing object {name}")
    audio = tts.synthesize(text)
    duration = duration_of(audio, f".{extension}")
    url = storage.upload_file(audio, name, f"audio/{extension}")
    return {"audio_url": url, "duration": duration}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("mind_map", type=Path)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    if not args.mind_map.is_file():
        raise FileNotFoundError(args.mind_map)
    if not args.apply:
        print("Will install complete demo resources for questions 2, 5, 9 and 12.")
        return

    storage = StorageService()
    tts = get_tts_service()
    payloads = copy.deepcopy(QUESTIONS)

    payloads[2].update(synthesize(storage, tts, 2, 0, payloads[2]["content"], args.overwrite))

    index = 0
    for dialogue in payloads[5]:
        dialogue["text"].update(synthesize(storage, tts, 5, index, dialogue["text"]["content"], args.overwrite))
        index += 1
        for question in dialogue["questions"]:
            question.update(synthesize(storage, tts, 5, index, question["content"], args.overwrite))
            index += 1

    payloads[9]["text"].update(synthesize(storage, tts, 9, 0, payloads[9]["text"]["content"], args.overwrite))
    for index, question in enumerate(payloads[9]["questions"], start=1):
        question.update(synthesize(storage, tts, 9, index, question["content"], args.overwrite))

    retelling_text = payloads[12]["text"]
    theme_audio = synthesize(storage, tts, 12, 0, retelling_text["theme"], args.overwrite)
    content_audio = synthesize(storage, tts, 12, 1, retelling_text["content"], args.overwrite)
    retelling_text["theme_audio_url"] = theme_audio["audio_url"]
    retelling_text["theme_duration"] = theme_audio["duration"]
    retelling_text["audio_url"] = content_audio["audio_url"]
    retelling_text["duration"] = content_audio["duration"]
    image_name = "questions/12/mind_map.png"
    if exists(storage, image_name) and not args.overwrite:
        raise RuntimeError(f"Refusing to overwrite existing object {image_name}")
    retelling_text["img_url"] = storage.upload_file(args.mind_map.read_bytes(), image_name, "image/png")

    db = SessionLocal()
    try:
        for question_id, payload in payloads.items():
            row = db.get(Question, question_id)
            if row is None:
                raise RuntimeError(f"Question {question_id} does not exist")
            validate_question_content(row.question_type, payload)
            row.content_json = payload
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
    print("Installed complete resources for questions 2, 5, 9 and 12.")


if __name__ == "__main__":
    main()
