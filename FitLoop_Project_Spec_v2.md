# FitLoop 프로젝트 통합 명세서 v2

> **한 줄 소개:** AI 기반 개인 맞춤형 운동 루틴 생성·성장 분석 및 운동 후기 공유 플랫폼
>
> **슬로건:** 기록할수록 나에게 맞아지는 운동 루틴
>
> **기준:** 2인(최성민, 김유민) · 개발 2026-12-11 ~ 12-22 평일 8일 · 12-24 발표 · Django + DRF + Simple JWT + SQLite / Vue 3 · SSAFY GMS
>
> **문서 버전:** v2 (2026-12-11)

---

## 0. 이 문서에 대해

이 문서는 기존 설계 패키지의 파일 7개를 **하나로 합친 단일 기준 문서**입니다.

| 기존 파일 | v2에서 들어간 위치 |
| --- | --- |
| `00_INTEGRATION_NOTE.md` | 이 절 |
| `01_FitLoop_Project_Spec.md` (v1 명세 + 커뮤니티 추가분) | 1~22절 |
| `02_AI_Implementation_Master_Prompt.md` | 부록 A |
| `03_Exercise_Import_Guide.md` | 11절 |
| `04_Community_and_Exercise_Images_Addendum.md` | 1~22절에 합침 |
| `routine_response.schema.json`, `inbody_response.schema.json` | 부록 B, C |

v1처럼 "기존 내용은 그대로 두고 뒤에 추가"하지 않고, **본문 자체를 고쳐서 서로 어긋나는 문장이 남지 않게** 했습니다. AI 코딩 도구에는 이 파일 하나만 주면 됩니다.

### v1 대비 확정 변경 사항 (2026-12-11)

| 항목 | v1 | v2 |
| --- | --- | --- |
| 커뮤니티 | Could(시간 여유 시), 일정이 밀리면 제외 | **Must**: 완료 운동 후기 공유, 좋아요, 댓글 (12회차 필수 요구사항) |
| 운동 사진 | 라이선스가 불명확하면 사용 안 함 | **Must**: 데이터셋 이미지를 static으로 제공, 주요 화면에 표시 |
| 운동 데이터 | strength 100~200개 우선 import | **880개 전체 + 이미지 1,746장(약 99MB) 전체 사용** (12회차 "데이터 500개 이상" 충족) |
| 라이선스 | clone 후 확인 필요 | **Unlicense(퍼블릭 도메인) 확인 완료**: JSON과 이미지 모두 복사·수정·재배포 가능 |
| 역할 분담 | 백엔드 / 프론트엔드 | **기능 단위**: 각자 자기 기능의 Django API와 Vue 화면을 함께 맡음 |
| 일정 | 7일 | **평일 8일**(12/11~12/22), 12/23 발표 준비, 12/24 발표 |
| 게시물·댓글 수정 | 추가분에서 게시물 수정은 Must, 댓글 수정은 목록 밖 | 동일하게 유지: **게시물 수정 Must**, 댓글 수정 Should (12회차 명세는 커뮤니티를 필수로만 명시) |
| 인증 | SimpleJWT | 동일 (Simple JWT) |

---

## 1. 프로젝트 목표

FitLoop는 사용자의 신체 정보, 운동 목적, 경험, 일정, 부상·통증 정보를 바탕으로 **4주 운동 계획**을 생성한다.

- 사용자는 데이터셋의 **운동 사진과 설명**을 보며 루틴을 수행하고, 실제 중량·횟수·세트를 기록한다.
- 종목별 만족도와 체감 난도(RPE), 통증 여부를 남기면 운동 선호도와 다음 주 계획에 반영된다.
- 통증이 생기면 해당 종목을 즉시 중단하고 안전한 대체 운동을 고를 수 있다.
- 인바디 결과지나 앱 화면 이미지를 올리면 AI가 체성분 6개 항목과 인바디 점수, 부위별 근육으로 변환하고, 사용자가 확인·수정한 숫자만 저장한다.
- 운동을 완료한 사용자는 **수행한 루틴과 후기를 커뮤니티에 공유**하고, 다른 사용자의 게시물에 좋아요와 댓글을 남긴다.

---

## 2. MVP 범위

### Must: 시연 전 반드시 완성

**인증·프로필**
1. Simple JWT 회원가입·로그인·토큰 갱신
2. 운동 프로필 등록·수정과 면책 동의

**운동 데이터·사진**
3. free-exercise-db 880개 운동 조회·검색·상세
4. 운동 사진 표시(목록 썸네일, 수행 화면 시작·종료 자세, 대체 모달), 사진이 없으면 placeholder

**AI 운동 계획**
5. GMS 프록시로 4주 루틴 JSON 생성 → 검증 → DB 저장 (DB에 있는 운동만 허용)
6. 오늘 / 주간 계획 조회

**운동 수행·피드백**
7. 세트별 중량·횟수·완료 여부, 종목별 만족도(0~5), RPE(1~10), 통증 기록
8. 만족도를 ExercisePreference에 누적
9. 기구가 없을 때 같은 주동근 중심의 대체 운동 선택 (DB 규칙)
10. 통증 발생 운동의 즉시 대체 안내
11. 운동 완료 → 출석·Streak 갱신

**대시보드**
12. 볼륨, 예상 1RM, 주간 횟수, 완료율, 현재 Streak, 체성분 변화 차트

**인바디**
13. 인바디 이미지 분석 → 확인·수정 → 체성분 숫자 저장
14. 분석 성공·실패와 관계없이 업로드 임시 파일 삭제

**커뮤니티**
15. 완료한 본인 운동 세션을 골라 후기 게시 (routine_snapshot 저장)
16. 최신순 게시물 목록·상세
17. 좋아요 등록·취소 (중복 불가)
18. 댓글 목록·작성, 본인 댓글 삭제, **본인 게시물 수정·삭제**
19. 게시물·댓글 작성자 권한 검사

### Should: Must가 끝난 뒤 (D7 심화)
- 주간 피드백을 이용한 다음 주 AI 루틴 재조정 (**최성민**)
- 댓글 수정, 커뮤니티 페이지네이션 (**김유민**)
- 부위별 수행량 차트, 최고 Streak
- 대체 후보 점수 고도화, 선호·비선호 운동의 AI 프롬프트 반영
- 통증 발생 시 GMS로 즉시 계획 조정
- 인바디 촬영 가이드와 직접 만든 예시 이미지
- 루틴 재생성 횟수 제한과 AI 실패 재시도 UX
- 운동 상세 화면의 instructions 표시, 상세 중량·횟수 공개 여부 선택

### Could: 시간 여유 시
- 캘린더 뷰, 배지·축하 애니메이션, 루틴 캘린더
- 무한 스크롤, 내 게시물 모아보기, 인기순 정렬
- 운동명 전체 한글화, 인바디 확장 항목, 운동별 상세 통계 필터
- 소셜 로그인, 알림, 식단, 루틴 스크랩

### 명시적 제외
- 의료 진단·치료, 실시간 자세 판정, 결제, 채팅, 운영자 CMS
- 인바디 원본 이미지 영구 보관
- 커뮤니티: 팔로우, 해시태그, 인기 랭킹, 사용자 사진·영상 첨부, 대댓글, 실시간 알림, 신고·차단·관리자 모더레이션
  (공개 운영으로 발전시킬 때 신고·차단·관리자 삭제·이용 정책을 추가한다)

### 중단 기준 (D6, 12/18 전체 통합일)

12/18까지 아래 흐름이 끝까지 연결되지 않으면 Should·Could 작업을 중단하고 통합·버그 수정에 집중한다.

```txt
로그인 → 프로필 등록 → AI 루틴 생성 → 오늘의 운동 조회 → 운동 사진 확인
→ 운동 수행 기록 → 운동 완료 → 후기 게시 → 좋아요·댓글 → 대시보드 조회
```

**우선 축소할 기능**
1. 주간 AI 재조정 → Django 규칙 기반 요약으로 대체
2. 게시물 수정 전용 화면 → 상세 화면 모달로 대체, 댓글은 작성·삭제만
3. 대체 운동 고도화 → DB 근육 부위 비교만
4. 운동명 한글화 → 주요 운동만
5. 고급 대시보드 → 볼륨, 1RM, 완료율, Streak, 체성분만
6. 인바디 → 기본 6개 항목만
7. 캘린더·애니메이션 → 제외

