# FitLoop 협업 규칙 · API 약속

12/11 확정, 12/21에 실제 코드(develop)에 맞춰 갱신. 바뀐 값은 프로필 enum, 운동 데이터 값의 공백, 키·체중 형식, 페이지 크기다.

**API 형식의 기준은 이 문서와 `docs/api-samples/`이고, 최성민이 정리·관리한다.** 김유민 담당 API도 이 형식에 맞춰 구현한다.

형식을 바꿔야 하면 코드부터 바꾸지 말고 최성민과 먼저 합의한다. 합의한 내용은 최성민이 문서와 샘플에 반영한 뒤 구현한다.

---

## 1. 브랜치

| 브랜치 | 용도 |
| --- | --- |
| `master` | 발표·제출용. 12/22 Feature Freeze 때 `develop`을 한 번만 merge한다. 직접 커밋하지 않는다. |
| `develop` | 통합 브랜치. 기능이 끝날 때마다 MR로 merge한다. |
| `feature/<기능>` | 각자 작업 브랜치. `develop`에서 딴다. 예: `feature/auth`, `feature/exercises`, `feature/community`, `feature/workout-log` |

하루 흐름
1. 아침에 `git switch develop && git pull`
2. `feature` 브랜치에서 작업 (진행 중인 브랜치가 있으면 `git merge develop`으로 최신화)
3. 기능 하나가 끝나면 GitLab에 `feature → develop` MR
4. 상대가 가볍게 확인하고 그날 안에 merge

## 2. 커밋 메시지

`타입: 한글 요약` (본문은 필요할 때만)

| 타입 | 언제 |
| --- | --- |
| `feat` | 기능 추가 |
| `fix` | 버그 수정 |
| `docs` | 문서 |
| `refactor` | 동작은 같고 구조만 변경 |
| `test` | 테스트 |
| `chore` | 설정, 패키지 |
| `style` | 포맷, 세미콜론 등 |

예: `feat: 운동 세트 기록 API 추가`, `fix: 토큰 갱신 실패 시 로그아웃 처리`

## 3. 폴더 구조와 충돌 방지

```text
12-pjt/
├─ FitLoop/
│  ├─ backend/      Django (config, accounts, ai, ...)  ← .env.example을 .env로 복사
│  └─ frontend/     Vue 3 + Vite                        ← .env.example을 .env로 복사
├─ docs/            CONVENTIONS.md, api-samples/
├─ pjt_12/          12회차 템플릿 (수정하지 않음)
└─ FitLoop_Project_Spec_v2.md
```

- **Django 앱 담당**
  - 최성민: `ai`, `workouts`, `bodymetrics`
  - 김유민: `config`, `accounts`, `profiles`, `exercises`, `community`, `attendance`, `dashboard`
  - `attendance`(Attendance 모델, Streak)와 `dashboard`(집계 API)는 명세서 7절 구조에 추가한 앱이다. 출석·대시보드 코드가 `workouts` 앱에 섞이지 않게 분리했다.
  - 남의 앱을 고쳐야 하면 먼저 말한다.
- **공통 파일은 바꾸면 바로 공유:** `settings.py`, `config/urls.py`, `requirements.txt`, `package.json`, `router/index.js`, `src/api/http.js`
- **마이그레이션은 자기 앱 것만** 만든다.
- **커밋 금지:** `.env`, `db.sqlite3`, `venv/`, `node_modules/` (`.gitignore`에 있음)
- **비밀 값은 `.env`에만:** `DJANGO_SECRET_KEY`, `GMS_API_KEY`. `settings.py`는 `.env`에서 읽고, `DJANGO_SECRET_KEY`가 없으면 서버가 뜨지 않는다.
- **패키지:** 백엔드 `FitLoop/backend/requirements.txt`, 프론트 `FitLoop/frontend/package.json` 하나씩만 쓴다.

---

## 4. API 공통 규칙

