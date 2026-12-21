"""운동 한글 이름. key는 free-exercise-db의 id(Exercise.external_id).

루틴 생성에서 우선 고르는 workouts.selectors.COMMON_EXERCISES(76개)를 모두 채웠다.
여기에 없는 운동은 name_ko가 비어 있고, 화면은 name_en을 보여 준다.
이름을 고치거나 추가한 뒤에는 `python manage.py apply_names_ko`로 DB에 반영한다.
"""

NAMES_KO = {
    # 가슴
    "Barbell_Bench_Press_-_Medium_Grip": "바벨 벤치 프레스",
    "Barbell_Incline_Bench_Press_-_Medium_Grip": "바벨 인클라인 벤치 프레스",
    "Dumbbell_Bench_Press": "덤벨 벤치 프레스",
    "Incline_Dumbbell_Press": "인클라인 덤벨 프레스",
    "Machine_Bench_Press": "머신 벤치 프레스",
    "Leverage_Chest_Press": "머신 체스트 프레스",
    "Pushups": "푸시업",
    "Incline_Push-Up": "인클라인 푸시업",
    "Decline_Push-Up": "디클라인 푸시업",
    "Dumbbell_Flyes": "덤벨 플라이",
    "Butterfly": "펙 덱 플라이",
    "Cable_Crossover": "케이블 크로스오버",
    # 등
    "Wide-Grip_Lat_Pulldown": "와이드 그립 랫 풀다운",
    "Pullups": "풀업",
    "Chin-Up": "친업",
    "Seated_Cable_Rows": "시티드 케이블 로우",
    "Bent_Over_Barbell_Row": "바벨 벤트오버 로우",
    "One-Arm_Dumbbell_Row": "원암 덤벨 로우",
    "Bent_Over_Two-Dumbbell_Row": "덤벨 벤트오버 로우",
    "Straight-Arm_Pulldown": "스트레이트 암 풀다운",
    "Underhand_Cable_Pulldowns": "언더그립 랫 풀다운",
    "Dumbbell_Shrug": "덤벨 슈러그",
    "Barbell_Deadlift": "바벨 데드리프트",
    "Leverage_High_Row": "머신 하이 로우",
    # 하체
    "Barbell_Squat": "바벨 스쿼트",
    "Goblet_Squat": "고블릿 스쿼트",
    "Dumbbell_Squat": "덤벨 스쿼트",
    "Bodyweight_Squat": "맨몸 스쿼트",
    "Leg_Press": "레그 프레스",
    "Hack_Squat": "핵 스쿼트",
    "Leg_Extensions": "레그 익스텐션",
    "Dumbbell_Lunges": "덤벨 런지",
    "Bodyweight_Walking_Lunge": "맨몸 워킹 런지",
    "Smith_Machine_Squat": "스미스 머신 스쿼트",
    "Squats_-_With_Bands": "밴드 스쿼트",
    "Romanian_Deadlift": "루마니안 데드리프트",
    "Stiff-Legged_Dumbbell_Deadlift": "덤벨 스티프 레그 데드리프트",
    "Lying_Leg_Curls": "라잉 레그 컬",
    "Seated_Leg_Curl": "시티드 레그 컬",
    "Ball_Leg_Curl": "짐볼 레그 컬",
    "One-Arm_Kettlebell_Swings": "원암 케틀벨 스윙",
    "Barbell_Hip_Thrust": "바벨 힙 스러스트",
    "Butt_Lift_Bridge": "글루트 브리지",
    "Single_Leg_Glute_Bridge": "싱글 레그 글루트 브리지",
    "Glute_Kickback": "글루트 킥백",
    "Standing_Calf_Raises": "스탠딩 카프 레이즈",
    "Seated_Calf_Raise": "시티드 카프 레이즈",
    "Calf_Raises_-_With_Bands": "밴드 카프 레이즈",
    # 어깨
    "Standing_Military_Press": "스탠딩 밀리터리 프레스",
    "Dumbbell_Shoulder_Press": "덤벨 숄더 프레스",
    "Machine_Shoulder_Military_Press": "머신 숄더 프레스",
    "Side_Lateral_Raise": "사이드 레터럴 레이즈",
    "Seated_Side_Lateral_Raise": "시티드 사이드 레터럴 레이즈",
    "Reverse_Flyes": "리버스 플라이",
    "Face_Pull": "페이스 풀",
    "Shoulder_Press_-_With_Bands": "밴드 숄더 프레스",
    "Lateral_Raise_-_With_Bands": "밴드 레터럴 레이즈",
    # 팔
    "Barbell_Curl": "바벨 컬",
    "Dumbbell_Bicep_Curl": "덤벨 바이셉스 컬",
    "Hammer_Curls": "해머 컬",
    "EZ-Bar_Curl": "EZ바 컬",
    "Preacher_Curl": "프리처 컬",
    "Concentration_Curls": "컨센트레이션 컬",
    "Triceps_Pushdown": "트라이셉스 푸시다운",
    "Triceps_Pushdown_-_Rope_Attachment": "로프 트라이셉스 푸시다운",
    "Standing_Dumbbell_Triceps_Extension": "덤벨 오버헤드 트라이셉스 익스텐션",
    "Bench_Dips": "벤치 딥스",
    "Tricep_Dumbbell_Kickback": "덤벨 킥백",
    "EZ-Bar_Skullcrusher": "EZ바 스컬 크러셔",
    # 코어
    "Plank": "플랭크",
    "Crunches": "크런치",
    "Dead_Bug": "데드 버그",
    "Reverse_Crunch": "리버스 크런치",
    "Side_Bridge": "사이드 플랭크",
    "Russian_Twist": "러시안 트위스트",
    "Cable_Crunch": "케이블 크런치",
}


def apply_names_ko(exercise_model):
    """NAMES_KO를 DB에 반영하고 바뀐 개수를 돌려준다.

    데이터 마이그레이션에서도 쓰므로 모델 클래스를 인자로 받는다.
    """
    updated = 0
    for exercise in exercise_model.objects.filter(external_id__in=NAMES_KO):
        name_ko = NAMES_KO[exercise.external_id]
        if exercise.name_ko != name_ko:
            exercise.name_ko = name_ko
            exercise.save(update_fields=["name_ko"])
            updated += 1
    return updated
