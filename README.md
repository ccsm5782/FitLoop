# FitLoop

AI가 내 몸 상태와 목표에 맞춰 4주 운동 루틴을 만들고, 운동한 기록으로 다음 주 루틴을 다시 고쳐 주는 운동 관리 서비스입니다.

SSAFY 1학기 관통 프로젝트 · 최성민, 김유민 · 2026-12-11 ~ 2026-12-24

- [주요 기능](#주요-기능)
- [실행 방법](#실행-방법)
- [데모 데이터](#데모-데이터)
- [AI 활용](#ai-활용)
- [화면과 API](#화면과-api)
- [데이터 모델](#데이터-모델)
- [협업 방식](#협업-방식)
- [데이터 출처](#데이터-출처)

## 주요 기능

| 기능 | 내용 | 담당 | 상태 |
| --- | --- | --- | --- |
| 회원·프로필 | JWT 로그인, 신체 정보·목표·일정·통증 부위 입력 | 김유민 | 완료 |
| 운동 정보 | 운동 897개와 자세 사진, 검색·상세 | 김유민 | 완료 |
| **AI 루틴 추천** | 프로필에 맞는 4주 루틴 생성 | 최성민 | 완료 |
| 운동 기록 | 세트별 중량·횟수, 만족도, 체감 강도(RPE), 통증 기록 | 최성민 | 완료 |
| **AI 다음 주 조정** | 이번 주 기록을 반영해 다음 주 루틴 수정 | 최성민 | 완료 |
| **AI 인바디 분석** | 인바디 이미지에서 체성분 수치 추출, 확인 후 저장 | 최성민 | 완료 |
| 대체 운동, 출석 | 기구가 없거나 아플 때 다른 운동 추천, 연속 운동일 | 김유민 | 개발 중 |
| 커뮤니티 | 완료한 운동 후기 공유, 좋아요, 댓글 | 김유민 | 개발 중 |
| 대시보드 | 볼륨, 예상 1RM, 완료율, 체성분 변화 차트 | 김유민 | 개발 중 |

**기술:** Django 5.2, Django REST Framework, Simple JWT, SQLite / Vue 3, Vite, Pinia, Vue Router, Axios / SSAFY GMS (`gpt-5.4-mini`)

## 실행 방법

Python 3.11, Node.js 22.12 이상에서 실행합니다. 아래 명령은 Git Bash 기준이며, 저장소 루트에서 시작합니다.

### 1. 백엔드

```bash
# 운동 데이터 받기 (사진 포함 약 100MB, 저장소에는 올리지 않음)
git clone --depth 1 https://github.com/yuhonas/free-exercise-db.git

cd FitLoop/backend
python -m venv venv
source venv/Scripts/activate        # macOS·Linux: source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env                # 아래 표를 보고 값을 채운다

python manage.py migrate
python manage.py import_exercises ../../free-exercise-db
python manage.py runserver          # http://127.0.0.1:8000
```

`.env`에서 채울 값은 두 가지이고, 나머지는 그대로 둡니다. 이 파일은 git에 올라가지 않습니다.

| 이름 | 값 |
| --- | --- |
| `DJANGO_SECRET_KEY` | 임의의 긴 문자열. 만드는 명령은 `.env.example`에 있습니다. |
| `GMS_API_KEY` | SSAFY GMS에서 발급한 키. 없어도 서버는 켜지지만 AI 기능은 쓸 수 없습니다. |

### 2. 프론트엔드

새 터미널을 열고 저장소 루트에서 실행합니다.

```bash
cd FitLoop/frontend
cp .env.example .env
npm ci
npm run dev                         # http://localhost:5173
```

### 3. 테스트

`FitLoop/backend`에서 실행합니다.

```bash
python manage.py test               # AI를 호출하지 않으며 네트워크 없이 실행됨
python -m ai.smoke_test             # 실제 GMS 연결 확인 (크레딧 사용)
```

## 데모 데이터

운동 데이터를 가져온 뒤 실행하면 두 계정과 2주치 운동·체성분 기록이 만들어집니다. 오늘 할 운동이 항상 준비되어 있어 바로 시연할 수 있고, AI는 호출하지 않습니다.

```bash
python manage.py seed_demo --password "원하는 비밀번호"
python manage.py seed_demo --password "원하는 비밀번호" --reset   # 지우고 다시 만들기
```

| 아이디 | 내용 |
| --- | --- |
| `demo_minsu` | 근육 증가 목표, 무릎 통증. 완료한 운동 5회(하루 빠짐), 체성분 4건 |
| `demo_jisu` | 체력 향상 목표. 완료한 운동 6회, 체성분 2건 |

인바디 분석은 [docs/demo/inbody_sample.png](docs/demo/inbody_sample.png)로 시연합니다. 직접 만든 예시 이미지이며 실제 측정 결과가 아닙니다.

## AI 활용

모든 AI 호출은 Django 서버에서 [ai/client.py](FitLoop/backend/ai/client.py)로만 하고, 프롬프트는 [ai/prompts.py](FitLoop/backend/ai/prompts.py)에 모아 두었습니다.

| 기능 | AI에 보내는 것 | AI가 돌려주는 것 | 코드 |
| --- | --- | --- | --- |
| 4주 루틴 추천 | 프로필, 조건에 맞게 거른 후보 운동 | 주차·날짜별 운동, 세트, 횟수 | [services.py](FitLoop/backend/workouts/services.py) |
| 다음 주 조정 | 완료율, 평균 RPE, 통증, 선호 운동 요약 | 수정한 다음 주 계획과 이유 | [adjustments.py](FitLoop/backend/workouts/adjustments.py) |
| 인바디 분석 | 인바디 이미지 | 체중, 골격근량 등 6개 항목 | [bodymetrics/services.py](FitLoop/backend/bodymetrics/services.py) |

**추천 방식:** 전체 운동을 AI에 맡기지 않습니다. 먼저 Django가 운동 수준, 장소, 통증 부위로 후보를 고르고, AI는 그 안에서만 루틴을 짭니다.

**AI 응답을 그대로 믿지 않습니다.**

1. JSON 구조, 후보에 있는 운동인지, 날짜 중복, 세트 수를 검사합니다.
2. 문제가 있으면 어떤 점이 틀렸는지 알려주고 한 번만 다시 요청합니다.
3. 그래도 실패하면 저장하지 않습니다. 루틴 생성은 다시 시도 버튼을 보여주고, 다음 주 조정은 정해진 규칙으로 대신 계산합니다.
4. 인바디 수치는 사용자가 확인하고 고친 값만 저장합니다. 못 읽은 값은 추측하지 않고 비워 둡니다.

**개인정보:** 아이디와 닉네임은 AI에 보내지 않습니다. 인바디 이미지는 분석이 끝나면 성공 여부와 관계없이 서버에서 바로 지웁니다.

## 화면과 API

| 화면 | 주소 |
| --- | --- |
| 로그인, 회원가입 | `/login`, `/signup` |
| 프로필 | `/onboarding` |
| 운동 검색, 상세 | `/exercises`, `/exercises/:id` |
| 4주 플랜 | `/plans` |
| 오늘의 운동, 운동 수행 | `/workout/today`, `/workout/sessions/:id` |
| 체성분 기록, 이미지 올리기, 확인 | `/body-compositions`, `/body-compositions/upload`, `/body-compositions/confirm` |

| Method | API | 설명 |
| --- | --- | --- |
| POST | `/api/auth/signup/`, `/api/auth/token/`, `/api/auth/token/refresh/` | 가입, 로그인, 토큰 갱신 |
| GET | `/api/auth/me/` | 로그인한 사용자 |
| GET, PATCH | `/api/profile/` | 프로필 |
| GET | `/api/exercises/`, `/api/exercises/{id}/` | 운동 검색, 상세 |
| POST | `/api/plans/generate/` | AI 4주 루틴 생성 |
| GET | `/api/plans/current/` | 현재 플랜 |
| POST | `/api/plans/{id}/adjust-next-week/` | 다음 주 조정 |
| GET | `/api/workouts/today/` | 오늘의 운동 |
| POST | `/api/workout-days/{id}/start/` | 운동 시작, 이어하기 |
| GET | `/api/sessions/{id}/` | 운동 기록 조회 |
| POST | `/api/sessions/{id}/logs/`, `/api/sessions/{id}/complete/` | 종목 기록, 운동 완료 |
| GET | `/api/workout-sessions/completed/` | 완료한 운동 목록 |
| POST | `/api/body-compositions/extract/` | 인바디 이미지 분석 (저장하지 않음) |
| GET, POST | `/api/body-compositions/` | 체성분 목록, 저장 |

가입과 토큰 API를 뺀 모든 API는 로그인이 필요하고, 다른 사용자의 기록은 조회할 수 없습니다. 요청과 응답 예시는 [docs/api-samples](docs/api-samples)에 있습니다.

## 데이터 모델

```mermaid
erDiagram
    User ||--o| UserProfile : "프로필"
    User ||--o{ WorkoutPlan : "플랜"
    WorkoutPlan ||--|{ PlanWeek : "4주"
    PlanWeek ||--o{ WorkoutDay : "운동일"
    WorkoutDay ||--o{ PlannedExercise : "계획 종목"
    Exercise ||--o{ PlannedExercise : "사용"
    User ||--o{ WorkoutSession : "수행"
    WorkoutDay ||--o{ WorkoutSession : "실행"
    WorkoutSession ||--o{ ExerciseLog : "종목 기록"
    Exercise ||--o{ ExerciseLog : "수행"
    ExerciseLog ||--|{ SetLog : "세트"
    User ||--o{ ExercisePreference : "선호도"
    Exercise ||--o{ ExercisePreference : "평가"
    User ||--o{ BodyComposition : "체성분"
```

`WorkoutDay`와 `Exercise`는 `PlannedExercise`로, `User`와 `Exercise`는 `ExercisePreference`로 연결되는 M:N 관계입니다.

## 협업 방식

사용자 흐름을 기준으로 기능을 나누고, 각자 맡은 기능의 Django API와 Vue 화면을 함께 만들었습니다.

```text
FitLoop/backend/    Django  accounts, profiles, exercises (김유민) / ai, workouts, bodymetrics (최성민)
FitLoop/frontend/   Vue 3   src/views, src/components, src/api, src/stores
docs/               협업 규칙, API 응답 예시, 작업 공유 문서
pjt_12/             12회차 수업 템플릿
```

**브랜치**

| 브랜치 | 용도 |
| --- | --- |
| `master` | 발표·제출용. 개발이 끝난 뒤 `develop`을 한 번만 병합 |
| `develop` | 기능을 합치는 통합 브랜치 |
| `feature/ai-gms-client` | GMS 연결 |
| `feat/login`, `feature/integrate-login` | Django·Vue 초기 구성, JWT 로그인 |
| `feature/exercise-profile` | 운동 데이터, 프로필 |
| `feature/workouts-models` | 운동 플랜·기록 모델 |
| `feature/ai-routine` | AI 루틴, 운동 기록, 인바디 |
| `feature/demo-readme` | 데모 데이터, README |

**커밋:** `타입: 한글 요약` 형식으로, 기능 하나가 동작하는 단위로 남깁니다. 타입은 `feat`, `fix`, `docs`, `refactor`, `test`, `chore`, `style`을 씁니다.

자세한 규칙은 [docs/CONVENTIONS.md](docs/CONVENTIONS.md), 진행 상황과 서로에게 한 요청은 [docs/TEAM_LOG.md](docs/TEAM_LOG.md)에 있습니다.

## 데이터 출처

- 운동 정보와 사진: [free-exercise-db](https://github.com/yuhonas/free-exercise-db). Unlicense(퍼블릭 도메인)라서 출처 표시 의무 없이 쓸 수 있습니다. 2026-12-21에 받은 데이터는 운동 897개, 사진 1,746장입니다.

FitLoop의 운동 추천은 일반적인 정보 제공을 위한 것이며 의료적 진단이나 처방을 대체하지 않습니다. 통증, 어지럼증 또는 이상 증상이 있으면 즉시 운동을 중단하고 의료 전문가와 상담하세요.