| 항목 | 규칙 |
| --- | --- |
| URL | `/api/...`, 끝에 `/` 붙임 |
| 프론트 API 주소 | `VITE_API_BASE_URL=http://127.0.0.1:8000/api` (`/api`까지 포함). 요청은 `src/api/http.js`의 `http` 인스턴스로만 보낸다 |
| 인증 | `Authorization: Bearer <access>` (Simple JWT, access 30분 / refresh 7일). 토큰 응답은 `auth/token.json`. `http.js`가 토큰 첨부와 401 시 갱신을 처리한다 |
| 필드 이름 | `snake_case` |
| 날짜 / 시각 | `"2026-12-16"` / `"2026-12-16T18:30:00+09:00"` (`TIME_ZONE = "Asia/Seoul"`, `USE_TZ = True`) |
| 숫자 | 중량·체성분은 소수(`60.0`), 횟수·세트·점수는 정수. **프로필의 `height_cm`, `weight_kg`만 문자열(`"72.4"`)**이라 계산할 때는 `Number()`로 바꾼다 |
| 값 없음 | 키는 남기고 `null` (키를 빼지 않음). 운동의 `name_ko`, `force`, `mechanic`은 빈 문자열 `""` |
| 오류 | DRF 기본 형식. 일반 `{"detail": "..."}` (`common/error_detail.json`), 입력값 `{"필드": ["메시지"]}` (`common/error_validation.json`) |
| AI 실패 | HTTP 503 + `{"detail": "사용자에게 보여줄 문구"}` (`common/error_ai.json`). 화면에서 재시도 버튼 표시 |
| 목록 | 기본은 배열. **운동 검색과 커뮤니티 목록만** 처음부터 페이지 형식 `{"count", "next", "previous", "results"}` (`common/paginated.json`, `PageNumberPagination`, `page_size=20`) |

### enum 값

- **우리가 정한 선택값은 대문자:** `MALE` / `FEMALE` / `OTHER`(미응답), 목표 `WEIGHT_LOSS`(체중 감량) / `HYPERTROPHY`(근육 증가) / `FITNESS`(체력 향상) / `HEALTH`(건강 관리), 수준 `BEGINNER` / `INTERMEDIATE` / `ADVANCED`, 장소 `GYM` / `HOME` / `OUTDOOR`, 상태 `PLANNED` / `IN_PROGRESS` / `COMPLETED` / `SKIPPED`, 교체 사유 `NO_EQUIPMENT` / `PAIN` / `PREFERENCE`, 체성분 출처 `IMAGE` / `MANUAL`, 부위별 근육 등급 `UNDER`(표준이하) / `NORMAL`(표준) / `OVER`(표준이상)
- **통증 부위 (`pain_areas`, `pain_area`):** `NECK`, `SHOULDER`, `ELBOW`, `WRIST`, `LOWER_BACK`, `HIP`, `KNEE`, `ANKLE`. 프로필의 `pain_areas`는 아무 문자열이나 저장되므로, 루틴 생성에서는 이 값과 한글 이름(`무릎` 등)만 골라 쓴다.
- **운동 데이터셋 값은 원본 그대로(소문자, 공백 유지):** `primary_muscles`(`lower back`, `middle back`), `equipment`(`body only`, `e-z curl bar`), `category`(`olympic weightlifting`), `level`(`beginner` / `intermediate` / `expert`). `equipment`가 null이면 `body only`

### 운동 이미지 URL

- API는 `"/static/exercises/Barbell_Squat/0.jpg"`처럼 **`/static/`부터 시작하는 경로**를 준다 (호스트를 붙이지 않음).
- 프론트는 `src/api/http.js`의 `mediaUrl(path)`로 감싸서 쓴다. `VITE_API_BASE_URL`에서 `/api`를 뺀 서버 주소를 붙여 준다.
  ```js
  import { mediaUrl } from '@/api/http'
  // <img :src="mediaUrl(exercise.image_urls[0])" />
  ```
- 게시물 `routine_snapshot`에 저장할 때도 같은 `/static/...` 경로 형식을 쓴다.
- 이미지가 없는 운동(7개)은 `image_urls: []`

---

## 5. 공통 객체

여러 API에 같은 모양으로 들어가는 객체. 필드를 바꾸면 모든 샘플이 같이 바뀐다.

