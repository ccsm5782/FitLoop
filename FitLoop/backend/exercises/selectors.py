"""운동 조회 함수. 운동 목록 화면과 운동 추가 창이 같은 검색 규칙을 쓴다."""

from django.db.models import Q


def filter_exercises(queryset, params):
    """search(한글·영어 이름), muscle(주동근), equipment, level로 거른다."""
    search = params.get("search", "").strip()
    muscle = params.get("muscle", "").strip()
    equipment = params.get("equipment", "").strip()
    level = params.get("level", "").strip()

    if search:
        queryset = queryset.filter(
            Q(name_en__icontains=search)
            | Q(name_ko__icontains=search)
            | Q(external_id__icontains=search)
        )
    if muscle:
        queryset = queryset.filter(primary_muscles__icontains=muscle)
    if equipment:
        queryset = queryset.filter(equipment__iexact=equipment)
    if level:
        queryset = queryset.filter(level__iexact=level)
    return queryset
