"""운동 조회 함수. 운동 목록 화면과 운동 추가 창이 같은 검색 규칙과 순서를 쓴다."""

from django.db.models import Case, Q, Value, When

from workouts.selectors import COMMON_EXERCISES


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


def familiar_first(queryset):
    """널리 쓰는 기본 운동 → 한글 이름이 있는 운동 → 나머지 순서로 늘어놓는다."""
    rank = Case(
        When(external_id__in=COMMON_EXERCISES, then=Value(0)),
        When(Q(name_ko="") | Q(name_ko__isnull=True), then=Value(2)),
        default=Value(1),
    )
    return queryset.annotate(rank=rank).order_by("rank", "name_ko", "name_en", "id")