**축소하면 안 되는 기능:** 회원가입·로그인, AI 루틴 생성, 운동 사진, 세트·중량·횟수 기록, 만족도, 운동 완료, 후기 작성, 커뮤니티 목록·상세, 좋아요, 댓글 작성·삭제, 인바디 기본 추출

---

## 3. 사용자 입력

### 초기 프로필
- 생년 또는 나이, 성별(선택·미응답 허용), 키, 체중
- 목표: 감량 / 근비대 / 체력 / 건강관리
- 수준: 초급 / 중급 / 고급
- 주당 가능 일수(1~7)와 희망 요일(선택), 회당 시간(20~180분), 장소(헬스장 / 집 / 야외)
- 집중 부위(복수 선택)
- 부상·통증 부위와 설명(선택)
- 면책 안내 확인

초기 입력에서 사용 기구와 주관식 선호·기피 운동은 받지 않는다. 실제 수행 만족도와 교체 이력으로 선호도를 누적한다.

### 면책 문구
> FitLoop의 운동 추천은 일반적인 정보 제공을 위한 것이며 의료적 진단이나 처방을 대체하지 않습니다. 통증, 어지럼증 또는 이상 증상이 있으면 즉시 운동을 중단하고 의료 전문가와 상담하세요.

### 운동 사진 주의 문구 (운동 상세·수행 화면)
> 사진은 운동 동작을 이해하기 위한 참고 자료입니다. 통증이나 이상 증상이 느껴지면 즉시 운동을 중단하세요.

---

## 4. 핵심 사용자 흐름

1. 회원가입·로그인 → 프로필 입력 → 면책 확인
2. 4주 플랜 생성 → AI 결과 검증 → Plan / Week / Day / Exercise 저장
3. 오늘 운동 시작 → 운동 사진 확인 → 세트 기록 → 종목 완료 → RPE·통증·만족도 기록
4. 기구 부재·통증 → 대체 후보 조회(사진 포함) → 사용자 선택 → 교체 이력 저장
5. 필수 종목을 모두 완료하면 해당 날짜 출석 인정 → Streak 갱신
6. 주간 종료 시 집계 피드백으로 다음 주 조정
7. 완료 운동 선택 → 공개 범위 확인 → 제목·후기 작성 → 커뮤니티 게시 → 좋아요·댓글
8. 인바디 이미지 업로드 → AI 구조화 → 임시 이미지 삭제 → 확인·수정 후 저장
9. 대시보드에서 운동·체성분 변화 확인

```mermaid
flowchart TB
    A[회원가입·로그인] --> B[운동 프로필 등록]
    B --> C[GMS AI 루틴 생성]
    C --> D[4주 운동 프로그램]
    D --> F[오늘의 운동]
    F --> G[운동 사진·설명 확인]
    G --> H[세트·중량·횟수 기록]
    H --> I[만족도·RPE·통증 기록]
    I --> J[운동 완료]
    J --> K[출석·Streak 갱신]
    J --> L[성장 대시보드]
    I --> M[운동 선호도 누적]
    M --> N[다음 주 루틴 조정]
    N --> D
    F --> O{기구 없음 또는 통증}
    O --> P[대체 후보 조회]
    P --> G
    J --> R[운동 후기 작성]
    R --> T[커뮤니티 피드]
    T --> V[좋아요 등록·취소]
    T --> W[댓글 작성]
    X[인바디 이미지 업로드] --> Y[GMS 이미지 분석]
    Y --> Z[원본 이미지 삭제]
    Z --> AB[사용자 확인·수정]
    AB --> AC[체성분 저장]
    AC --> L
```

---

## 5. 화면 목록과 목업

### 라우트
| 경로 | 화면 |
| --- | --- |
| `/login`, `/signup` | 로그인, 회원가입 |
| `/onboarding` | 운동 프로필·면책 동의 |
| `/dashboard` | 성장 대시보드 |
| `/plans`, `/plans/:id` | 4주 플랜, 주간 계획 |
| `/workout/today`, `/workout/sessions/:id` | 오늘의 운동, 운동 수행 |
| `/exercises/:id` | 운동 상세 (사진, 근육, 기구) |
| `/body-compositions`, `/body-compositions/upload`, `/body-compositions/confirm` | 체성분 목록, 업로드, 확인·수정 |
| `/community` | 최신순 커뮤니티 피드 |
| `/community/new` | 운동 후기 작성 |
| `/community/:id` | 게시물 상세·댓글 |
| `/community/:id/edit` | 본인 게시물 수정 (시간이 없으면 상세 화면 모달로 대체) |
| `/profile` | 프로필 수정 |

### 대시보드
```text
┌ FitLoop ───────────────────────────── [프로필]
│ 🔥 7일 연속 달성     이번 주 3/4회     완료율 82%
├────────────────────────────────────────────
│ [오늘의 루틴] 하체 · 55분       [운동 시작]
├──────────────────────┬─────────────────────
│ 운동 볼륨 추이 Line  │ 예상 1RM 추이 Line
├──────────────────────┼─────────────────────
│ 부위별 수행량 Bar    │ 최근 체성분 변화
└──────────────────────┴─────────────────────
```

### 운동 수행
```text
오늘의 운동  진행률 2/5
스쿼트  [대체 운동 찾기]
[시작 자세 사진] [종료 자세 사진]
※ 사진은 운동 동작을 이해하기 위한 참고 자료입니다.
1세트 [60kg] [10회] ✓
2세트 [60kg] [10회] ✓       [+ 세트]
만족도 ☆☆☆☆☆   체감 난도(RPE) [7]
통증 [없음 ▼]  메모 [...]
                         [종목 완료]
```

### 인바디 업로드
```text
[좋은 예] 종이 전체가 보이고 수치가 선명한 정면 사진
- 빛 반사·그림자를 피하세요.
- 결과지를 자르지 말고 수치와 단위가 보이게 촬영하세요.
- 앱 화면은 한 장에 주요 6개 수치가 보이게 캡처하세요.
[파일 선택] → [분석]
분석 결과: 날짜/체중/골격근량/체지방량/체지방률/BMI
"AI 결과가 정확한지 확인·수정한 뒤 저장해 주세요."
```

### 커뮤니티 피드
```text
┌ FitLoop 운동 후기 ─────────────────── [후기 작성]
│ 민수 · 오늘 · 🔥 12일 연속 달성
│ 목표 중량을 달성한 하체 운동
│ 스쿼트 4세트 · 레그프레스 3세트 · 레그컬 3세트
│ 총 볼륨 6,240kg
│ "마지막 세트가 힘들었지만 모두 완료했습니다."
│ ♡ 14   댓글 3                         [상세]
├────────────────────────────────────────────
│ 지수 · 어제
│ 상체 루틴 5종목 · 총 볼륨 4,820kg
│ ♥ 8    댓글 1
└────────────────────────────────────────────
```

### 후기 작성
```text
공유할 완료 운동 [2026-12-16 하체 루틴 ▼]
┌ 루틴 미리보기 ────────────────────────────
│ 스쿼트 4세트 · 레그프레스 3세트 · 레그컬 3세트
│ 총 볼륨 6,240kg
└───────────────────────────────────────────
제목 [목표 중량을 달성한 하체 운동          ]
후기 [오늘 운동은 어땠나요?                  ]
공개 정보 [✓ 종목/세트] [✓ 총 볼륨] [ ] 상세 중량·횟수
                                         [게시하기]
```

---

## 6. 기술 구조

| 영역 | 기술 |
| --- | --- |
| Frontend | Vue 3, Vite, Vue Router, Pinia, Axios |
| UI | CSS 또는 Bootstrap/Tailwind 중 한 가지 |
| Chart | Chart.js |
| Backend | Python, Django, Django REST Framework |
| 인증 | Simple JWT |
| Database | SQLite |
| AI | SSAFY GMS 내부 프록시 (Base URL, 키 헤더, 모델명은 환경변수로 분리) |
| 운동 데이터 | free-exercise-db (880개, Unlicense) |
| 운동 이미지 | Django static (`static/exercises/`) |
| 인바디 이미지 | Django 임시 업로드, AI 처리의 `finally`에서 삭제 |
| API 문서 | drf-spectacular (선택) |
| 협업 | GitLab, Notion |