**UserSummary** (`/api/auth/me/`, 회원가입 응답)
```json
{"id": 4, "username": "fitminsu", "nickname": "민수"}
```

**Author** (게시물·댓글 `author`)
```json
{"id": 4, "nickname": "민수"}
```
화면에 사람 이름을 보여줄 때는 `nickname`을 쓴다. `username`은 로그인 아이디라 본인 정보에만 오고, 다른 사람에게 보이는 `author`에는 넣지 않는다(비밀번호 대입에 쓰일 수 있어서).

**ExerciseSummary** (운동 목록, 오늘의 운동, 대체 후보, 완료 세션)
```json
{
  "id": 64,
  "name_en": "Barbell Squat",
  "name_ko": "바벨 스쿼트",
  "equipment": "barbell",
  "primary_muscles": ["quadriceps"],
  "image_urls": ["/static/exercises/Barbell_Squat/0.jpg", "/static/exercises/Barbell_Squat/1.jpg"]
}
```
`name_ko`가 비어 있으면(`""` 또는 null) 화면에는 `name_en`을 보여준다.

**PlannedExercise** (오늘의 운동 `exercises[]`, 운동 교체 응답): `workouts/today.json`의 항목 하나와 같다. `is_hold`가 true면 플랭크처럼 버티는 운동이라 `target_reps_min/max`와 세트의 `reps`가 횟수가 아니라 **초**다.

---

## 6. JSON 샘플 목록 (`docs/api-samples/`)

각 파일은 **응답 본문**이다. 요청 본문이 필요한 것만 `*.request.json`이 따로 있다. 프론트 mock은 이 파일을 그대로 import해서 쓴다.

실제 API 응답은 필드 이름, 중첩 구조, 값 형식(enum·날짜·null)이 샘플과 같아야 한다. 값 자체(id, 숫자)는 달라도 된다. MR 올리기 전에 자기 API 응답을 샘플과 비교해 본다.

id와 숫자는 모두 예시다. 운동 id는 import한 데이터에 따라 PC마다 다를 수 있으므로(12/21에 받은 데이터는 897개, Barbell_Squat = 66) 코드에서 특정 운동을 찾을 때는 `external_id`를 쓴다.

### 김유민이 만들고 최성민이 쓰는 것

