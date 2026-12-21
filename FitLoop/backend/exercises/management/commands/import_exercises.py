import json
import shutil
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from exercises.models import Exercise
from exercises.names_ko import apply_names_ko


JSON_CANDIDATES = (
    "dist/exercises.json",
    "exercises.json",
    "data/exercises.json",
)


class Command(BaseCommand):
    help = "free-exercise-db 운동 JSON과 이미지를 가져옵니다."

    def add_arguments(self, parser):
        parser.add_argument("source", help="free-exercise-db 저장소 루트 또는 exercises.json 경로")
        parser.add_argument("--skip-images", action="store_true", help="이미지 복사를 생략합니다.")

    def handle(self, *args, **options):
        source = Path(options["source"]).expanduser().resolve()
        json_path, repository_root = self._find_json(source)
        try:
            raw = json.loads(json_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise CommandError(f"운동 JSON을 읽을 수 없습니다: {exc}") from exc

        rows = raw.get("exercises") if isinstance(raw, dict) else raw
        if not isinstance(rows, list):
            raise CommandError("운동 JSON 최상위는 배열 또는 exercises 배열을 가진 객체여야 합니다.")

        created = updated = skipped = copied = 0
        seen = set()
        static_root = Path(settings.BASE_DIR) / "static" / "exercises"
        static_root.mkdir(parents=True, exist_ok=True)

        with transaction.atomic():
            for index, row in enumerate(rows, start=1):
                external_id = str(row.get("id") or "").strip()
                name = str(row.get("name") or "").strip()
                if not external_id or not name or external_id in seen:
                    skipped += 1
                    continue
                seen.add(external_id)
                image_paths = self._normalize_images(row.get("images"))
                defaults = {
                    "name_en": name,
                    "force": row.get("force") or "",
                    "level": row.get("level") or "",
                    "mechanic": row.get("mechanic") or "",
                    "equipment": row.get("equipment") or "body only",
                    "primary_muscles": row.get("primaryMuscles") or [],
                    "secondary_muscles": row.get("secondaryMuscles") or [],
                    "instructions": row.get("instructions") or [],
                    "category": row.get("category") or "",
                    "image_paths": image_paths,
                    "is_active": True,
                }
                _, was_created = Exercise.objects.update_or_create(
                    external_id=external_id, defaults=defaults
                )
                created += int(was_created)
                updated += int(not was_created)

                if not options["skip_images"]:
                    for relative_path in image_paths:
                        if self._copy_image(repository_root, relative_path, static_root):
                            copied += 1

            # 원본 데이터에는 한글 이름이 없어서 exercises/names_ko.py에서 채운다
            named = apply_names_ko(Exercise)

        self.stdout.write(self.style.SUCCESS(
            f"완료: 전체={len(rows)}, 생성={created}, 수정={updated}, 건너뜀={skipped}, "
            f"이미지복사={copied}, 한글이름={named}"
        ))

    def _find_json(self, source):
        if source.is_file():
            return source, source.parent
        if not source.is_dir():
            raise CommandError(f"경로가 없습니다: {source}")
        for candidate in JSON_CANDIDATES:
            path = source / candidate
            if path.exists():
                return path, source
        raise CommandError("exercises.json을 찾지 못했습니다. dist/exercises.json 경로를 확인하세요.")

    @staticmethod
    def _normalize_images(images):
        if not isinstance(images, list):
            return []
        result = []
        for value in images:
            path = str(value).replace("\\", "/").lstrip("/")
            if path.startswith("exercises/"):
                path = path[len("exercises/"):]
            if path and ".." not in Path(path).parts:
                result.append(path)
        return result

    @staticmethod
    def _copy_image(repository_root, relative_path, static_root):
        candidates = (
            repository_root / "exercises" / relative_path,
            repository_root / "images" / relative_path,
            repository_root / relative_path,
        )
        source = next((path for path in candidates if path.is_file()), None)
        if source is None:
            return False
        destination = static_root / relative_path
        destination.parent.mkdir(parents=True, exist_ok=True)
        if not destination.exists() or source.stat().st_mtime > destination.stat().st_mtime:
            shutil.copy2(source, destination)
            return True
        return False
