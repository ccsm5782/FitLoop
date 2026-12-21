# FitLoop

AI가 내 몸 상태와 목표에 맞춰 4주 운동 루틴을 만들고, 운동한 기록으로 다음 주 루틴을 다시 고쳐 주는 운동 관리 서비스입니다.

SSAFY 1학기 관통 프로젝트 · 최성민, 김유민 · 2026-12-11 ~ 2026-12-24

![Python 3.11](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![Django 5.2](https://img.shields.io/badge/Django-5.2-092E20?logo=django&logoColor=white)
![Vue.js 3](https://img.shields.io/badge/Vue.js-3-4FC08D?logo=vuedotjs&logoColor=white)
![Vite 8](https://img.shields.io/badge/Vite-8-646CFF?logo=vite&logoColor=white)
![SQLite 3](https://img.shields.io/badge/SQLite-3-003B57?logo=sqlite&logoColor=white)
![SSAFY GMS gpt-5.4-mini](https://img.shields.io/badge/SSAFY%20GMS-gpt--5.4--mini-F97316)

- [작동 화면](#작동-화면)
- [주요 기능](#주요-기능)
- [실행 방법](#실행-방법)
- [데모 데이터](#데모-데이터)
- [AI 활용](#ai-활용)
- [기능별 구현](#기능별-구현)
- [해결한 문제](#해결한-문제)
- [화면과 API](#화면과-api)
- [데이터 모델](#데이터-모델)
- [협업 방식](#협업-방식)
- [데이터 출처](#데이터-출처)

## 작동 화면

데모 계정으로 실제 서비스를 조작한 화면입니다. AI를 기다리는 시간과 반복되는 입력은 짧게 줄였습니다.

**AI가 프로필에 맞는 4주 루틴을 만듭니다** (실제 7~9초)

![새 플랜 만들기를 누르면 AI가 4주 루틴을 만들고 주차별 운동이 나오는 과정](docs/images/routine.gif)

**운동을 기록하면 다음 주 루틴이 바뀝니다** (실제 약 3초)

![세트와 만족도, 무릎 통증을 기록하고 운동을 마친 뒤 AI가 레그프레스를 다른 운동으로 바꾸는 과정](docs/images/record_adjust.gif)

**인바디 사진에서 체성분 수치를 읽습니다** (실제 약 2초)

![인바디 이미지를 올리면 AI가 수치를 읽고, 확인 후 저장하면 이전 기록과 비교되는 과정](docs/images/inbody.gif)

**완료한 운동을 후기로 공유하고, 다른 사용자가 좋아요와 댓글을 남깁니다**

![운동 완료 화면에서 후기를 써서 게시하고, 다른 계정으로 좋아요와 댓글을 남기는 과정](docs/images/community.gif)

<!-- 김유민: 대체 운동, 대시보드의 작동 화면을 같은 형식으로 추가. 파일은 docs/images/에 저장 -->

<details>
<summary>멈춘 화면으로 자세히 보기</summary>

| 4주 플랜 | 오늘의 운동 |
| --- | --- |
| ![주차별 운동일과 종목이 보이는 4주 플랜 화면](docs/images/plan.png) | ![스쿼트의 시작 자세와 종료 자세 사진이 보이는 오늘의 운동 화면](docs/images/today.png) |

| 운동 기록 | AI 다음 주 조정 |
| --- | --- |
| ![세트별 중량과 횟수, 만족도, 체감 강도, 통증을 입력하는 화면](docs/images/record.png) | ![조정한 이유와 바뀐 4주차 운동이 보이는 화면](docs/images/adjusted.png) |

| 인바디 분석 결과 확인 | 체성분 기록 |
| --- | --- |
| ![AI가 읽은 체성분 수치를 확인하고 고치는 화면](docs/images/inbody_confirm.png) | ![최근 체성분과 이전 측정값을 비교하는 화면](docs/images/inbody_list.png) |

</details>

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
| 커뮤니티 | 완료한 운동 후기 공유, 좋아요, 댓글 | 김유민 | 완료 |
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

**시연 순서** (`demo_minsu`로 로그인)

1. **플랜:** 3주차가 먼저 열립니다. 2주차에서 빠진 날은 "미완료"로 보입니다.
2. **오늘의 운동:** 자세 사진을 보고 운동을 시작합니다.
3. **기록:** 종목마다 중량, 횟수, 만족도, RPE를 저장하고 운동을 완료합니다.
4. **후기:** 완료 화면에서 "후기 쓰기"를 눌러 게시합니다. 로그아웃하고 `demo_jisu`로 로그인하면 좋아요와 댓글을 남길 수 있습니다.
5. **다음 주 조정:** 다시 `demo_minsu`로 로그인해 플랜 화면에서 "4주차 조정하기"를 누르면 바뀐 계획과 이유가 나옵니다.
6. **인바디:** [예시 이미지](docs/demo/inbody_sample.png)를 올려 수치를 확인하고 저장하면 이전 기록과 비교됩니다. 직접 만든 이미지이며 실제 측정 결과가 아닙니다.
7. **새 루틴:** 플랜 화면에서 "새로 만들기"를 누르면 AI가 4주 루틴을 다시 만듭니다.

<!-- 김유민: 대체 운동(2번과 3번 사이), 대시보드 순서를 추가 -->

## AI 활용

모든 AI 호출은 Django 서버에서 [ai/client.py](FitLoop/backend/ai/client.py)로만 하고, 프롬프트는 [ai/prompts.py](FitLoop/backend/ai/prompts.py)에 모아 두었습니다.

| 기능 | AI에 보내는 것 | AI가 돌려주는 것 | 코드 |
| --- | --- | --- | --- |
| 4주 루틴 추천 | 프로필, 조건에 맞게 거른 후보 운동 | 주차·날짜별 운동, 세트, 횟수 | [services.py](FitLoop/backend/workouts/services.py) |
| 다음 주 조정 | 완료율, 평균 RPE, 통증, 선호 운동 요약 | 수정한 다음 주 계획과 이유 | [adjustments.py](FitLoop/backend/workouts/adjustments.py) |
| 인바디 분석 | 인바디 이미지 | 체중, 골격근량 등 6개 항목 | [bodymetrics/services.py](FitLoop/backend/bodymetrics/services.py) |

**추천 방식:** 전체 운동을 AI에 맡기지 않습니다. 먼저 Django가 운동 수준, 장소, 통증 부위로 후보를 고르고, AI는 그 안에서만 루틴을 짭니다. 예를 들어 무릎이 아픈 초급자(`demo_minsu`)는 897개 중 69개만 AI에 보냅니다.

**AI 응답을 그대로 믿지 않습니다.**

1. JSON 구조, 후보에 있는 운동인지, 날짜 중복, 세트 수를 검사합니다.
2. 문제가 있으면 어떤 점이 틀렸는지 알려주고 한 번만 다시 요청합니다.
3. 그래도 실패하면 저장하지 않습니다. 루틴 생성은 다시 시도 버튼을 보여주고, 다음 주 조정은 정해진 규칙으로 대신 계산합니다.
4. 인바디 수치는 사용자가 확인하고 고친 값만 저장합니다. 못 읽은 값은 추측하지 않고 비워 둡니다.

**개인정보:** 아이디와 닉네임은 AI에 보내지 않습니다. 인바디 이미지는 분석이 끝나면 성공 여부와 관계없이 서버에서 바로 지웁니다.

## 기능별 구현

### AI 4주 루틴 추천 (최성민)

```mermaid
flowchart LR
    A[프로필] --> B[Django<br/>후보 운동 고르기]
    B --> C[AI<br/>4주 루틴 작성]
    C --> D{Django 검증}
    D -- 통과 --> E[(한 번에 저장)]
    D -- 실패 --> F[틀린 점을 알려주고<br/>한 번만 재요청]
    F --> D
    D -- 또 실패 --> G[저장하지 않고<br/>다시 시도 버튼 표시]
```

- **후보 고르기:** 운동 수준과 장소에 맞는 기구로 거른 뒤, 통증 부위에 부담이 되는 동작을 뺍니다. 무릎이 아프면 점프와 런지, 허리가 아프면 데드리프트가 빠집니다. 남은 운동은 근육마다 5개씩 고르고, 집중 부위는 9개까지 고릅니다. ([selectors.py](FitLoop/backend/workouts/selectors.py))
- **운동 날짜:** 쉬는 날이 고르게 들어가도록 Django가 정합니다. AI는 정해진 날짜에 운동만 채웁니다.
- **저장:** 검증을 통과한 루틴만 하나의 transaction으로 저장합니다. 새 플랜을 만들면 기존 플랜은 지우지 않고 보관 상태로 바꿉니다.

### 운동 기록 (최성민)

- 세트별 중량·횟수·완료 여부와 종목별 만족도(0~5), RPE(1~10), 통증을 저장합니다. 중간에 나갔다 와도 이어서 할 수 있습니다.
- 통증을 체크하면 부위를 고르게 하고, 운동을 중단하라는 안내를 보여 줍니다.
- 만족도는 `ExercisePreference`에 평균으로 쌓이고, 다음 주 조정에서 선호 운동을 고를 때 씁니다. 기록을 고쳐도 두 번 더해지지 않게 매번 전체 기록으로 다시 계산합니다.
- 완료한 운동은 수정할 수 없고, 플랜 화면에서 다시 볼 수 있습니다.

### AI 다음 주 조정 (최성민)

강도를 올릴지 내릴지는 Django가 정하고, AI는 그 범위 안에서 운동 구성을 고칩니다.

| 이번 주 결과 | 다음 주 |
| --- | --- |
| 완료율 60% 미만 또는 평균 RPE 9 이상 | 세트 수를 줄임 |
| 완료율 80% 이상이고 평균 RPE 5 이하, 통증 없음 | 중량을 2.5% 올림 (0.5kg 단위). 세트 수는 줄이지 않음 |
| 그 외 | 비슷하게 유지 |

- 통증을 기록한 주에는 운동이 쉬웠어도 중량을 올리지 않습니다.
- 통증이 있었던 운동과 평균 만족도가 1점 미만인 운동은 빼고 다른 운동으로 바꿉니다.
- 완료율과 RPE가 들어간 설명은 Django가 만들고, AI는 운동 구성을 어떻게 바꿨는지만 한 문장으로 씁니다.
- AI가 실패하면 기존 계획을 복사한 뒤 같은 규칙으로 세트와 운동을 바꿉니다. 그래서 AI 서버가 멈춰도 조정은 됩니다.

### AI 인바디 분석 (최성민)

1. jpg, png, webp 이미지인지, 10MB 이하인지, 실제로 열리는지 검사합니다.
2. 사진을 다시 저장하면서 촬영 위치 같은 정보를 지웁니다.
3. AI가 측정일, 체중, 골격근량, 체지방량, 체지방률, BMI를 읽습니다.
4. 값이 일반적인 범위를 벗어나거나 체중·체지방량·체지방률이 서로 맞지 않으면 확인 안내를 붙입니다.
5. 사용자가 확인한 값만 저장합니다. 이미지 없이 직접 입력할 수도 있습니다.

<!-- 김유민: 대체 운동, 출석·연속 운동일, 커뮤니티, 대시보드를 위와 같은 형식(### 기능 이름 (김유민))으로 추가 -->

### 테스트

AI 응답은 가짜로 바꿔서 실행하므로 네트워크와 GMS 키가 필요 없습니다. AI가 없는 운동을 고르거나, 날짜를 틀리거나, 응답하지 않는 경우와 다른 사용자의 기록에 접근하는 경우를 확인합니다.

| 앱 | 테스트 | 확인하는 것 |
| --- | --- | --- |
| `ai` | 22개 | GMS 요청 형식, 시간 초과와 재시도, 잘못된 JSON, 키가 오류 메시지에 남지 않는지 |
| `workouts` | 65개 | 후보 고르기, 루틴 검증과 저장, 운동 기록, 다음 주 조정, 데모 데이터 |
| `bodymetrics` | 10개 | 이미지 검사, 실패해도 임시 이미지가 지워지는지, 이상한 값 처리 |
| `community` | 22개 | 완료한 본인 운동만 공유되는지, 좋아요 중복, 작성자만 수정·삭제 |
| `accounts`, `profiles`, `exercises` | 18개 | 가입·로그인, 프로필, 운동 데이터 |

## 해결한 문제

| 문제 | 원인 | 해결 |
| --- | --- | --- |
| 개발 중에 AI 호출이 404로 실패 | 쓰던 모델 `gpt-5-mini`의 서비스 종료 | 모델 이름을 `.env`에서 읽게 해 두어서 두 줄만 `gpt-5.4-mini`로 바꿈 |
| AI가 운동량을 늘렸다고 설명했는데 실제로는 39세트에서 35세트로 줄어듦 | 세트 수와 설명을 모두 AI가 정함 | 세트 수 범위와 강도 설명은 Django가 정함 |
| 다음 주 조정의 첫 응답이 검증에 걸려 다시 요청함 | 통증 때문에 빠져야 하는 운동을 AI가 그대로 둠 | 빼야 하는 운동 목록을 프롬프트에 따로 적어 보냄. 확인할 때 걸린 시간이 7초에서 3.5초로 줄어듦 |
| 플랭크의 목표가 초가 아니라 횟수로 표시됨 | 버티는 운동도 횟수로 처리함 | 운동 데이터의 `force`가 `static`이면 초로 표시하고, AI에도 초로 적게 함 |
| 운동을 바꿔도 이전 기록이 "기록 완료"로 보임 | 계획 번호만으로 기록을 찾음 | 운동 번호까지 같을 때만 그 운동의 기록으로 봄 |
| 머지 요청이 `develop`이 아니라 `master`로 합쳐짐 | GitLab이 대상 브랜치를 기본 브랜치(`master`)로 자동 선택 | 되돌리지 않음. revert하면 마감 때 develop을 합쳐도 파일이 돌아오지 않음을 시험으로 확인(227개 중 54개만 남음). develop을 같은 내용으로 맞추고, 머지 요청 대상을 확인하는 규칙 추가 |
| 테스트는 모두 통과했지만 로컬 DB에는 새 테이블이 없었음 | 테스트는 새 DB에 마이그레이션을 모두 적용하고 돌아서, 로컬 DB에 빠진 마이그레이션을 못 잡음 | pull한 뒤 `migrate`를 공유 문서의 요청으로 남기고, `showmigrations`로 확인 |
| 운동 이름이 모두 영어로 나옴 | 데이터셋에 한글 이름이 없고, 운동 번호는 PC마다 다름 | 데이터의 고유 이름(`external_id`) 기준으로 자주 쓰는 운동 76개에 한글 이름을 붙이고, `migrate`만 하면 반영되게 함 |
| 프로필을 다시 저장하면 기존 값이 기본값으로 덮어써짐 | 화면이 저장된 프로필을 불러오지 않음 | 기존 값을 채우고, 불러오기에 실패하면 저장을 막음 |
| 후기에서 플랭크가 "0kg × 45"로 보임 | 버티는 운동도 "중량 × 횟수"로 표시 | 후기 기록에 `is_hold`를 넣어 "45초"로 표시 |

김유민이 맡은 문제의 원인, 시도한 방법, 시험 결과는 [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md)에 자세히 적었다.

<!-- 김유민: 대체 운동, 출석, 대시보드에서 해결한 문제를 표에 추가 -->

## 화면과 API

| 화면 | 주소 |
| --- | --- |
| 로그인, 회원가입 | `/login`, `/signup` |
| 프로필 | `/onboarding` |
| 운동 검색, 상세 | `/exercises`, `/exercises/:id` |
| 4주 플랜 | `/plans` |
| 오늘의 운동, 운동 수행 | `/workout/today`, `/workout/sessions/:id` |
| 체성분 기록, 이미지 올리기, 확인 | `/body-compositions`, `/body-compositions/upload`, `/body-compositions/confirm` |

<!-- 김유민: 새 화면은 위 표에, 새 API는 아래 표에 추가 -->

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

<!-- 김유민: CommunityPost, PostLike, Comment, Attendance, ReplacementHistory를 위 그림과 아래 M:N 설명에 추가 -->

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
| `feature/demo-readme`, `feature/readme-detail` | 데모 데이터, README |
| `feature/community` | 커뮤니티 |

**커밋:** `타입: 한글 요약` 형식으로, 기능 하나가 동작하는 단위로 남깁니다. 타입은 `feat`, `fix`, `docs`, `refactor`, `test`, `chore`, `style`을 씁니다.

자세한 규칙은 [docs/CONVENTIONS.md](docs/CONVENTIONS.md), 진행 상황과 서로에게 한 요청은 [docs/TEAM_LOG.md](docs/TEAM_LOG.md)에 있습니다.

## 데이터 출처

- 운동 정보와 사진: [free-exercise-db](https://github.com/yuhonas/free-exercise-db). Unlicense(퍼블릭 도메인)라서 출처 표시 의무 없이 쓸 수 있습니다. 2026-12-21에 받은 데이터는 운동 897개, 사진 1,746장입니다.

FitLoop의 운동 추천은 일반적인 정보 제공을 위한 것이며 의료적 진단이나 처방을 대체하지 않습니다. 통증, 어지럼증 또는 이상 증상이 있으면 즉시 운동을 중단하고 의료 전문가와 상담하세요.