| 파일 | API | 최성민이 쓰는 곳 | 필요한 날 |
| --- | --- | --- | --- |
| `auth/signup.request.json`, `auth/signup.json` | `POST /api/auth/signup/` | 회원가입 화면 (공용) | D1 (구현 완료) |
| `auth/token.json` | `POST /api/auth/token/` | Axios 인스턴스 (공용) | D1 (구현 완료) |
| `auth/me.json` | `GET /api/auth/me/` | 로그인 사용자 표시 (UserSummary) | D1 (구현 완료) |
| `profile/profile.json` | `GET /api/profile/` | 루틴 생성 입력값 | D2 |
| `exercises/list.json` | `GET /api/exercises/?search=` | 운동 검색 | D2 |
| `exercises/detail.json` | `GET /api/exercises/{id}/` | 운동 사진 컴포넌트, 운동 상세 | D3 |
| `exercises/alternatives.json` | `GET /api/exercises/{id}/alternatives/?reason=&pain_area=&workout_day_id=` | 대체 운동 모달 (상위 5개). `workout_day_id`는 선택이고, 주면 그날 계획에 이미 있는 운동을 후보에서 뺀다 | D4 |
| `workouts/replace.request.json`, `workouts/replace.json` | `POST /api/workout-days/{id}/replace/` | 교체 후 오늘의 운동 화면 갱신. `target_*`와 `notes`는 새 운동 기준이다(중량은 지난 기록 → 같은 플랜의 다른 날 → AI → 빈칸, 세트는 그대로이고 AI가 정할 때만 1세트까지 다름). 샘플은 바벨 스쿼트 55kg을 "기구가 없어요"로 덤벨 스쿼트로 바꿔 AI가 한 손 18kg을 정한 실제 응답이다 | D4 |
| `workouts/move_to_today.json` | `POST /api/workout-days/{id}/move-to-today/` (본문 없음). 쉬는 날에 플랜의 같은 주에서 가장 가까운 예정 운동의 날짜를 오늘로 바꾼다. `workout_day`는 `today.json`과 같은 모양, `moved_from`은 원래 날짜. 오늘 운동이 이미 있거나, 다른 주이거나, 더 가까운 운동이 있거나, 2일보다 뒤이거나, 오늘 이미 운동했거나, 시작·완료했거나, 지난 플랜이면 400 | 오늘의 운동 쉬는 날 카드의 "오늘 하기" 버튼 | 12/22 |
| `workouts/exercise_options.json` | `GET /api/workout-days/{id}/exercise-options/?search=&muscle=&equipment=&level=` (20개씩, 조건은 운동 목록과 같음). 운동 추가 창의 목록이고 운동 목록(`exercises/list.json`)의 한 항목에 두 값이 붙는다. `pain_areas`는 프로필 통증 부위 중 이 운동이 부담을 줄 수 있는 곳(막지 않고 알리기만 함), `in_day`는 그날 계획에 이미 있는지 | 운동 수행 화면의 "운동 추가" 창 | 12/22 |
| `workouts/add_exercise.request.json`, `workouts/add_exercise.json` | `POST /api/workout-days/{id}/exercises/` (201). 그날 맨 뒤에 선택 운동(`is_required: false`, `is_added: true`)으로 넣는다. 응답은 `replace.json`과 같은 모양. 세트·횟수·중량은 그 운동의 최근 기록 → 없으면 AI → 실패하면 기본값 순서로 정하고, 근거는 `notes`에 온다. 이미 있는 운동, 하루 개수 초과, 완료한 날, 지난 플랜은 400. 빼기는 `DELETE /api/workout-days/{id}/exercises/{planned_id}/` (204). 직접 추가하지 않았거나 기록을 저장한 운동은 400 | 운동 수행 화면의 "운동 추가", "빼기" | 12/22 |

### 최성민이 만들고 김유민이 쓰는 것

| 파일 | API | 김유민이 쓰는 곳 | 필요한 날 |
| --- | --- | --- | --- |
| `workouts/sessions_completed.json` | `GET /api/workout-sessions/completed/?unposted=true` | 후기 작성 시 완료 운동 선택, `routine_snapshot` 만들기 | D3 |
| `workouts/today.json`, `workouts/today_rest_day.json` | `GET /api/workouts/today/`. `worked_today`는 오늘 시작했거나 마친 운동이 있는지(쉬는 날에 놓친 운동을 한 경우 포함) | 대체 운동 모달을 붙일 운동(`exercises[].id`) | D4 |
| `workouts/session_complete.request.json`, `workouts/session_complete.json` | `POST /api/sessions/{id}/complete/` | 완료 시 출석·Streak 표시 | D4 |
| `body/body_compositions.json` | `GET /api/body-compositions/` (측정일 오름차순). `inbody_score`, `segmental_muscle`은 없으면 null. 삭제는 `DELETE /api/body-compositions/{id}/` (204) | 대시보드 체성분 차트, 이전 대비 증감 | D5 |

### 최성민이 만들고 최성민 화면에서 쓰는 것 (참고용)

| 파일 | API |
| --- | --- |
| `workouts/plan.json` | `POST /api/plans/generate/` (201), `GET /api/plans/current/` (없으면 404), `POST /api/plans/{id}/adjust-next-week/` (다음 주 조정). 실제 응답은 4주 전체이고 샘플은 2주만 적었다. 계획 운동의 `target_weight`는 처음 루틴부터 AI가 체성분을 보고 정한 값이 들어가고(맨몸·밴드·버티는 운동은 null), `is_added`는 운동 화면에서 직접 추가한 운동이면 true다. 계획 운동이 들어가는 다른 응답(`today.json`, `session_detail.json`, `replace.json`, `move_to_today.json`)도 같다 |
| `workouts/session_detail.json` | `POST /api/workout-days/{id}/start/` (새로 시작 201, 이어하기 200, 오늘보다 뒤인 날·완료한 날·지난 플랜은 400. 놓친 운동은 2일이 지났거나, 오늘 할 운동이 있거나, 오늘 이미 운동했으면 400), `GET /api/sessions/{id}/` (화면 새로고침용) |
| `workouts/session_log.request.json`, `workouts/session_log.json` | `POST /api/sessions/{id}/logs/` (같은 종목을 다시 보내면 덮어쓴다) |
| `body/extract.json` | `POST /api/body-compositions/extract/` (multipart `image`). 저장은 하지 않고 읽은 값만 준다. 못 읽은 값은 null. 부위별 근육은 다섯 부위가 모두 있고 부위마다 `kg`, `level` |

