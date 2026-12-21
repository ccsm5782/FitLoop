from django.core.management.base import BaseCommand

from exercises.models import Exercise
from exercises.names_ko import NAMES_KO, apply_names_ko


class Command(BaseCommand):
    help = "exercises/names_ko.py의 한글 운동명을 DB에 반영합니다."

    def handle(self, *args, **options):
        updated = apply_names_ko(Exercise)
        self.stdout.write(self.style.SUCCESS(f"완료: 한글 이름 {len(NAMES_KO)}개 중 {updated}개 갱신"))