```mermaid
flowchart LR
    USER[사용자] --> VUE[Vue 3 SPA]
    VUE -->|REST API + JWT| DJANGO[Django REST Framework]
    DJANGO --> DB[(SQLite)]
    DJANGO --> GMS[SSAFY GMS Proxy]
    DJANGO --> STATIC[운동 정적 이미지]
    GMS --> ROUTINE[AI 운동 루틴 생성]
    GMS --> INBODY[인바디 이미지 분석]
    VUE --> CHART[Chart.js 대시보드]
```

### 보안 원칙
- **Vue에서 GMS를 직접 호출하지 않는다.** GMS 키는 Django `.env`에만 두고 Django만 프록시를 호출한다 (`Vue → Django → GMS`).
- 인증 사용자가 소유한 객체만 조회·수정한다.
- 로그에 남기면 안 되는 정보: GMS API Key, 인바디 원본 이미지, 이미지 Base64, 통증 상세 정보, 전체 사용자 프로필, JWT Access Token

---

## 7. 저장소 구조

```text
fitloop/
├─ backend/
│  ├─ config/{settings.py,urls.py}
│  ├─ accounts/{models.py,serializers.py,views.py,urls.py}
│  ├─ exercises/{models.py,services.py,serializers.py,views.py,
│  │             management/commands/import_exercises.py}
│  ├─ workouts/{models.py,serializers.py,views.py,services.py,selectors.py}
│  ├─ bodymetrics/{models.py,serializers.py,views.py,services.py}
│  ├─ community/{models.py,serializers.py,views.py,urls.py,permissions.py,tests.py}
│  ├─ ai/{client.py,prompts.py,schemas.py,exceptions.py}
│  ├─ fixtures/exercises.normalized.json
│  ├─ static/exercises/<external_id>/{0.jpg,1.jpg}
│  ├─ requirements.txt
│  └─ .env.example
├─ frontend/
│  └─ src/
│     ├─ api/{client.js,auth.js,plans.js,workouts.js,bodyMetrics.js,community.js}
│     ├─ stores/{auth.js,plan.js,workout.js}
│     ├─ views/
│     │  ├─ DashboardView.vue, OnboardingView.vue, PlanView.vue,
│     │  ├─ WorkoutView.vue, BodyUploadView.vue,
│     │  └─ CommunityListView.vue, CommunityPostCreateView.vue, CommunityPostDetailView.vue
│     ├─ components/
│     │  ├─ charts/, workout/, common/
│     │  ├─ exercise/{ExerciseImageGallery.vue,ExerciseImagePlaceholder.vue}
│     │  └─ community/{CommunityPostCard.vue,RoutineSnapshotCard.vue,WorkoutSessionPicker.vue,
│     │               LikeButton.vue,CommentList.vue,CommentForm.vue}
│     └─ router/index.js
└─ README.md
```

---

## 8. 데이터 모델

### UserProfile (User 1:1)
user, birth_year?, gender, height_cm, weight_kg, goal, level, days_per_week, minutes_per_session, location, focus_muscles(JSON), pain_areas(JSON), pain_note, disclaimer_agreed_at

### Exercise
external_id(unique), name_en, name_ko, level, category, mechanic?, force?, equipment, primary_muscles(JSON), secondary_muscles(JSON), instructions(JSON), **image_paths(JSON, default=list)**, is_active

- `image_paths`에는 `"<external_id>/0.jpg"` 같은 상대 경로를 저장하고, serializer가 `image_urls` 배열을 만들어 반환한다.
- 이미지별 순서·설명·출처를 따로 관리해야 하면 나중에 ExerciseImage 1:N 모델로 분리한다.

### ExercisePreference (User M:N Exercise 중간 모델)
user, exercise, rating_avg, rating_count, replace_out_count, replace_in_count, last_rating
- 종목 완료 시 별점 누적: `new_avg = (old_avg × count + rating) / (count + 1)`
- AI에는 상위 선호·하위 비선호를 각각 최대 5개만 전달

### WorkoutPlan
user, title, goal, start_date, end_date, status, source(AI/MANUAL), generation_version, created_at

### PlanWeek
plan, week_number(1~4), focus, adjustment_reason

### WorkoutDay
week, scheduled_date, title, estimated_minutes, status(PLANNED/IN_PROGRESS/COMPLETED/SKIPPED), completed_at

### PlannedExercise (WorkoutDay M:N Exercise 중간 모델)
workout_day, exercise, order, target_sets, target_reps_min/max, target_weight?, rest_seconds, notes, is_required, replaced_from?(self FK)

### WorkoutSession
user, workout_day, started_at, ended_at, status, overall_rpe?, fatigue?, pain_occurred, pain_area?, feedback_note

### ExerciseLog
session, planned_exercise, exercise, satisfaction(0~5), rpe(1~10)?, pain_occurred, pain_area?, note

### SetLog
exercise_log, set_number, weight_kg, reps, completed

### ReplacementHistory
user, workout_day, from_exercise, to_exercise, reason(NO_EQUIPMENT/PAIN/PREFERENCE), created_at

### Attendance
user, date, workout_day, achieved_at (같은 날 중복 출석 방지)

### BodyComposition
user, measured_at, weight_kg, skeletal_muscle_mass_kg, body_fat_mass_kg, body_fat_percentage, bmi, inbody_score?, segmental_muscle?(JSON), extraction_confidence?, source(IMAGE/MANUAL), ai_raw_json?(개발 시 최소화), user_confirmed, created_at
- **인바디 원본 경로를 DB에 저장하지 않는다.**

### CommunityPost
- author: User FK, CASCADE
- workout_session: WorkoutSession OneToOne, SET_NULL, null 허용
- title: CharField(max_length=100)
- content: TextField(max_length=2000)
- routine_snapshot: JSONField(default=dict)
- show_set_details: BooleanField(default=False)
- created_at, updated_at

게시 당시 공개할 운동 기록을 `routine_snapshot`에 저장한다. 원본 운동 기록이 수정·삭제돼도 게시 내용이 바뀌지 않게 하기 위해서다.

```json
{
  "workout_date": "2026-12-16",
  "title": "하체 루틴",
  "total_volume_kg": 6240,
  "exercises": [
    {
      "exercise_id": 15,
      "name": "Barbell Squat",
      "image_url": "/static/exercises/Barbell_Squat/0.jpg",
      "completed_sets": 4,
      "sets": null
    }
  ]
}
```

`show_set_details=false`이면 `sets`는 null로 저장한다. 종목명, 완료 세트 수, 총 볼륨은 기본 공개한다.

### PostLike (User M:N CommunityPost 중간 모델)
- user: User FK, CASCADE
- post: CommunityPost FK, related_name=likes, CASCADE
- created_at
- UniqueConstraint(fields=[user, post])

### Comment
- post: CommunityPost FK, related_name=comments, CASCADE
- author: User FK, CASCADE
- content: CharField(max_length=500)
- created_at, updated_at
- 1단 댓글만 사용 (parent 필드 없음)

---

## 9. 관계와 제약

```mermaid
erDiagram
    USER ||--|| USER_PROFILE : has
    USER ||--o{ WORKOUT_PLAN : owns
    WORKOUT_PLAN ||--o{ PLAN_WEEK : contains
    PLAN_WEEK ||--o{ WORKOUT_DAY : contains
    WORKOUT_DAY ||--o{ PLANNED_EXERCISE : contains
    EXERCISE ||--o{ PLANNED_EXERCISE : assigned
    USER ||--o{ WORKOUT_SESSION : performs
    WORKOUT_SESSION ||--o{ EXERCISE_LOG : contains
    EXERCISE ||--o{ EXERCISE_LOG : performed
    EXERCISE_LOG ||--o{ SET_LOG : contains
    USER ||--o{ EXERCISE_PREFERENCE : accumulates
    EXERCISE ||--o{ EXERCISE_PREFERENCE : receives
    USER ||--o{ REPLACEMENT_HISTORY : makes
    USER ||--o{ ATTENDANCE : achieves
    USER ||--o{ BODY_COMPOSITION : owns
    USER ||--o{ COMMUNITY_POST : writes
    WORKOUT_SESSION |o--o| COMMUNITY_POST : shared_as
    USER ||--o{ POST_LIKE : creates
    COMMUNITY_POST ||--o{ POST_LIKE : receives
    USER ||--o{ COMMENT : writes
    COMMUNITY_POST ||--o{ COMMENT : contains
```