### 김유민이 만들고 김유민 화면에서 쓰는 것 (참고용)

| 파일 | API |
| --- | --- |
| `community/posts.json` | `GET /api/community/posts/` (20개씩, `?mine=true`면 내 글만). `show_set_details`가 false면 `sets`는 null |
| `community/post.request.json`, `community/post.json` | `POST /api/community/posts/` (201), `GET`·`PATCH /api/community/posts/{id}/`. 수정은 제목, 본문, `show_set_details`만 가능. `author_streak`은 작성자의 연속 운동 횟수(정수, 목록에도 있음) |
| `community/like.json` | `PUT`·`DELETE /api/community/posts/{id}/like/` |
| `community/comment.request.json`, `community/comments.json` | `GET /api/community/posts/{id}/comments/` (배열, 오래된 순). `POST`와 `PATCH /api/community/comments/{id}/`는 배열의 한 항목과 같은 모양 |
| `dashboard/summary.json` | `GET /api/dashboard/summary/?period=7d\|30d\|90d` (기본 30d, 그 외 400). `completion_rate`는 계획이 없으면 null, `streak`은 쉬는 날을 뺀 횟수, `body_composition`의 `latest`는 기록이 없으면, `change`는 기록이 두 개보다 적으면 null. 샘플은 목록을 줄여 적었다 |
| `dashboard/calendar.json` | `GET /api/dashboard/calendar/?month=YYYY-MM` (없으면 이번 달, 형식이 틀리거나 2000~2100년 밖이면 400). `days`에는 계획한 날과 운동을 완료한 날만 날짜순으로 온다. `state`는 `done`(그날 완료한 운동이 있음), `moved`(그날 계획을 다른 날 함, 한 날은 `workout_day.done_on`), `planned`(오늘이거나 앞으로), `missed`(지난 계획을 하지 않음) 중 하나. 계획이 없던 날에 운동했으면 `workout_day`는 null. `plan`은 지금 플랜의 `start_date`·`end_date`(플랜이 없으면 null)이고, 기록이 없는 날이 쉬는 날인지 플랜이 없거나 끝난 날인지 화면이 나눌 때 쓴다. 샘플은 목록을 줄여 적었다 |

### 공통

| 파일 | 내용 |
| --- | --- |
| `common/error_detail.json` | 403·404 등 일반 오류 |
| `common/error_validation.json` | 400 입력값 오류 |
| `common/error_ai.json` | 503 AI 실패 |
| `common/paginated.json` | 페이지 형식 목록 |

---

## 7. 백엔드 내부 약속

- **출석:** `POST /api/sessions/{id}/complete/`(최성민) 안에서 김유민이 만든 함수를 호출한다.
  ```python
  # attendance/services.py (김유민)
  def record_attendance(user, workout_day) -> dict:
      """필수 운동을 모두 완료했으면 Attendance 생성. 같은 날 중복 생성 안 함."""
      return {"date": "2026-12-16", "created": True, "current_streak": 3}
  ```
  반환값은 그대로 응답의 `attendance`에 들어간다 (`workouts/session_complete.json`).
