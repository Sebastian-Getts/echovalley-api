"""Install the shared, fixed narration audio in the configured development environment.

The script deliberately refuses to overwrite existing MinIO objects unless
``--overwrite`` is supplied. Database changes are committed only after every
audio file has been uploaded and verified.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from minio.error import S3Error
from tinytag import TinyTag

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.database import SessionLocal  # noqa: E402
from app.models.question_type import QuestionType  # noqa: E402
from app.services.storage_service import StorageService  # noqa: E402


MANIFEST = {
    1: [
        (
            "title_description",
            "一、模仿朗读。听下面短文，短文播放一遍，你有50秒钟的时间准备，然后模仿朗读，当听到开始录音的信号后，立即在50秒钟内朗读短文，当听到要求停止录音的信号时，停止朗读。",
            "01_模仿朗读_开场.mp3",
        )
    ],
    2: [
        (
            "title_content",
            "二、信息获取。第一节，听选信息。听三段对话，每段播放两遍。各段播放后有两个问题。请根据所听到的问题和括号内的提示，选择正确的信息在8秒钟内口头回答。",
            "02_听选信息_总开场.mp3",
        ),
        (
            "title_content",
            "听第一段对话，回答第1至2两个问题。现在你有10秒的阅题时间。",
            "02_听选信息_01_第一段对话.mp3",
        ),
        (
            "title_content",
            "听第二段对话，回答第3至4两个问题。现在你有10秒的阅题时间。",
            "02_听选信息_02_第二段对话.mp3",
        ),
        (
            "title_content",
            "听第三段对话，回答第5至6两个问题。现在你有10秒的阅题时间。",
            "02_听选信息_03_第三段对话.mp3",
        ),
    ],
    3: [
        (
            "audio_content",
            "第二节，回答问题。听下面一段短文，短文播放两遍，请根据所听内容，回答第7至第10四个问题。当听到开始录音的信号后，立即在8秒钟内口头回答。现在，你有15秒钟的时间阅读这四个问题。",
            "03_回答问题_开场.mp3",
        )
    ],
    4: [
        (
            "audio_content",
            "三、短文复述及提问。第一节，短文复述。你将听到",
            "04_短文复述及提问_第一节_01_开场.mp3",
        ),
        (
            "audio_content",
            "录音播放两遍。请根据所听到的内容，依据思维导图的提示，在60秒内复述短文。现在，你有15秒钟的时间阅读思维导图。",
            "04_短文复述及提问_第一节_02_复述要求.mp3",
        ),
        (
            "audio_content",
            "第二节，提问。你希望了解更多信息，请根据以下提示向她或他提两个问题，每个问题有15秒钟的准备时间和8秒钟的提问时间。",
            "04_短文复述及提问_第二节_提问要求.mp3",
        ),
    ],
}


def object_exists(storage: StorageService, object_name: str) -> bool:
    try:
        storage.client.stat_object(storage.bucket_name, object_name)
        return True
    except S3Error as exc:
        if exc.code in {"NoSuchKey", "NoSuchObject", "NoSuchBucket"}:
            return False
        raise


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("audio_dir", type=Path)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()

    storage = StorageService()
    prepared: dict[int, list[dict[str, object]]] = {}

    for type_id, entries in MANIFEST.items():
        prepared[type_id] = []
        for index, (text_key, text, filename) in enumerate(entries):
            source = args.audio_dir / filename
            if not source.is_file():
                raise FileNotFoundError(source)
            duration = round(float(TinyTag.get(str(source)).duration or 0), 3)
            object_name = f"preface/{type_id}/audio_{index}.mp3"
            prepared[type_id].append(
                {
                    "text_key": text_key,
                    "text": text,
                    "source": source,
                    "duration": duration,
                    "object_name": object_name,
                }
            )
            print(f"{object_name}: {duration:.3f}s <- {filename}")

    if not args.apply:
        print("Dry run complete. Pass --apply to upload and update the database.")
        return

    for entries in prepared.values():
        for item in entries:
            object_name = str(item["object_name"])
            if object_exists(storage, object_name) and not args.overwrite:
                raise RuntimeError(
                    f"Refusing to overwrite {object_name}; pass --overwrite explicitly"
                )
            storage.client.fput_object(
                storage.bucket_name,
                object_name,
                str(item["source"]),
                content_type="audio/mpeg",
            )
            stat = storage.client.stat_object(storage.bucket_name, object_name)
            if stat.size != Path(item["source"]).stat().st_size:
                raise RuntimeError(f"Uploaded size mismatch for {object_name}")

    base_url = storage.get_public_base_url()
    db = SessionLocal()
    try:
        for type_id, entries in prepared.items():
            question_type = db.get(QuestionType, type_id)
            if question_type is None:
                raise RuntimeError(f"Question type {type_id} does not exist")
            payload = []
            for item in entries:
                payload.append(
                    {
                        str(item["text_key"]): str(item["text"]),
                        "audio_url": base_url + str(item["object_name"]),
                        "duration": item["duration"],
                    }
                )
            question_type.preface_text = json.dumps(payload, ensure_ascii=False)
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()

    print(f"Installed 9 files in {storage.bucket_name} and updated 4 question types.")


if __name__ == "__main__":
    main()