**1:N**
- User 1:N WorkoutPlan, WorkoutSession, BodyComposition, Attendance, ReplacementHistory, CommunityPost, Comment
- WorkoutPlan 1:N PlanWeek 1:N WorkoutDay 1:N PlannedExercise
- WorkoutSession 1:N ExerciseLog 1:N SetLog
- CommunityPost 1:N Comment

**M:N (중간 모델)**
- WorkoutDay M:N Exercise through PlannedExercise
- User M:N Exercise through ExercisePreference
- User M:N CommunityPost through PostLike

**1:1**
- User 1:1 UserProfile
- WorkoutSession 0..1 : 1 CommunityPost (완료 세션 하나당 게시물 하나)

**제약**
- unique(plan, week_number), unique(user, date) (Attendance), unique(session, planned_exercise) (권장)
- unique(user, post) (PostLike), unique(workout_session) (CommunityPost)
- 중량, 횟수, 만족도, RPE는 serializer에서 범위 검증

---

## 10. REST API

### 인증·프로필·운동
| Method | URL | 설명 | 담당 |
| --- | --- | --- | --- |
| POST | `/api/auth/signup/` | 가입 | 김유민 |
| POST | `/api/auth/token/` | JWT 발급 | 김유민 |
| POST | `/api/auth/token/refresh/` | 갱신 | 김유민 |
| GET/PATCH | `/api/profile/` | 프로필 | 김유민 |
| GET | `/api/exercises/?search=&muscle=&equipment=` | 운동 검색 (`image_urls` 포함) | 김유민 |
| GET | `/api/exercises/{id}/` | 운동 상세 | 김유민 |
| GET | `/api/exercises/{id}/alternatives/` | 대체 후보 (사진 포함) | 김유민 |

### 계획·수행
| Method | URL | 설명 | 담당 |
| --- | --- | --- | --- |
| POST | `/api/plans/generate/` | 4주 AI 생성 | 최성민 |
| GET | `/api/plans/current/` | 현재 플랜 | 최성민 |
| POST | `/api/plans/{id}/adjust-next-week/` | 다음 주 조정 (Should) | 최성민 |
| GET | `/api/workouts/today/` | 오늘 계획 | 최성민 |
| POST | `/api/workout-days/{id}/start/` | 세션 시작 | 최성민 |
| POST | `/api/workout-days/{id}/replace/` | 운동 교체 | 김유민 |
| GET | `/api/sessions/{id}/` | 세션과 기록 조회 (화면 새로고침용) | 최성민 |
| POST | `/api/sessions/{id}/logs/` | 종목·세트 기록 | 최성민 |
| POST | `/api/sessions/{id}/complete/` | 완료·피드백·출석 | 최성민 (출석 로직은 김유민) |
| GET | `/api/workout-sessions/completed/?unposted=true` | 공유 가능한 완료 운동 | 최성민 |

### 대시보드·인바디
| Method | URL | 설명 | 담당 |
| --- | --- | --- | --- |
| GET | `/api/dashboard/summary/?period=30d` | 운동 지표 | 김유민 |
| POST | `/api/body-compositions/extract/` | 이미지 분석, 숫자 임시 반환 (저장 안 함) | 최성민 |
| POST | `/api/body-compositions/` | 사용자 확인 수치 저장 | 최성민 |
| GET | `/api/body-compositions/` | 변화 목록 | 최성민 |
| DELETE | `/api/body-compositions/{id}/` | 본인 기록 삭제 | 김유민 |

### 커뮤니티
| Method | URL | 설명 | 담당 |
| --- | --- | --- | --- |
| GET | `/api/community/posts/` | 최신순 게시물 목록 | 김유민 |
| POST | `/api/community/posts/` | 완료 운동 후기 작성 | 김유민 |
| GET | `/api/community/posts/{id}/` | 게시물·루틴·댓글 상세 | 김유민 |
| PATCH | `/api/community/posts/{id}/` | 본인 게시물 수정 | 김유민 |
| DELETE | `/api/community/posts/{id}/` | 본인 게시물 삭제 | 김유민 |
| PUT | `/api/community/posts/{id}/like/` | 좋아요 등록 | 김유민 |
| DELETE | `/api/community/posts/{id}/like/` | 좋아요 취소 | 김유민 |
| GET | `/api/community/posts/{id}/comments/` | 댓글 목록 | 김유민 |
| POST | `/api/community/posts/{id}/comments/` | 댓글 작성 | 김유민 |
| PATCH | `/api/community/comments/{id}/` | 본인 댓글 수정 (Should) | 김유민 |
| DELETE | `/api/community/comments/{id}/` | 본인 댓글 삭제 | 김유민 |

### 응답 정책
- AI 결과는 그대로 저장하지 않는다. 검증 순서: `JSON 파싱 → JSON Schema → exercise_id 존재 → 세트·횟수·휴식 범위 → 날짜·주차 중복 → transaction 저장`
- `/extract/`는 분석 결과만 반환하고, BodyComposition 저장은 별도 POST로 한다.
- 인증 사용자가 소유한 객체만 조회·수정한다 (다른 사용자 객체는 403/404).

### 게시물 목록 응답
목록에 author, routine_snapshot, like_count, comment_count, is_liked를 포함한다. `select_related` / `prefetch_related`와 `annotate(Count)`로 N+1 조회를 막는다.

```json
{
  "id": 31,
  "author": {"id": 4, "username": "fitminsu"},
  "title": "목표 중량을 달성한 하체 운동",
  "content": "마지막 세트까지 완료했습니다.",
  "routine_snapshot": {
    "workout_date": "2026-12-16",
    "title": "하체 루틴",
    "total_volume_kg": 6240,
    "exercises": [
      {"name": "Barbell Squat", "completed_sets": 4, "sets": null}
    ]
  },
  "like_count": 14,
  "comment_count": 3,
  "is_liked": true,
  "created_at": "2026-12-16T20:10:00+09:00"
}
```

### 좋아요 규칙
- 빈 하트를 누르면 `PUT /like/`, 채운 하트를 누르면 `DELETE /like/`
- PUT을 여러 번 호출해도 PostLike는 한 건만 존재 (UniqueConstraint)
- like_count는 필드로 저장하지 않고 `annotate(Count)`로 계산
- 프론트에서 낙관적 업데이트를 하면 실패 시 원래 값으로 되돌림

### 커뮤니티 권한
| 동작 | 조건 |
| --- | --- |
| 피드·상세 조회 | 인증 사용자 |
| 게시물 작성 | 인증 사용자 + 본인 소유 + `status=COMPLETED`인 WorkoutSession (다른 사람 세션, 미완료 세션, 없는 세션은 serializer에서 거부) |
| 게시물 수정·삭제 | 작성자 |
| 댓글 작성 | 인증 사용자 |
| 댓글 수정·삭제 | 작성자 |
| 좋아요 | 인증 사용자 |

---

## 11. 운동 데이터와 사진 (free-exercise-db)

### 11.1 데이터셋 (2026-12-11 저장소에서 직접 확인)
- 저장소: https://github.com/yuhonas/free-exercise-db (기본 브랜치 `main`)
- **라이선스: Unlicense (퍼블릭 도메인)**. JSON과 이미지 모두 복사·수정·재배포·상업적 이용이 자유롭다. 출처 표기 의무는 없지만, README와 발표 자료에 출처(yuhonas/free-exercise-db, 원본 wrkout/exercises.json)를 적는다.
- 통합 파일: `dist/exercises.json`. 개별 파일: `exercises/<id>.json`. 스키마: `schema.json`
- 이미지: `exercises/<id>/0.jpg`, `1.jpg` (시작·종료 자세). **1,746장, 약 99MB**

| 항목 | 값 |
| --- | --- |
| 총 운동 수 | **880** (id 중복 없음) |
| category | strength 584, stretching 123, plyometrics 61, powerlifting 38, olympic weightlifting 35, strongman 21, cardio 18 |
| level | beginner 528, intermediate 295, expert 57 |
| equipment | barbell 170, dumbbell 123, other 122, body only 114, cable 81, null 77, machine 68, kettlebells 56, bands 20, medicine ball 17, exercise ball 12, foam roll 11, e-z curl bar 9 |
| primaryMuscles (17종) | quadriceps, shoulders, abdominals, chest, hamstrings, triceps, biceps, lats, middle back, calves, lower back, forearms, glutes, traps, adductors, neck, abductors |
| null·누락 | force null 34, mechanic null 91, equipment null 77, instructions 없음 5, 이미지 없음 7 |
| 한글명 | 없음 |