- **대시보드:** 김유민의 `dashboard`는 API를 거치지 않고 `SetLog`, `WorkoutSession`, `BodyComposition` 모델을 직접 조회한다. 필드는 명세서 8절 기준.
- **버티는 운동:** 종목 기록의 `is_hold`가 true면(플랭크 등) `sets`의 `reps`는 횟수가 아니라 초다.
- **볼륨 계산:** 완료 세트(`completed=true`)만 포함. `sessions_completed.json`의 `total_volume_kg`, `completed_sets`도 같은 기준이다.
- **완료 세션 공유 여부:** `is_posted`는 해당 세션으로 작성한 게시물이 있으면 true. `?unposted=true`면 false인 것만 준다. `GET /api/sessions/{id}/`에도 같은 값이 있다.

### `workouts` 모델 (2026-12-21 확정)

다른 앱에서는 아래 이름 그대로 참조한다. 이름이나 필드를 바꿔야 하면 먼저 알린다.

| 모델 | 필드 | 역참조 이름 |
| --- | --- | --- |
| `WorkoutPlan` | user, title, goal, start_date, end_date, status(`ACTIVE`/`ARCHIVED`), source(`AI`/`MANUAL`), generation_version, created_at | `user.workout_plans` |
| `PlanWeek` | plan, week_number, focus, adjustment_reason | `plan.weeks` |
| `WorkoutDay` | week, scheduled_date, title, estimated_minutes(AI가 준 값. API는 계획한 운동으로 계산한 값을 준다), status(`PLANNED`/`IN_PROGRESS`/`COMPLETED`/`SKIPPED`), completed_at | `week.days` |
| `PlannedExercise` | workout_day, exercise, order, target_sets, target_reps_min, target_reps_max, target_weight?, rest_seconds, notes, is_required, replaced_from? | `workout_day.planned_exercises` |
| `WorkoutSession` | user, workout_day, started_at, ended_at?, status(`IN_PROGRESS`/`COMPLETED`), overall_rpe?, fatigue?, pain_occurred, pain_area?, feedback_note | `user.workout_sessions`, `workout_day.sessions` |
| `ExerciseLog` | session, planned_exercise?, exercise, satisfaction(0~5), rpe?(1~10), pain_occurred, pain_area?, note | `session.exercise_logs` |
| `SetLog` | exercise_log, set_number, weight_kg, reps, completed | `exercise_log.sets` |
| `ExercisePreference` | user, exercise, rating_avg, rating_count, last_rating?, replace_out_count, replace_in_count | `user.exercise_preferences`, `exercise.preferences` |
| `BodyComposition` (`bodymetrics`) | user, measured_at, weight_kg, skeletal_muscle_mass_kg?, body_fat_mass_kg?, body_fat_percentage?, bmi?, inbody_score?, segmental_muscle?(JSON), extraction_confidence?, source(`IMAGE`/`MANUAL`), user_confirmed, created_at | `user.body_compositions` |

`?`는 null 가능.

- **커뮤니티에서 참조:** `"workouts.WorkoutSession"`으로 연결한다. 세션이 삭제돼도 게시물이 남도록 `on_delete=models.SET_NULL, null=True`로 둔다. 게시할 수 있는 세션은 `user`가 본인이고 `status == "COMPLETED"`인 것이다.
- **후기에 필요한 값:** 운동 날짜는 `session.workout_day.scheduled_date`, 루틴 제목은 `session.workout_day.title`, 종목과 세트는 `session.exercise_logs`와 각 log의 `sets`에서 읽는다.
- **운동 교체:** `PlannedExercise`의 `exercise`를 새 운동으로 바꾸고, 원래 운동을 `replaced_from`(Exercise FK)에 넣는다. id와 순서는 그대로 유지한다 (`workouts/replace.json`). 응답은 `workouts.serializers.PlannedExerciseSerializer`를 쓰면 샘플과 같은 모양이 된다.
- **대체 운동 버튼 자리:** `src/components/workout/ExerciseLogCard.vue`의 `actions` 슬롯에 버튼을 넣는다. 교체한 뒤 `WorkoutSessionView.vue`의 `load()`를 다시 부르면 새 운동으로 바뀌고, 교체 전에 저장한 기록은 화면 아래에 따로 남는다.
- `weight_kg`와 `target_weight`는 `Decimal`이다. JSONField에 넣을 때는 `float()`로 바꾼다.
