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
- [배운 점](#배운-점)
- [데이터 출처](#데이터-출처)

## 작동 화면

데모 계정으로 실제 서비스를 조작한 화면입니다. AI를 기다리는 시간과 반복되는 입력은 짧게 줄였습니다.

**AI가 프로필에 맞는 4주 루틴을 만듭니다** (실제 7~14초)

![새 플랜 만들기를 누르면 AI가 4주 루틴을 만들고 주차별 운동이 나오는 과정](docs/images/routine.gif)

**운동을 기록하면 다음 주 루틴이 바뀝니다** (실제 약 3초)

![세트와 만족도, 무릎 통증을 기록하고 운동을 마친 뒤 AI가 레그프레스를 다른 운동으로 바꾸는 과정](docs/images/record_adjust.gif)

**인바디 사진에서 체성분 수치를 읽습니다** (실제 약 2초)

![인바디 이미지를 올리면 AI가 수치를 읽고, 확인 후 저장하면 이전 기록과 비교되는 과정](docs/images/inbody.gif)

**완료한 운동을 후기로 공유하고, 다른 사용자가 좋아요와 댓글을 남깁니다**

![운동 완료 화면에서 후기를 써서 게시하고, 다른 계정으로 좋아요와 댓글을 남기는 과정](docs/images/community.gif)

**운동 중에 아프거나 기구가 없으면 비슷한 운동으로 바꿉니다** (AI 호출 없이 바로)

![대체 운동 창에서 이유를 통증, 부위를 허리로 고르고 바벨 스쿼트를 덤벨 스쿼트로 바꾸는 과정](docs/images/replace.gif)

**대시보드에서 연속 운동, 완료율, 볼륨, 예상 1RM, 체성분 변화를 봅니다**

![대시보드에서 기간을 7일, 90일, 30일로 바꾸고 볼륨 차트를 표로 펼쳐 보는 과정](docs/images/dashboard.gif)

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
| 회원·프로필 | JWT 로그인, 신체 정보·목표·일정 입력, 집중·통증 부위 복수 선택, 면책 동의 | 김유민 | 완료 |
| 운동 정보 | 운동 897개와 자세 사진, 이름 검색과 부위·기구 필터, 상세(주동근·보조근·기구), 자주 쓰는 운동과 대체 후보 121개 한글 이름 | 김유민 | 완료 |
| **AI 루틴 추천** | 프로필에 맞는 4주 루틴 생성 | 최성민 | 완료 |
| 운동 기록 | 세트별 중량·횟수, 만족도, 체감 강도(RPE), 통증 기록 | 최성민 | 완료 |
| **AI 다음 주 조정** | 이번 주 기록을 반영해 다음 주 루틴 수정 | 최성민 | 완료 |
| **AI 인바디 분석** | 인바디 이미지에서 체성분 수치, 인바디 점수, 부위별 근육 추출, 확인 후 저장 | 최성민 | 완료 |
| 체성분 기록 | 이전 측정 대비 증감, 항목별 변화 그래프, 사람 모양 위 부위별 근육 그래프, 기록 삭제 | 김유민 | 완료 |
| 대체 운동 | 기구가 없거나 아프거나 다른 운동을 하고 싶을 때 비슷한 운동 5개 추천, 교체 | 김유민 | 완료 |
| 출석 | 운동을 완료하면 자동 출석, 계획한 날 기준 연속 운동 | 김유민 | 완료 |
| 커뮤니티 | 완료한 운동 후기 공유, 작성자 연속 운동 배지, 좋아요, 댓글 작성·수정, 20개씩 나눠 보기 | 김유민 | 완료 |
| 대시보드 | 오늘의 운동, 연속 운동, 운동 달력, 완료율, 볼륨, 예상 1RM, 부위별 볼륨, 체성분 변화 차트 | 김유민 | 완료 |

**기술:** Django 5.2, Django REST Framework, Simple JWT, SQLite / Vue 3, Vite, Pinia, Vue Router, Axios, Chart.js / SSAFY GMS (`gpt-5.4-mini`)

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

운동 데이터를 가져온 뒤 실행하면 두 계정과 2주치 운동·체성분 기록이 만들어집니다. 날짜는 실행한 날 기준이라 **실행한 날에만** "오늘의 운동"이 준비됩니다. 시연하는 날 아침에 `--reset`으로 다시 만드세요. AI는 호출하지 않습니다.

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
3. **대체 운동:** 운동 화면에서 바벨 스쿼트의 "대체 운동"을 누르고 "기구가 없어요"를 고르면 바벨을 쓰지 않는 스쿼트 5개가 나옵니다. "통증이 있어요 → 무릎"을 고르면 스쿼트 계열은 빠지고 엉덩이·햄스트링 운동이 나오며, 통증이 계속되면 운동을 멈추라는 안내가 함께 나옵니다. 하나를 고르면 그 종목이 바뀝니다.
4. **기록:** 종목마다 중량, 횟수, 만족도, RPE를 저장하고 운동을 완료합니다. 필수 종목을 모두 하면 자동으로 출석하고 연속 운동 횟수가 나옵니다.
5. **후기:** 완료 화면에서 "후기 쓰기"를 눌러 게시합니다. 로그아웃하고 `demo_jisu`로 로그인하면 좋아요와 댓글을 남길 수 있습니다.
6. **다음 주 조정:** 다시 `demo_minsu`로 로그인해 플랜 화면에서 "4주차 조정하기"를 누르면 바뀐 계획과 이유가 나옵니다.
7. **인바디:** [예시 이미지](docs/demo/inbody_sample.png)를 올리면 AI가 체성분, 인바디 점수, 부위별 근육을 읽습니다. 확인하고 저장하면 체성분 기록 화면에서 이전 측정 대비 변화와 항목별 그래프, 부위별 근육 그래프(이전 기록은 점선)가 나옵니다. 예시 이미지에서는 오른다리가 표준에서 표준이상으로 바뀝니다. 직접 만든 이미지이며 실제 측정 결과가 아닙니다.
8. **대시보드:** 홈(`/`)에서 오늘의 운동, 연속 운동, 운동 달력, 완료율, 볼륨, 예상 1RM, 체성분 변화를 봅니다. 위에서 완료한 운동과 저장한 체성분이 바로 반영됩니다. 달력에서 날짜를 누르면 그날 한 운동과 볼륨이 나오고, "기록 보기"로 그날 기록을 엽니다. "기록 분석" 옆 버튼으로 7일, 30일, 90일을 바꿀 수 있습니다.
9. **새 루틴:** 플랜 화면에서 "새로 만들기"를 누르면 AI가 4주 루틴을 다시 만듭니다. 새 플랜을 만들면 대시보드의 완료율이 새 계획 기준으로 바뀌어 처음에는 "-"로 나오니 마지막에 합니다.

## AI 활용

모든 AI 호출은 Django 서버에서 [ai/client.py](FitLoop/backend/ai/client.py)로만 하고, 프롬프트는 [ai/prompts.py](FitLoop/backend/ai/prompts.py)에 모아 두었습니다.

| 기능 | AI에 보내는 것 | AI가 돌려주는 것 | 코드 |
| --- | --- | --- | --- |
| 4주 루틴 추천 | 프로필, 조건에 맞게 거른 후보 운동 | 주차·날짜별 운동, 세트, 횟수 | [services.py](FitLoop/backend/workouts/services.py) |
| 다음 주 조정 | 완료율, 평균 RPE, 통증, 선호 운동 요약 | 수정한 다음 주 계획과 이유 | [adjustments.py](FitLoop/backend/workouts/adjustments.py) |
| 인바디 분석 | 인바디 이미지 | 체성분 6개 항목, 인바디 점수, 부위별 근육량과 등급 | [bodymetrics/services.py](FitLoop/backend/bodymetrics/services.py) |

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
3. AI가 측정일, 체중, 골격근량, 체지방량, 체지방률, BMI, 인바디 점수, 부위별 근육(몸통·양팔·양다리의 근육량과 표준이하·표준·표준이상)을 읽습니다.
4. 값이 일반적인 범위를 벗어나거나 체중·체지방량·체지방률이 서로 맞지 않으면 확인 안내를 붙입니다. 부위별 등급이 "표준 이하", "Over"처럼 적혀 있어도 같은 값으로 맞추고, 알 수 없는 말이면 비워 두고 안내합니다.
5. 사용자가 확인한 값만 저장합니다. 이미지 없이 직접 입력할 수도 있습니다. 점수와 부위별 근육은 없으면 비워 두고 저장합니다.

### 체성분 기록 화면 (김유민)

인바디 앱처럼 이전 측정과 비교해 무엇이 얼마나 바뀌었는지 한눈에 보이게 했습니다. ([BodyCompositionListView.vue](FitLoop/frontend/src/views/BodyCompositionListView.vue))

- **변화 카드:** 인바디 점수, 체중, 골격근량, 체지방량, 체지방률, BMI의 최근 값과 이전 측정 대비 ▲▼를 보여 줍니다. 점수·골격근량은 오르면, 체지방은 내리면 초록, 반대면 빨강으로 표시하고, 체중과 BMI는 목표마다 달라 회색으로 둡니다.
- **변화 그래프:** 카드를 누르면 그 항목의 선 그래프가 나오고, 점마다 값을 적습니다. 기록이 8개를 넘으면 글자가 겹치지 않게 처음, 끝, 가장 큰 값, 가장 작은 값에만 적습니다. 그래프 제목 옆에는 처음 기록 대비 변화를 카드와 같은 색으로 보여 줍니다.
- **부위별 근육 그래프:** 사람 모양 위에 몸통, 양팔, 양다리 5개 축의 오각형을 그립니다. 안쪽부터 표준이하, 표준, 표준이상이고, 이전 기록은 점선으로 겹칩니다. 옆 표에서 등급, 근육량, 이전 대비 변화와 등급 변화를 숫자로 확인합니다. 근육량이 늘면 초록 ▲, 줄면 빨강 ▼입니다. ([SegmentRadar.vue](FitLoop/frontend/src/components/body/SegmentRadar.vue))
- **삭제:** 표의 "삭제"로 본인 기록을 지웁니다. 다른 사람의 기록은 찾을 수 없다고 응답합니다(404).

![사람 모양 위에 부위별 근육 등급을 오각형으로 그리고 이전 기록을 점선으로 겹친 그래프](docs/images/inbody_segments.png)

### 대체 운동 (김유민)

운동 중에 종목을 바꿀 때 AI를 부르지 않고 Django가 점수로 바로 고릅니다. 기다리는 시간이 없고, 같은 조건이면 항상 같은 결과가 나옵니다. ([replacements/services.py](FitLoop/backend/replacements/services.py))

- **이유:** 기구가 없음, 통증, 다른 운동을 하고 싶음 중에서 고릅니다.
- **후보 고르기:** 주동근이 하나도 겹치지 않는 운동은 뺍니다. 프로필의 운동 수준과 장소(헬스장·집)에 맞는 기구만 쓰고, "기구가 없음"이면 같은 기구를 쓰는 운동도 뺍니다. 프로필의 통증 부위와 방금 고른 부위에 부담이 되는 동작은 AI 루틴 추천과 같은 규칙으로 뺍니다.
- **통증으로 바꿀 때:** 그 부위에 부담을 주는 근육이 주동근인 운동은 쉬운 운동이라도 뺍니다. 무릎이 아파서 스쿼트를 바꾸면 대퇴사두 운동은 모두 빠지고, 스쿼트가 함께 쓰던 엉덩이·햄스트링 운동(스티프 레그 데드리프트, 레그 컬 등)을 보여 줍니다. 이때 허리·복근처럼 자세를 잡아 주는 근육은 대신 채울 근육으로 쓰지 않습니다.
- **점수:** 아래 점수가 높은 5개를 보여 줍니다. 점수가 같으면 자주 쓰는 운동, 사진이 있는 운동을 먼저 보여 줍니다.

| 기준 | 점수 |
| --- | --- |
| 주동근이 겹침 | 겹치는 근육마다 5 |
| 보조근이 겹침 | 겹치는 근육마다 2 |
| 같은 종류(근력, 파워리프팅 등) | 2 |
| 같은 동작 방식(복합·단일 관절) | 1 |
| 내 선호 | 평균 만족도 3점 기준 -3 ~ +2, 자주 바꿔서 뺀 운동은 최대 -2 |

- **교체:** 계획 종목의 번호와 순서는 그대로 두고 운동만 바꿉니다. 처음 계획한 운동을 `replaced_from`에 남겨서 여러 번 바꿔도 원래 운동을 기억하고, 원래 운동으로 돌아오면 교체 표시를 지웁니다. 이미 완료한 날, 지금과 같은 운동, 그날 계획에 이미 있는 운동으로는 바꿀 수 없습니다.
- **기록:** 바꾼 이유와 통증 부위를 `ReplacementHistory`에 남기고, 뺀 운동과 넣은 운동의 횟수를 `ExercisePreference`에 더합니다. 자주 뺀 운동은 다음 추천에서 점수가 낮아집니다.

### 출석·연속 운동 (김유민)

- **출석:** 그날 계획한 필수 종목을 모두 1세트 이상 완료하고 운동을 마치면 자동으로 출석합니다. 운동 완료 API가 출석 함수를 부르므로 따로 누를 버튼이 없습니다. 날짜는 운동을 완료한 한국 날짜이고, 하루에 한 번만 기록됩니다. ([attendance/services.py](FitLoop/backend/attendance/services.py))
- **연속 운동:** 달력 날짜가 아니라 플랜에서 운동하기로 한 날을 셉니다. 달력으로 세면 월·수·금에 운동하는 사람은 계획을 모두 지켜도 항상 1일이라서 바꿨습니다.
  - 쉬는 날은 건너뛰고, 운동하기로 한 날을 빠뜨렸을 때만 끊깁니다.
  - 오늘 운동을 아직 안 했으면 끊지 않습니다.
  - 계획한 날의 운동을 다음 날 해도 그날을 지킨 것으로 칩니다.
  - 새 플랜을 만들면 보관된 이전 플랜의 남은 날은 세지 않습니다.
- 운동 완료 화면에 지금 연속 횟수를, 대시보드에 지금과 최고 기록을 보여 줍니다.

### 커뮤니티 (김유민)

- **후기:** 본인이 완료한 운동만 후기로 올릴 수 있고, 운동 하나에 후기는 하나입니다. 게시할 때 운동 기록을 `routine_snapshot`(JSON)으로 복사해 두어서, 나중에 운동 기록이 지워져도 후기는 그대로 남습니다.
- **공개 범위:** 종목, 완료 세트 수, 총 볼륨은 항상 공개합니다. 세트별 중량과 횟수는 작성자가 체크했을 때만 공개합니다. 플랭크처럼 버티는 운동은 "45초"처럼 시간으로 보여 줍니다.
- **좋아요:** 한 사람이 한 게시물에 한 번만 누를 수 있고(DB 제약), 다시 누르면 취소됩니다.
- **댓글:** 500자까지 쓰고, 작성자만 수정·삭제합니다. 수정한 댓글에는 "수정됨"이 붙습니다.
- **목록:** 최신순 20개씩 보여 주고 "더 보기"로 다음 쪽을 붙입니다. 그사이 새 글이 올라와 이미 본 글이 다시 와도 한 번만 보여 줍니다. "전체"와 "내 후기" 탭이 있습니다.
- **연속 배지:** 작성자 이름 옆에 "🔥 N회 연속"을 보여 줍니다. 대시보드와 같은 계산(계획한 날 기준)이고, 한 목록 안에서는 작성자마다 한 번만 계산합니다.

### 대시보드 (김유민)

`GET /api/dashboard/summary/?period=7d|30d|90d` 한 번으로 화면의 숫자를 모두 받고, 운동 달력은 `GET /api/dashboard/calendar/?month=YYYY-MM`으로 한 달씩 받습니다. 운동 기록은 완료한 세트만 셉니다. ([dashboard/services.py](FitLoop/backend/dashboard/services.py))

| 항목 | 계산 |
| --- | --- |
| 오늘의 운동 | 오늘 할 운동, 쉬는 날, 플랜 없음을 구분해서 보여 줌 |
| 연속 운동 | 위 출석 규칙. 지금 기록과 최고 기록 |
| 완료율 | 기간 안의 운동일에서 필수 종목을 완료한 비율. 오늘 아직 안 한 운동은 뺌 |
| 볼륨 | 세트마다 중량 × 횟수를 더해 날짜별 막대로 보여 줌 |
| 예상 1RM | Epley 공식 `중량 × (1 + 횟수 / 30)`. 기록한 날이 많은 3종목. 버티는 운동은 뺌 |
| 부위별 볼륨 | 세트 볼륨을 주동근 수로 나눠 근육마다 더함 |
| 체성분 | 체중, 골격근량, 체지방률과 이전 측정 대비 증감 |
| 운동 달력 | 날짜마다 수행(그날 완료한 운동이 있음), 다른 날 수행(계획을 다른 날 함), 예정(오늘이거나 앞으로), 안 함(지난 계획을 하지 않음) 중 하나. 플랜을 다시 만들었으면 출석과 같은 규칙으로 지금 플랜 날짜만 씀 |

- 차트는 Chart.js로 그립니다. 단위가 다른 체성분은 한 차트에 겹치지 않고 작은 차트 3개로 나눴습니다.
- 차트마다 "표로 보기"가 있어서 색을 구분하기 어려워도 숫자를 확인할 수 있습니다. 표는 칸마다 격자를 넣고 단위는 머리줄에, 숫자는 오른쪽 정렬로 적습니다(체성분 기록 화면의 표도 같은 모양, `styles/table.css`).
- 막대가 많아 칸을 넘으면 볼륨 차트는 옆으로, 부위별 차트는 위아래로 밀어서 봅니다(마우스로 끌어도 됨). 옆으로 밀어도 값 축 글자는 왼쪽에 남고, 처음에는 가장 최근 날짜를 보여 줍니다. 부위별 차트는 막대에 마우스를 올리면 볼륨이 나옵니다.

### 테스트

AI 응답은 가짜로 바꿔서 실행하므로 네트워크와 GMS 키가 필요 없습니다. AI가 없는 운동을 고르거나, 날짜를 틀리거나, 응답하지 않는 경우와 다른 사용자의 기록에 접근하는 경우를 확인합니다.

| 앱 | 테스트 | 확인하는 것 |
| --- | --- | --- |
| `ai` | 22개 | GMS 요청 형식, 시간 초과와 재시도, 잘못된 JSON, 키가 오류 메시지에 남지 않는지 |
| `workouts` | 66개 | 후보 고르기, 루틴 검증과 저장, 운동 기록, 다음 주 조정, 데모 데이터 |
| `bodymetrics` | 15개 | 이미지 검사, 실패해도 임시 이미지가 지워지는지, 이상한 값 처리, 인바디 점수·부위별 근육 검사, 본인 기록만 삭제 |
| `community` | 32개 | 완료한 본인 운동만 공유되는지, 좋아요 중복, 작성자만 수정·삭제, 20개씩 나누기, 댓글 수정, 연속 배지 |
| `replacements` | 15개 | 주동근·기구·통증 조건, 무릎 통증이면 스쿼트 대신 엉덩이·햄스트링 운동, 선호 점수, 교체 후 원래 운동 기억, 완료한 날과 중복 운동 거절 |
| `attendance` | 12개 | 필수 종목을 다 해야 출석, 하루 한 번, 쉬는 날 건너뛰기, 다음 날 운동, 새 플랜 |
| `dashboard` | 12개 | 기간별 합계, 예상 1RM, 버티는 운동 제외, 다른 사용자 기록 제외, 데모 데이터, 달력 날짜별 상태(수행·다른 날 수행·예정·안 함), 다시 만든 플랜, 월 형식 검사 |
| `accounts`, `profiles`, `exercises` | 23개 | 가입·로그인, 프로필과 부위·통증 설명 검증, 운동 데이터, 한글 이름, 없는 운동의 한글 안내 |

모두 197개입니다.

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
| 운동 이름이 모두 영어로 나옴 | 데이터셋에 한글 이름이 없고, 운동 번호는 PC마다 다름 | 데이터의 고유 이름(`external_id`) 기준으로 자주 쓰는 운동 76개와 데모에서 나오는 대체 후보 45개에 한글 이름을 붙이고, `migrate`만 하면 반영되게 함 |
| 프로필을 다시 저장하면 기존 값이 기본값으로 덮어써짐 | 화면이 저장된 프로필을 불러오지 않음 | 기존 값을 채우고, 불러오기에 실패하면 저장을 막음 |
| 후기에서 플랭크가 "0kg × 45"로 보임 | 버티는 운동도 "중량 × 횟수"로 표시 | 후기 기록에 `is_hold`를 넣어 "45초"로 표시 |
| 월·수·금 데모 계정이 계획을 다 지켜도 "1일 연속" | 연속 운동을 달력 날짜로 셈 | 플랜에서 운동하기로 한 날만 세고 쉬는 날은 건너뜀 |
| 대시보드에서 쉬는 날과 플랜이 없는 사용자가 똑같이 보임 | 오늘의 운동 API가 두 경우 모두 빈 값을 줌 | 현재 플랜을 함께 조회해 "쉬는 날"과 "플랜 만들기 안내"를 나눔 |
| 무릎이 아파서 스쿼트를 바꾸는데 다른 스쿼트가 추천됨 | 루틴 추천용 규칙은 무릎 통증에도 쉬운 대퇴사두 운동을 남김 | 통증으로 바꿀 때만 그 근육 운동을 모두 빼고, 원래 운동의 보조근(엉덩이·햄스트링)으로 대신 채움 |
| 대시보드 막대 차트의 첫 막대와 마지막 막대가 반씩 잘림 | 선 그래프용으로 넣은 축 설정(`offset`)이 막대 차트의 기본값까지 꺼 버림 | 막대 차트는 `offset`을 켜고, 막대가 많을 때는 차트 안에서 밀어서 보게 함 |

김유민이 맡은 문제의 원인, 시도한 방법, 시험 결과는 [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md)에 자세히 적었다.

## 화면과 API

| 화면 | 주소 |
| --- | --- |
| 로그인, 회원가입 | `/login`, `/signup` |
| 프로필 | `/onboarding` |
| 운동 검색, 상세 | `/exercises`, `/exercises/:id` |
| 4주 플랜 | `/plans` |
| 오늘의 운동, 운동 수행 | `/workout/today`, `/workout/sessions/:id` |
| 체성분 기록, 이미지 올리기, 확인 | `/body-compositions`, `/body-compositions/upload`, `/body-compositions/confirm` |
| 대시보드 (홈) | `/` (`/dashboard`도 같은 화면) |
| 커뮤니티 목록, 작성, 상세, 수정 | `/community`, `/community/new`, `/community/:id`, `/community/:id/edit` |

대체 운동은 따로 화면이 없고 운동 수행 화면에서 창으로 엽니다.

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
| DELETE | `/api/body-compositions/{id}/` | 본인 체성분 기록 삭제 |
| GET | `/api/exercises/{id}/alternatives/` | 대체 운동 후보 5개 (`reason`, `pain_area`, `workout_day_id`) |
| POST | `/api/workout-days/{id}/replace/` | 운동 교체 |
| GET | `/api/dashboard/summary/` | 대시보드 숫자 (`period=7d`, `30d`, `90d`) |
| GET | `/api/dashboard/calendar/` | 운동 달력 한 달 (`month=2026-12`, 없으면 이번 달) |
| GET, POST | `/api/community/posts/` | 후기 목록(20개씩, `mine=true`면 내 후기), 작성 |
| GET, PATCH, DELETE | `/api/community/posts/{id}/` | 후기 상세, 수정, 삭제 |
| PUT, DELETE | `/api/community/posts/{id}/like/` | 좋아요, 취소 |
| GET, POST | `/api/community/posts/{id}/comments/` | 댓글 목록, 작성 |
| PATCH, DELETE | `/api/community/comments/{id}/` | 댓글 수정, 삭제 |

출석은 따로 API가 없습니다. 운동 완료(`/api/sessions/{id}/complete/`) 응답에 출석 결과와 연속 운동 횟수가 들어 있습니다.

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
    User ||--o{ Attendance : "출석"
    WorkoutDay |o--o{ Attendance : "지킨 계획"
    User ||--o{ ReplacementHistory : "교체"
    WorkoutDay |o--o{ ReplacementHistory : "교체한 날"
    Exercise ||--o{ ReplacementHistory : "뺀 운동, 넣은 운동"
    User ||--o{ CommunityPost : "후기"
    WorkoutSession |o--o| CommunityPost : "공유"
    User ||--o{ PostLike : "좋아요"
    CommunityPost ||--o{ PostLike : "받은 좋아요"
    User ||--o{ Comment : "댓글"
    CommunityPost ||--o{ Comment : "달린 댓글"
```

`WorkoutDay`와 `Exercise`는 `PlannedExercise`로, `User`와 `Exercise`는 `ExercisePreference`로, `User`와 `CommunityPost`는 `PostLike`(좋아요)와 `Comment`(댓글)로 연결되는 M:N 관계입니다.

- `Attendance`는 사용자와 날짜로 unique라서 하루에 한 번만 기록됩니다.
- `CommunityPost`와 `WorkoutSession`은 1:1이라 운동 하나에 후기 하나입니다. 운동 기록이 지워져도 후기는 남도록 `SET_NULL`로 연결하고, 내용은 `routine_snapshot`에 복사해 둡니다.
- `ReplacementHistory`는 운동 두 개(뺀 운동, 넣은 운동)를 가리킵니다. `PlannedExercise.replaced_from`에는 처음 계획한 운동이 남습니다.

## 협업 방식

사용자 흐름을 기준으로 기능을 나누고, 각자 맡은 기능의 Django API와 Vue 화면을 함께 만들었습니다.

```text
FitLoop/backend/    Django  김유민: accounts, profiles, exercises, community, attendance, replacements, dashboard
                            최성민: ai, workouts, bodymetrics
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
| `feature/demo-readme`, `feature/readme-detail`, `feature/readme`, `feature/presentation-docs` | 데모 데이터, README |
| `feature/community`, `feature/community-should`, `feature/community-fixes` | 커뮤니티, 댓글 수정·목록 나누기, 화면 수정 |
| `feature/attendance`, `feature/attendance-demo` | 출석·연속 운동, 데모 출석 기록 |
| `feature/replacements` | 대체 운동 |
| `feature/dashboard` | 대시보드 |
| `feature/pain-intensity` | 통증이 있던 주에는 다음 주 강도를 올리지 않음 |
| `feature/docs-troubleshooting` | 트러블슈팅 기록 |
| `fix/scenario-feedback` | 무릎 통증 대체 운동, 로그인·회원가입 화면 |

**커밋:** `타입: 한글 요약` 형식으로, 기능 하나가 동작하는 단위로 남깁니다. 타입은 `feat`, `fix`, `docs`, `refactor`, `test`, `chore`, `style`을 씁니다.

**처음 정한 원칙을 지켰는지 점검** (2026-12-21 기준)

| 원칙 | 결과 |
| --- | --- |
| 커밋은 `타입: 한글 요약` | 규칙을 정한 뒤의 커밋은 모두 지킴. 저장소를 만들 때의 커밋 2개만 형식이 다름 |
| 기능은 `feature/*`에서 만들고 `develop`에 병합 | 지킴. 이름이 다른 브랜치는 `feat/login`과 `fix/scenario-feedback` 둘임. 머지 요청 없이 직접 병합한 적도 여러 번 있어, 병합하기 전에 원격의 변경을 받고 테스트를 모두 돌림 |
| `master`에는 마감 때 한 번만 병합 | 한 번 어김. 머지 요청의 대상을 확인하지 않아 `master`로 합쳐졌고, 되돌리지 않고 `develop`을 같은 내용으로 맞춤 |
| 공통 파일을 바꾸면 바로 공유 | 공유 문서를 만든 뒤로는 바꾼 파일을 작업 기록에 모두 적음 |
| 비밀 값은 커밋하지 않음 | 지킴. `.env`와 DB 파일은 `.gitignore`로 제외 |

**일정:** 12/11에 세운 계획입니다. 주말은 밀린 작업용으로 비웠습니다.

```mermaid
gantt
    dateFormat YYYY-MM-DD
    axisFormat %m/%d
    excludes weekends

    section 공동
    범위, ERD, API 약속, Git 규칙 :2026-12-11, 1d
    전체 통합                    :2026-12-18, 1d
    테스트, 버그 수정, README     :2026-12-22, 1d
    발표 준비                    :2026-12-23, 1d
    최종 발표                    :2026-12-24, 1d

    section 최성민
    GMS 연결                     :2026-12-11, 1d
    AI 4주 루틴                  :2026-12-14, 1d
    플랜, 오늘의 운동 화면        :2026-12-15, 1d
    운동 기록과 완료              :2026-12-16, 1d
    인바디 분석                   :2026-12-17, 1d
    다음 주 조정                  :2026-12-21, 1d

    section 김유민
    초기 세팅, JWT               :2026-12-11, 1d
    운동 데이터, 프로필           :2026-12-14, 1d
    커뮤니티                     :2026-12-15, 1d
    대체 운동, 출석               :2026-12-16, 1d
    대시보드                     :2026-12-17, 1d
    댓글 수정, 페이지 나누기       :2026-12-21, 1d
```

자세한 규칙은 [docs/CONVENTIONS.md](docs/CONVENTIONS.md), 진행 상황과 서로에게 한 요청은 [docs/TEAM_LOG.md](docs/TEAM_LOG.md)에 있습니다.

## 배운 점

| 배운 점 | 계기 |
| --- | --- |
| AI의 답은 검사하고 쓴다. 숫자로 계산할 수 있는 것은 코드가 정하고, AI에는 고르고 구성하는 일만 맡긴다 | AI가 운동량을 늘렸다고 설명했지만 실제 계획은 39세트에서 35세트로 줄어 있었음 |
| 되돌리기 전에 결과부터 시험한다 | `master`로 잘못 합쳐진 내용을 revert하면 마감 때 파일 대부분이 돌아오지 않는다는 것을 시험으로 확인함 |
| "테스트 통과"와 "내 PC에서 실행됨"은 다르다 | 테스트는 모두 통과했지만 로컬 DB에는 새 테이블이 없었음 |
| PC마다 바뀌는 번호 대신 고유 이름으로 연결한다 | 운동 번호가 서로 달라 번호로는 한글 이름을 붙일 수 없었음 |
| 불러오기 실패와 "없음"을 구분한다 | 프로필 화면이 기존 값을 불러오지 않아, 다시 저장하면 기본값으로 바뀌었음 |
| 명세대로 만들어도 실제 사용자 일정으로 돌려 본다 | 연속 운동을 달력 날짜로 세니, 주 3일 계획을 모두 지켜도 계속 1일이었음 |
| 누가 어디에 쓰는지 정해 두면 충돌이 줄어든다 | 공유 문서를 두 사람이 동시에 고쳐 충돌이 났음 |

AI 기능은 프롬프트에 규칙을 적는 것만으로는 부족했습니다. 후보를 먼저 거르고, 답을 검사하고, 실패했을 때의 동작까지 정해야 했습니다. 문제마다 원인과 해결 과정은 [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md)에 있습니다.

<!-- 최성민, 김유민: 느낀 점을 한두 문장씩 직접 적는다 -->

## 데이터 출처

- 운동 정보와 사진: [free-exercise-db](https://github.com/yuhonas/free-exercise-db). Unlicense(퍼블릭 도메인)라서 출처 표시 의무 없이 쓸 수 있습니다. 2026-12-21에 받은 데이터는 운동 897개, 사진 1,746장입니다.

FitLoop의 운동 추천은 일반적인 정보 제공을 위한 것이며 의료적 진단이나 처방을 대체하지 않습니다. 통증, 어지럼증 또는 이상 증상이 있으면 즉시 운동을 중단하고 의료 전문가와 상담하세요.