### 11.2 사용 범위
- **880개 전체와 이미지 전체를 import한다.** (12회차 필수 요구사항 "핵심 데이터 500개 이상")
- AI 루틴 생성 시에는 전체를 보내지 않고, 사용자 조건(category, level, equipment, 장소, 통증 부위)으로 후보를 먼저 필터링해 보낸다.
- stretching·cardio는 워밍업·쿨다운 용도로 활용할 수 있다.
- 장소가 집·야외면 `body only`, `bands`, `kettlebells`, `dumbbell` 위주로 필터한다.

### 11.3 정규화 결과
```json
{
  "external_id": "Barbell_Bench_Press_-_Medium_Grip",
  "name_en": "Barbell Bench Press - Medium Grip",
  "name_ko": "바벨 벤치 프레스",
  "force": "push",
  "level": "beginner",
  "mechanic": "compound",
  "equipment": "barbell",
  "primary_muscles": ["chest"],
  "secondary_muscles": ["triceps", "shoulders"],
  "instructions": ["Lie back on a flat bench...", "Lift the bar from the rack..."],
  "category": "strength",
  "image_paths": [
    "Barbell_Bench_Press_-_Medium_Grip/0.jpg",
    "Barbell_Bench_Press_-_Medium_Grip/1.jpg"
  ],
  "is_active": true
}
```

### 11.4 처리 순서
1. `dist/exercises.json`과 `exercises/` 이미지 폴더를 받는다 (런타임에 GitHub를 호출하지 않는다).
2. 원본 → normalized 변환 스크립트를 1회 실행한다 (camelCase → snake_case, `images` → `image_paths`).
3. 배열·null·id 중복·필수 필드를 검사한다.
4. normalized JSON을 `backend/fixtures/exercises.normalized.json`에, 이미지를 `backend/static/exercises/`에 고정한다.
5. `python manage.py import_exercises fixtures/exercises.normalized.json`
6. `update_or_create(external_id=...)`로 여러 번 실행해도 중복되지 않게 한다.

### 11.5 enum·null 규칙
- muscle: abdominals, abductors, adductors, biceps, calves, chest, forearms, glutes, hamstrings, lats, lower_back, middle_back, neck, quadriceps, shoulders, traps, triceps (원본의 공백은 `_`로)
- equipment: 원본값을 보존하고, null은 `body_only`로 정규화할 수 있다.
- force·mechanic null 허용, instructions가 없으면 빈 배열
- 사용자에게 보여줄 한국어 근육명은 프론트 매핑 테이블로 처리
- 한글 운동명은 자주 쓰는 운동만 `name_ko`에 매핑하고, 나머지는 `name_en`을 표시

### 11.6 사진 표시
| 화면 | 표시 방식 |
| --- | --- |
| 운동 목록 카드 | 첫 번째 사진 썸네일 |
| 오늘의 운동·수행 화면 | 시작·종료 자세 최대 2장 |
| 운동 상세 | 사진, instructions, 주동근, 보조근, 기구 |
| 대체 운동 모달 | 후보별 첫 번째 사진 |
| 커뮤니티 루틴 카드 | 첫 운동의 첫 사진을 대표 이미지로 사용 가능 |

```html
<img
  :src="exercise.imageUrls[0]"
  :alt="`${exercise.name} 자세 예시`"
  loading="lazy"
  class="exercise-image"
/>
```

```css
.exercise-image {
  width: 100%;
  height: 240px;
  object-fit: contain;
}
```

- serializer는 `image_urls` 배열을 반환한다 (예: `/static/exercises/<external_id>/0.jpg`).
- `image_paths`가 비었거나 이미지 로드에 실패하면(404, onerror) 근육 부위 기반 placeholder를 표시한다.
- 사진은 원본 비율을 유지하고 자르지 않는다.
- 운동 상세·수행 화면에 3절의 사진 주의 문구를 표시한다.

---

## 12. 대체 운동 규칙

AI를 호출하지 않고 DB 규칙으로 빠르게 후보를 만든다.
1. 원래 운동과 다른 exercise
2. primary_muscles 교집합 필수
3. 통증 때문에 교체하면 pain_area 관련 금지 규칙 적용. 그 부위에 부담을 주는 근육이 주동근인 운동은 난이도와 관계없이 뺀다. 원래 운동의 주동근이 모두 빠지면(무릎 통증의 스쿼트) 자세를 잡는 근육(허리, 복근)을 뺀 보조근을 대신 채운다.
4. 점수 = 주동근 일치 5 + 보조근 일치 2 + category 일치 2 + mechanic 일치 1 + 사용자 선호 보정
5. 상위 5개 반환 (각 후보의 첫 사진 포함)
6. 기구가 없어서 교체하면 현재와 다른 기구나 맨몸 운동을 우선

AI가 DB에 없는 운동을 만들지 못하도록 exercise_id 후보 목록을 제한해서 전달한다.

---

## 13. 피드백 반영 규칙

### 만족도
| 만족도 | 의미 | 다음 루틴 반영 |
| --- | --- | --- |
| 0 | 매우 불만족 | 특별한 이유가 없으면 제외 |
| 1 | 불만족 | 비선호 운동 |
| 2 | 다소 불만족 | 우선순위 하향 |
| 3 | 보통 | 중립 |
| 4 | 만족 | 우선순위 상향 |
| 5 | 매우 만족 | 선호 운동 |

### 주간 강도
| 주간 결과 | 다음 주 반영 |
| --- | --- |
| 평균 RPE ≤5 + 완료율 ≥80% | 중량 또는 볼륨 2.5~5% 증가 후보 |
| 평균 RPE 6~8 | 유지 또는 소폭 증가 |
| 평균 RPE ≥9 또는 완료율 <60% | 볼륨(세트 수·운동 수) 감소 |
| 통증 발생 | 해당 종목 중단, 대체 운동 제안, 통증 부위를 AI에 전달하되 의료 진단 표현 금지. RPE가 낮아도 그 주에는 강도를 올리지 않음 |

- 자동 조정 전후 차이를 사용자에게 한 문장으로 설명한다.
- 집계는 Django가 하고 AI에는 요약만 보낸다. **AI가 실패하면 기존 주차를 복사하는 규칙 기반 fallback**을 쓴다.

AI에 보내는 요약 예시:
```json
{
  "completion_rate": 82,
  "average_rpe": 7.2,
  "pain_exercises": [12],
  "preferred_exercises": [{"exercise_id": 15, "average_rating": 4.8}],
  "disliked_exercises": [{"exercise_id": 32, "average_rating": 1.2}],
  "replacement_history": [{"from": 12, "to": 48, "reason": "NO_EQUIPMENT"}]
}
```

---

## 14. Streak 정의
- 하루의 필수 PlannedExercise를 모두 완료하고 세션을 완료하면 Attendance 1건 생성
- (12/21 변경, TEAM_LOG S-11) 달력 날짜가 아니라 **플랜에서 운동하기로 한 날**을 센다. 쉬는 날은 건너뛰고, 운동하기로 한 날을 빠뜨렸을 때만 끊긴다. 월·수·금 계획을 모두 지키면 3회 연속이다.
- 운동하기로 한 날을 지킨 것: 그날 출석했거나, 그날 계획을 나중에 해서 출석이 그날 계획(workout_day)을 가리킬 때
- current_streak: 운동하기로 한 날을 최근부터 거꾸로 세어 연속으로 지킨 횟수. 오늘 운동을 아직 안 했으면 끊긴 것으로 보지 않고 어제까지 센다
- best_streak: 운동하기로 한 날을 처음부터 세어 가장 길게 연속으로 지킨 횟수
- 플랜을 다시 만들면 보관된(ARCHIVED) 이전 플랜의 날짜는 지금 플랜 시작일 전까지만 센다
- 같은 날 여러 세션은 1일로 계산
- 날짜는 Asia/Seoul(KST) 기준

---

## 15. 대시보드 계산
- 총 볼륨 = Σ(weight_kg × reps), **완료 세트만 포함**
- 예상 1RM(Epley) = weight × (1 + reps / 30), 종목별 최고값
- 주간 운동 횟수 = 완료 세션 수
- 계획 완료율 = 완료 필수 종목 수 ÷ 계획 필수 종목 수 × 100
- Streak = Attendance 연속 날짜
- 체성분: 날짜별 체중, 골격근량, 체지방량·률, BMI line chart, 이전 측정 대비 증감
- 부위별 수행량 = 완료 세트 또는 볼륨을 primary_muscles에 배분 (Should)

---

## 16. 인바디 처리

```mermaid
flowchart LR
    A[이미지 선택] --> B[확장자·MIME·용량 검사]
    B --> C[Django 임시 파일 저장]
    C --> D[GMS 멀티모달 분석]
    D --> E[JSON 응답 검증]
    E --> F[임시 이미지 삭제]
    F --> G[추출 결과 화면]
    G --> H[사용자 확인 및 수정]
    H --> I[수치만 DB 저장]
    I --> J[체성분 변화 차트]
```

1. jpg/png/webp만, 최대 10MB, 확장자뿐 아니라 MIME과 실제 이미지 디코딩까지 확인
2. 임시 파일 생성
3. GMS 멀티모달 호출
4. JSON Schema 검증(부록 C), 비현실적인 값은 경고
5. **`finally`에서 임시 파일 삭제 (성공·실패 무관)**
6. 추출값과 confidence·warnings만 브라우저에 반환
7. 사용자가 확인·수정한 뒤 별도 API로 저장

추출 항목: `measured_at`, `weight_kg`, `skeletal_muscle_mass_kg`, `body_fat_mass_kg`, `body_fat_percentage`, `bmi`, `inbody_score`(인바디 점수), `segmental_muscle`(부위별 근육: `trunk`, `left_arm`, `right_arm`, `left_leg`, `right_leg`마다 `kg`과 `level` `UNDER`/`NORMAL`/`OVER`). 보이지 않는 값은 추측하지 않고 `null`로 반환한다. 부위별 근육량과 등급은 AI가 결과지에 인쇄되어 있다고 답한 경우(`segmental_kg_printed`, `segmental_level_printed`가 `true`)에만 남기고, 아니면 서버가 비운다.

---

## 17. GMS 연동 어댑터

GMS 호출은 `ai/client.py` 한 곳에서만 하고, 규격은 코드에 하드코딩하지 않고 환경변수로 둔다.

**12/11 실제 호출로 확인한 GMS 규격**
- OpenAI Chat Completions 호환: `POST https://gms.ssafy.io/gmsapi/api.openai.com/v1/chat/completions`
- 헤더: `Authorization: Bearer <GMS_API_KEY>`
- 응답 확인 모델(12/21): gpt-5.4-mini, gpt-4.1-mini, gpt-4.1, gpt-4o-mini, gpt-4o (기본값 gpt-5.4-mini, 이미지 분석도 동일 모델). gpt-5-mini는 서비스가 종료되어 404가 난다
- JSON 모드(`response_format: json_object`)를 쓰려면 프롬프트에 "JSON"이라는 단어가 있어야 한다 (없으면 400)
- `GET /models`는 지원하지 않는다 (500)
- 오류 형식: GMS 자체 오류는 `{"message": "[GMS 에러] ..."}`, 모델 서버 오류는 `{"message": "[OpenAI 에러] ...", "error": {"error": {"message": ...}}}`

구현: `FitLoop/backend/ai/client.py` (12/11 완료). 설정은 Django settings 값이 있으면 그 값을, 없으면 환경변수(`.env`)를 쓴다. 스키마 원본은 `ai/routine_response.schema.json`, `ai/inbody_response.schema.json`이다.

```python
from ai.client import GMSClient
from ai.exceptions import GMSError
from ai.schemas import ROUTINE_RESPONSE_SCHEMA

try:
    routine = GMSClient().generate_json(messages=messages, schema=ROUTINE_RESPONSE_SCHEMA)
    # 이미지: generate_json(messages=..., schema=INBODY_RESPONSE_SCHEMA, image=bytes, image_mime="image/png")
except GMSError as exc:
    return Response({"detail": exc.user_message}, status=503)
```

- timeout·연결 오류·5xx는 1회 재시도, 429는 바로 `GMSRateLimitError`
- 예외: `GMSConfigError`, `GMSTimeoutError`, `GMSRateLimitError`, `GMSServerError`, `GMSResponseError`(빈 응답·JSON 아님·길이 잘림), `GMSValidationError`(스키마 불일치, `.data`에 원본)
- API Key·프롬프트·이미지 Base64는 로그에 남기지 않음
- 테스트 (`FitLoop/backend`에서): `python manage.py test` (네트워크 없음), `python -m ai.smoke_test` (실제 GMS 호출)

처리할 실패 상황: timeout, 잘못된 JSON, 빈 응답, 존재하지 않는 exercise_id, 이미지 인식 실패, 일부 체성분 값 누락, 사용량 제한, 서버 오류. 루틴 생성이 실패하면 재시도 버튼을 보여준다.

---

## 18. 역할 분담 (기능 단위)

**백엔드/프론트엔드로 나누지 않고, 사용자 흐름 기준으로 기능을 나눠 각자 자기 기능의 Django API와 Vue 화면을 함께 맡는다.** 병렬 개발은 D1에 확정한 샘플 JSON으로 서로 mock해서 진행한다.

### 최성민: AI · 운동 수행 흐름
- GMS 클라이언트(`ai/client.py`), 루틴 생성 프롬프트, 후보 운동 필터링, AI JSON 검증, 오류·timeout·fallback
- WorkoutPlan·PlanWeek·WorkoutDay·PlannedExercise, WorkoutSession·ExerciseLog·SetLog 모델과 API
- 4주 플랜·주간·오늘의 운동 화면, 세트·중량·횟수 입력, 만족도 별점, RPE·통증 입력, 운동 완료
- 만족도 → ExercisePreference 누적
- 운동 사진 컴포넌트(`ExerciseImageGallery`, `ExerciseImagePlaceholder`)
- 인바디 분석 API, 임시 파일 삭제, 업로드·로딩·확인·수정 화면, 체성분 목록
- (Should) 주간 피드백 기반 다음 주 AI 조정

### 김유민: 기반 · 커뮤니티 · 분석
- Django·Vue 프로젝트 생성, Vue Router, Pinia, 공통 레이아웃·내비게이션
- Simple JWT 회원가입·로그인, Axios 인스턴스와 토큰 갱신 인터셉터, 사용자별 객체 접근 권한
- UserProfile, 온보딩·프로필 수정 화면
- Exercise 모델, 880개 정규화·import 명령, 이미지 static 배치, 운동 검색·상세 API(`image_urls`)
- 대체 운동 API·모달, ReplacementHistory
- Attendance·Streak, 대시보드 집계 API, Chart.js 차트
- community 앱: CommunityPost·PostLike·Comment, routine_snapshot 생성, 피드·상세·좋아요·댓글 API와 화면, 작성자 permission
- (Should) 댓글 수정, 커뮤니티 페이지네이션

---

## 19. 일정 (2026-12-11 ~ 12-24)

개발은 평일 8일(D1~D8)이고, 주말은 밀린 작업을 메우는 버퍼로 둔다. 간트차트는 Notion `FitLoop 간트차트` 페이지를 따른다.

| 일자 | 최성민 | 김유민 | 공동 |
| --- | --- | --- | --- |
| D1 12/11 (금) | GMS 가이드 확인, 어댑터 | 초기 세팅, Simple JWT, Axios 인터셉터 | 범위 동결, ERD, API·샘플 JSON 계약, 브랜치 규칙 |
| 12/12~13 | | | 버퍼 |
| D2 12/14 (월) | 4주 루틴 생성 API | 운동 880개 + 이미지 import·검색, 온보딩·프로필 | |
| D3 12/15 (화) | 플랜·주간·오늘의 운동 화면, 운동 사진 | 커뮤니티 (후기 게시·수정·삭제, 좋아요, 댓글) | 저녁: mock을 실제 API로 교체 |
| D4 12/16 (수) | 세트·만족도·RPE·통증 기록, 운동 완료 | 대체 운동·모달, 출석·Streak | 대체 모달을 운동 화면에 연결 |
| D5 12/17 (목) | 인바디 분석·확인 화면 | 대시보드 집계·차트 | 샘플 기록 데이터 공유 |
| D6 12/18 (금) | | | **전체 통합**, 완료 운동 → 커뮤니티 연결, 권한 테스트, **중단 기준 점검** |
| 12/19~20 | | | 버퍼 |
| D7 12/21 (월) | (Should) 주간 AI 조정 | (Should) 댓글 수정, 페이지네이션 | |
| D8 12/22 (화) | | | 시나리오 테스트, 버그 수정, README, 데모 데이터, **18시 개발 완료** |
| 12/23 (수) | | | 발표 자료(AI 주요 코드·프롬프트 캡처 포함), 리허설, 개념 공부 |
| 12/24 (목) | | | **최종 발표** |

**서로 맞물리는 지점**
- D2: 루틴 생성(최성민)에는 운동 DB와 프로필(김유민)이 필요 → D2 오전까지 import를 먼저 끝내고, 그 전에는 샘플 fixture로 진행
- D3: 운동 사진 컴포넌트는 운동 API의 `image_urls` 필드명을 D1에 고정
- D3→D6: 커뮤니티 후기는 완료 세션이 필요 → D3에는 샘플 완료 세션 fixture로 개발, D6에 실제 흐름과 연결
- D4: 대체 운동 모달의 props·emit 이벤트 이름 합의, 모달에서도 운동 사진 컴포넌트 재사용
- D5: 대시보드는 세트 기록과 인바디 데이터를 사용 → D4 저녁에 샘플 기록 데이터 공유

---

## 20. 테스트

**권한·소유권**
- 다른 사용자의 계획·세션·체성분 접근 시 403/404
- JWT 없이 보호 API 접근 불가, JWT 만료 후 refresh 또는 로그인 이동

**AI**
- invalid JSON, 없는 exercise_id, 중복 날짜를 반환하면 저장 차단
- GMS 성공·실패·timeout 모두 인바디 임시 이미지 삭제

**운동 기록·계산**
- 만족도 0과 5 허용, 범위 밖 거부
- 통증 true일 때 교체 후보와 안전 문구 노출
- 완료 세트만 볼륨·1RM 계산
- 같은 날 출석 중복 방지, 날짜가 비면 streak 종료

**인바디**
- 누락값 null, 비정상값 경고, 사용자 수정 저장

**커뮤니티**
- 본인의 완료 세션으로 게시물 작성 성공
- 미완료 세션 또는 다른 사용자 세션으로 작성 실패
- 공개 범위에 맞는 routine_snapshot 생성
- 게시물 작성자만 수정·삭제 가능, 댓글 작성자만 삭제 가능 (댓글 수정은 Should)
- 좋아요 PUT을 반복 호출해도 한 건만 존재
- 좋아요 DELETE 후 is_liked=false, count 감소
- 게시물 삭제 시 댓글과 좋아요 cascade
- 운동 세션이 삭제돼도 snapshot이 있는 게시물 표시 가능
- (Should) 게시물 목록 pagination과 is_liked 정확성

**운동 데이터·사진**
- 880개 import 성공, 재실행해도 중복 없음, image_paths import 성공
- 이미지가 없거나 로드에 실패하면 placeholder 표시

---

## 21. 데모 시나리오
1. 초급 사용자 로그인, 프로필 확인
2. "주 3일·근비대·무릎 통증"으로 4주 플랜 생성
3. 오늘의 운동에서 데이터셋 자세 사진 확인
4. 스쿼트 기구 부재 → 고블릿 스쿼트 등 사진이 있는 대체 후보 선택
5. 세트 기록, 만족도 4, RPE 7, 운동 완료 → Streak 증가
6. 완료한 운동을 골라 제목과 후기 작성 → 루틴, 종목별 세트 수, 총 볼륨 표시 확인
7. 다른 사용자 계정으로 좋아요와 댓글 작성, 좋아요를 다시 눌러 취소하고 숫자 감소 확인
8. 대시보드에서 볼륨·1RM·완료율 확인
9. 인바디 예시 이미지 업로드 → 수치 확인·수정 → 저장 → 과거 데이터와 비교
10. (Should) 주간 요약으로 다음 주 조정 이유 표시

---

## 22. 완료 정의
- 새 환경에서 README만으로 실행 가능
- GMS 키는 `.env`에만 존재
- 새 사용자 기준으로 핵심 시나리오가 중단 없이 동작
- AI 출력 검증과 fallback 존재
- 분석 후 인바디 이미지가 서버에 남지 않음
- 완료한 본인 운동만 커뮤니티에 공유 가능, 게시물에서 당시 루틴 snapshot 확인 가능
- 좋아요 등록·취소가 중복 없이 동작, 댓글 작성과 작성자 삭제 동작
- 운동 사진이 수행 화면에 표시되고, 사진이 없거나 로드에 실패해도 화면이 깨지지 않음
- 주요 API와 계산 테스트 통과
- 빈 상태 / 로딩 / 오류 UI 존재
- README에 데이터셋 출처와 라이선스(Unlicense) 기록

### AI 구현 평가 요건 ([관통PJT] AI 구현 안내, 12/11 확인)
- 기본 명세서를 지키면서 **AI 구현은 필수**다 (자율 주제도 동일).
- **모듈 적용 필수:** Python 트랙은 모듈형 프로젝트의 기능 3가지(도서추천·글쓰기보조·창작지원) 중 1가지 이상을 적용해야 한다. FitLoop는 **추천**(AI 4주 루틴 추천, 피드백 반영 다음 주 조정)으로 충족한다.
- 기능이나 데이터 수집·분석에 AI를 쓰면 평가에 반영된다. **주요 코드 캡처 필요:** `ai/client.py`, 루틴 생성·검증 서비스, 인바디 수치 추출 서비스.
- 생성형 AI로 논리·데이터를 구성하면 평가에 반영된다. **프롬프트 캡처 필요:** 프롬프트는 `ai/prompts.py`에 상수로 모아 그대로 캡처할 수 있게 쓴다 (코드 곳곳에 흩어 놓지 않는다).
- 발표 자료에 AI 구현 사항과 프롬프트를 넣고, 제출도 발표 자료에 포함해서 한다 → 12/23 발표 준비 때 캡처한다.

---

## 부록 A. AI 구현용 마스터 프롬프트

> 아래 내용을 AI 코딩 도구에 이 명세서와 함께 전달한다.

당신은 시니어 Django REST Framework + Vue 3 개발자다. FitLoop 통합 명세서 v2에 맞춰 **실행 가능한 코드를 작은 단계로 구현**하라. 한 번에 전체 코드를 쏟지 말고, 각 단계마다 변경 파일, 전체 코드, 마이그레이션·실행 명령, 확인 방법을 제시하라. 불명확한 GMS 세부 규격은 추측해 여러 군데 하드코딩하지 말고 `ai/client.py` 한 곳과 환경변수로 격리하라.

### 서비스
- 이름: FitLoop
- 설명: AI 기반 개인 맞춤형 운동 루틴 생성·성장 분석 및 운동 후기 공유 플랫폼
- 2인, 평일 8일 개발, MVP 우선
- Backend: Django, DRF, Simple JWT, SQLite
- Frontend: Vue 3, Vite, Pinia, Vue Router, Axios, Chart.js
- AI: SSAFY GMS 내부 프록시 (Base URL, 키 헤더, 모델, 경로는 환경변수)
- 운동 데이터: free-exercise-db 880개 전체 + 이미지 (Unlicense)

### 절대 조건
1. 명세의 기능을 임의로 삭제하지 않는다.
2. GMS API 키는 Django 서버에서만 사용한다.
3. AI 루틴은 DB에 존재하는 exercise_id만 허용한다.
4. 모든 AI JSON을 schema·serializer로 검증한 뒤 transaction으로 저장한다.
5. 인바디 원본은 성공·실패와 무관하게 처리 후 즉시 삭제한다.
6. 인바디 AI 결과는 바로 저장하지 않고 사용자 확인·수정 후 저장한다.
7. 통증 발생 시 운동 중단과 전문가 상담 문구를 표시하며 의료 진단을 하지 않는다.
8. 모든 사용자 소유 데이터에 소유권 permission을 적용한다.
9. 본인의 COMPLETED WorkoutSession만 커뮤니티에 게시할 수 있다.
10. 좋아요는 User와 CommunityPost의 M:N 중간 모델(PostLike)로 구현하고 user+post unique 제약을 둔다.
11. 게시물과 댓글은 작성자만 수정·삭제할 수 있다.
12. 운동 사진을 운동 목록, 상세, 수행 화면, 대체 모달에 표시하고, 없거나 로드되지 않으면 placeholder를 표시한다.
13. 핵심 코드에서 생략 기호(...)를 쓰지 않는다.
14. MVP를 해치는 추상화·마이크로서비스·비동기 큐를 도입하지 않는다.

### 구현 모델
UserProfile, Exercise(image_paths 포함), ExercisePreference, WorkoutPlan, PlanWeek, WorkoutDay, PlannedExercise, WorkoutSession, ExerciseLog, SetLog, ReplacementHistory, Attendance, BodyComposition, CommunityPost, PostLike, Comment. 관계·필드·API는 명세서 8~10절을 따른다.

### 구현 순서
1. backend·frontend scaffold와 `.env.example`
2. accounts + Simple JWT + profile
3. Exercise 모델과 free-exercise-db 880개 정규화 import command, 이미지 static 연결
4. 계획 모델·API와 GMS 루틴 생성
5. 오늘 운동, 운동 사진 컴포넌트, 세트 기록, 만족도·RPE·통증, 완료 처리
6. 규칙 기반 대체 운동과 ReplacementHistory
7. Attendance·Streak와 dashboard 집계
8. community 앱: 게시물, 좋아요, 댓글
9. 인바디 이미지 분석·삭제·확인 저장
10. Vue 화면 연결과 Chart.js
11. 테스트, README, 데모 seed

각 단계에서 최소 코드로 end-to-end를 먼저 완성하고 장식 기능은 뒤로 미룬다.

### 루틴 AI 출력 원칙
- 4주, 주차별, 일별 구조 (부록 B 스키마)
- 각 운동은 exercise_id, sets, reps_min, reps_max, rest_seconds, note만 반환
- 운동 일수·시간·수준·목표·집중 부위·부상 정보를 반영
- 의료 판단 금지, 없는 운동 생성 금지
- 설명문·Markdown 없이 JSON만 반환

### 인바디 AI 출력 원칙
- measured_at, weight_kg, skeletal_muscle_mass_kg, body_fat_mass_kg, body_fat_percentage, bmi, confidence, warnings (부록 C 스키마)
- 보이지 않는 값은 추정하지 말고 null
- JSON 이외 텍스트 금지

### 결과 요구
- URL, serializer, permission, transaction, validation 포함
- 프론트는 loading / error / empty 상태 포함
- Django 테스트로 권한, 계산, AI invalid output, 임시 파일 삭제, 커뮤니티 권한, 좋아요 중복, snapshot, 이미지 누락 검증
- 마지막에 실행 명령과 수동 테스트 체크리스트 제공

먼저 1단계 구현 계획과 폴더 구조를 제시한 뒤 1단계 코드를 작성하라. 실제 GMS 공식 가이드의 요청 예시(Base URL, path, header, payload)는 사용자에게 붙여 달라고 표시하고, 제공되면 `ai/client.py`만 수정하라.

### 단계별 요청 예시

**운동 데이터**
```txt
free-exercise-db 데이터를 FitLoop Exercise 모델로 가져오는 기능을 구현해 줘.
- 880개 전체, external_id 기준 update_or_create
- primaryMuscles → primary_muscles, secondaryMuscles → secondary_muscles, images → image_paths
- JSONField 사용, 관리 명령어 import_exercises
- 중복 ID와 누락 필드 검사, equipment null 처리
- API에서 image_urls 반환
```

**커뮤니티**
```txt
FitLoop의 community 앱을 구현해 줘.
- 모델: CommunityPost, PostLike, Comment
- 본인의 COMPLETED WorkoutSession만 게시 가능, 게시 시 routine_snapshot 생성
- PostLike 중간 모델 + UniqueConstraint(user, post)
- 좋아요 등록 PUT, 취소 DELETE
- 게시물은 작성자만 수정·삭제, 댓글은 작성자만 삭제
- 목록에 like_count, comment_count, is_liked 포함 (annotate)
- 권한 및 중복 좋아요 테스트
```

**운동 사진**
```txt
운동 수행 화면에서 free-exercise-db 운동 사진을 보여주는 Vue 컴포넌트를 구현해 줘.
- 최대 두 장, 시작/종료 자세로 배치
- loading="lazy", 운동명 기반 alt, object-fit: contain
- 이미지가 없거나 onerror 발생 시 placeholder
- 사진은 참고 자료라는 안내 문구 표시
```

### AI가 만든 코드 검토 기준
- 모델 관계가 ERD와 일치하는가? 마이그레이션이 정상 동작하는가?
- JWT 없이 보호 API에 접근할 수 없는가? 다른 사용자의 데이터에 접근할 수 없는가?
- AI가 반환한 운동 ID가 실제 DB에 있는가? 잘못된 AI JSON이 저장되지 않는가?
- 인바디 임시 파일이 실패 시에도 삭제되는가?
- 미완료 운동을 커뮤니티에 게시할 수 없는가? 좋아요가 중복 생성되지 않는가?
- 다른 사용자의 게시물·댓글을 삭제할 수 없는가?
- 운동 이미지가 없을 때 화면이 깨지지 않는가?

### 작업 원칙
```txt
명세 확인 → 한 기능 구현 → 직접 실행 → API 테스트 → Git commit → 다음 기능
```

---

## 부록 B. routine_response.schema.json

```json
{
  "type": "object",
  "required": ["title", "weeks"],
  "properties": {
    "title": {"type": "string"},
    "weeks": {
      "type": "array",
      "minItems": 4,
      "maxItems": 4,
      "items": {
        "type": "object",
        "required": ["week_number", "focus", "days"],
        "properties": {
          "week_number": {"type": "integer", "minimum": 1, "maximum": 4},
          "focus": {"type": "string"},
          "days": {
            "type": "array",
            "items": {
              "type": "object",
              "required": ["day_offset", "title", "estimated_minutes", "exercises"],
              "properties": {
                "day_offset": {"type": "integer", "minimum": 0, "maximum": 27},
                "title": {"type": "string"},
                "estimated_minutes": {"type": "integer", "minimum": 10, "maximum": 240},
                "exercises": {
                  "type": "array",
                  "items": {
                    "type": "object",
                    "required": ["exercise_id", "sets", "reps_min", "reps_max", "rest_seconds"],
                    "properties": {
                      "exercise_id": {"type": "integer"},
                      "sets": {"type": "integer", "minimum": 1, "maximum": 10},
                      "reps_min": {"type": "integer", "minimum": 1, "maximum": 100},
                      "reps_max": {"type": "integer", "minimum": 1, "maximum": 100},
                      "rest_seconds": {"type": "integer", "minimum": 10, "maximum": 600},
                      "note": {"type": "string"}
                    }
                  }
                }
              }
            }
          }
        }
      }
    }
  }
}
```

## 부록 C. inbody_response.schema.json

```json
{
  "type": "object",
  "required": [
    "measured_at", "weight_kg", "skeletal_muscle_mass_kg",
    "body_fat_mass_kg", "body_fat_percentage", "bmi", "confidence", "warnings"
  ],
  "properties": {
    "measured_at": {"type": ["string", "null"]},
    "weight_kg": {"type": ["number", "null"]},
    "skeletal_muscle_mass_kg": {"type": ["number", "null"]},
    "body_fat_mass_kg": {"type": ["number", "null"]},
    "body_fat_percentage": {"type": ["number", "null"]},
    "bmi": {"type": ["number", "null"]},
    "confidence": {"type": "number", "minimum": 0, "maximum": 1},
    "warnings": {"type": "array", "items": {"type": "string"}}
  }
}
```

## 부록 D. 환경변수 (.env.example)

```txt
# Django
DJANGO_SECRET_KEY=
DJANGO_DEBUG=True
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1

# SSAFY GMS (12/11 실제 호출로 확인)
GMS_BASE_URL=https://gms.ssafy.io/gmsapi/api.openai.com/v1
GMS_CHAT_PATH=/chat/completions
GMS_API_KEY=
GMS_API_KEY_HEADER=Authorization
GMS_USE_BEARER=True
GMS_MODEL=gpt-5.4-mini
GMS_VISION_MODEL=gpt-5.4-mini
GMS_TIMEOUT_SECONDS=30

# Vue (FitLoop/frontend/.env)
VITE_API_BASE_URL=http://127.0.0.1:8000/api
```
