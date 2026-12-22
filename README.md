# 🔁 FitLoop

> **AI가 짜 주고, 내 기록으로 다시 맞춰 주는 4주 운동 루틴**
>
> 목표와 몸 상태를 입력하면 AI가 4주 루틴을 만들어 줘요.
> 운동하면서 남긴 무게, 횟수, 만족도, 통증을 보고 다음 주 루틴을 다시 고쳐 줘요.

SSAFY 1학기 관통 프로젝트 | 2026.12.11 ~ 12.24 | 최성민 · 김유민

![Python 3.11](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![Django 5.2](https://img.shields.io/badge/Django-5.2-092E20?logo=django&logoColor=white)
![Vue.js 3](https://img.shields.io/badge/Vue.js-3-4FC08D?logo=vuedotjs&logoColor=white)
![Vite 8](https://img.shields.io/badge/Vite-8-646CFF?logo=vite&logoColor=white)
![SQLite 3](https://img.shields.io/badge/SQLite-3-003B57?logo=sqlite&logoColor=white)
![SSAFY GMS gpt-5.4-mini](https://img.shields.io/badge/SSAFY%20GMS-gpt--5.4--mini-F97316)

## 📌 목차

1. [FitLoop은 이런 걸 할 수 있어요](#-fitloop은-이런-걸-할-수-있어요)
2. [주요 기능](#-주요-기능)
3. [기술 스택](#-기술-스택)
4. [시작하기](#-시작하기)
5. [데모 계정으로 둘러보기](#-데모-계정으로-둘러보기)
6. [AI는 이렇게 썼어요](#-ai는-이렇게-썼어요)
7. [기능별 구현](#-기능별-구현)
8. [트러블슈팅](#-트러블슈팅)
9. [화면과 API](#-화면과-api)
10. [데이터 모델](#-데이터-모델)
11. [저희는 이렇게 협업했어요](#-저희는-이렇게-협업했어요)
12. [배우고 느낀 점](#-배우고-느낀-점)
13. [데이터 출처](#-데이터-출처)

## ✨ FitLoop은 이런 걸 할 수 있어요

### 🤖 내 몸에 맞는 4주 루틴을 AI가 짜 줘요

목표, 운동 수준, 운동할 요일, 아픈 부위를 보고 4주치 루틴을 만들어요. (AI 응답 7~14초)

![새 플랜 만들기를 누르면 AI가 4주 루틴을 만들고 주차별 운동이 나오는 과정](docs/images/routine.gif)

### 📝 운동을 기록하면 다음 주 루틴이 바뀌어요

이번 주에 힘들었던 운동, 아팠던 운동을 보고 다음 주 계획을 고쳐요. (AI 응답 약 3초)

![세트와 만족도, 무릎 통증을 기록하고 운동을 마친 뒤 AI가 레그프레스를 다른 운동으로 바꾸는 과정](docs/images/record_adjust.gif)

### 📷 인바디 결과지 사진만 올리면 수치를 읽어 줘요

체중, 골격근량, 체지방률부터 부위별 근육까지 읽고, 확인한 값만 저장해요. (AI 응답 약 2초)

![인바디 이미지를 올리면 AI가 수치를 읽고, 확인 후 저장하면 이전 기록과 비교되는 과정](docs/images/inbody.gif)

### 💬 끝낸 운동을 후기로 나눠요

완료한 운동 기록을 그대로 후기로 올리고, 다른 사람의 루틴에 좋아요와 댓글을 남길 수 있어요.

![운동 완료 화면에서 후기를 써서 게시하고, 다른 계정으로 좋아요와 댓글을 남기는 과정](docs/images/community.gif)

### 🔄 아프거나 기구가 없으면 바로 다른 운동으로 바꿔요

AI를 기다리지 않고, 비슷한 운동 5개를 바로 추천해요.

![대체 운동 창에서 이유를 통증, 부위를 허리로 고르고 바벨 스쿼트를 덤벨 스쿼트로 바꾸는 과정](docs/images/replace.gif)

### 📊 내 운동 기록을 한눈에 봐요

연속 운동, 완료율, 볼륨, 예상 1RM, 체성분 변화를 대시보드 한 곳에서 확인해요.

![대시보드에서 기간을 7일, 90일, 30일로 바꾸고 볼륨 차트를 표로 펼쳐 보는 과정](docs/images/dashboard.gif)

<details>
<summary>📸 화면 캡처로 자세히 보기</summary>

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

## 🧩 주요 기능

| 기능 | 내용 | 담당 |
| --- | --- | --- |
| 회원·프로필 | JWT 로그인, 신체 정보·목표·일정, 희망 운동 요일, 집중·통증 부위 복수 선택, 인바디 기록으로 키·체중 갱신, 면책 동의 | 김유민 |
| 운동 정보 | 운동 897개와 자세 사진, 이름 검색, 부위·기구 필터, 주동근·보조근 상세, 한글 이름 121개 | 김유민 |
| **AI 루틴 추천** | 프로필에 맞춘 4주 루틴 생성 | 최성민 |
| 운동 기록 | 세트별 중량·횟수, 만족도, 체감 강도(RPE), 통증 기록 | 최성민 |
| **AI 다음 주 조정** | 이번 주 기록을 반영한 다음 주 루틴 수정 | 최성민 |
| **AI 인바디 분석** | 인바디 이미지에서 체성분, 인바디 점수, 부위별 근육 추출 | 최성민 |
| 체성분 기록 | 이전 측정 대비 증감, 항목별 변화 그래프, 부위별 근육 그래프, 기록 삭제 | 김유민 |
| 대체 운동 | 기구가 없을 때, 아플 때, 다른 운동이 하고 싶을 때 비슷한 운동 5개 추천 | 김유민 |
| 출석 | 운동을 마치면 자동 출석, 계획한 날 기준 연속 운동 | 김유민 |
| 커뮤니티 | 운동 후기 공유, 연속 운동 배지, 좋아요, 댓글 작성·수정, 20개씩 보기 | 김유민 |
| 대시보드 | 오늘의 운동, 연속 운동, 운동 달력, 완료율, 볼륨, 예상 1RM, 부위별 볼륨, 체성분 차트 | 김유민 |

## 🛠 기술 스택

| 분야 | 기술 |
| --- | --- |
| Backend | Django 5.2, Django REST Framework, Simple JWT, SQLite |
| Frontend | Vue 3, Vite, Pinia, Vue Router, Axios, Chart.js |
| AI | SSAFY GMS (`gpt-5.4-mini`, 텍스트·이미지) |

## 🚀 시작하기

Python 3.11, Node.js 22.12 이상이 필요해요. 아래 명령은 Git Bash 기준이고, 저장소 루트에서 시작해요.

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

`.env`에는 두 값만 채우면 돼요. 이 파일은 git에 올라가지 않아요.

| 이름 | 값 |
| --- | --- |
| `DJANGO_SECRET_KEY` | 임의의 긴 문자열 (만드는 명령은 `.env.example`에 있어요) |
| `GMS_API_KEY` | SSAFY GMS에서 발급한 키 (없어도 서버는 켜지지만 AI 기능은 쓸 수 없어요) |

### 2. 프론트엔드

새 터미널을 열고 저장소 루트에서 실행해요.

```bash
cd FitLoop/frontend
cp .env.example .env
npm ci
npm run dev                         # http://localhost:5173
```

### 3. 테스트

`FitLoop/backend`에서 실행해요.

```bash
python manage.py test               # AI를 호출하지 않아서 네트워크 없이 돌아가요
python -m ai.smoke_test             # 실제 GMS 연결 확인 (크레딧 사용)
```

## 🎬 데모 계정으로 둘러보기

운동 데이터를 가져온 뒤 아래 명령을 실행하면 계정 두 개와 2주치 운동·체성분 기록이 생겨요. 날짜가 실행한 날 기준이라 "오늘의 운동"은 **실행한 날에만** 보여요. 시연하는 날 아침에 `--reset`으로 다시 만들어 주세요. AI는 호출하지 않아요.

```bash
python manage.py seed_demo --password "원하는 비밀번호"
python manage.py seed_demo --password "원하는 비밀번호" --reset   # 지우고 다시 만들기
```

| 아이디 | 설정 |
| --- | --- |
| `demo_minsu` | 근육 증가 목표, 무릎 통증. 완료한 운동 5회(하루 빠짐), 체성분 4건 |
| `demo_jisu` | 체력 향상 목표. 완료한 운동 6회, 체성분 2건 |

**이 순서로 둘러보면 좋아요** (`demo_minsu`로 로그인)

1. **플랜** — 3주차가 먼저 열려요. 2주차에 빠진 날은 "미완료"로 보여요.
2. **오늘의 운동** — 자세 사진을 보고 운동을 시작해요.
3. **대체 운동** — 바벨 스쿼트의 "대체 운동"에서 "기구가 없어요"를 고르면 바벨 없는 스쿼트 5개가 나와요. "통증이 있어요 → 무릎"을 고르면 스쿼트 대신 엉덩이·햄스트링 운동이 나오고, 통증이 계속되면 멈추라는 안내도 함께 보여요.
4. **기록** — 종목마다 중량, 횟수, 만족도, RPE를 저장하고 운동을 마쳐요. 필수 종목을 다 하면 자동으로 출석하고 연속 운동 횟수가 올라가요.
5. **후기** — 완료 화면에서 "후기 쓰기"로 게시해요. `demo_jisu`로 다시 로그인하면 좋아요와 댓글을 남길 수 있어요.
6. **다음 주 조정** — `demo_minsu`로 돌아와 플랜 화면에서 "4주차 조정하기"를 누르면 바뀐 계획과 이유가 나와요.
7. **인바디** — [예시 이미지](docs/demo/inbody_sample.png)를 올리면 체성분, 인바디 점수, 부위별 근육을 읽어요. 저장하면 체성분 기록 화면에서 변화 그래프와 부위별 근육 그래프(이전 기록은 점선)를 볼 수 있어요. 예시 이미지는 오른다리가 표준에서 표준이상으로 바뀌어요. 직접 만든 이미지라 실제 측정 결과는 아니에요.
8. **대시보드** — 홈(`/`)에서 방금 한 운동과 체성분이 바로 반영된 걸 볼 수 있어요. 달력에서 날짜를 누르면 그날 운동과 볼륨이 나오고, "기록 분석" 옆 버튼으로 7일·30일·90일을 바꿔 봐요.
9. **새 루틴** — 플랜 화면의 "새로 만들기"로 AI가 루틴을 다시 짜요. 새 플랜을 만들면 대시보드 완료율이 처음엔 "-"로 바뀌니 마지막에 해 주세요.

## 🧠 AI는 이렇게 썼어요

AI 호출은 모두 Django 서버의 [ai/client.py](FitLoop/backend/ai/client.py) 한 곳에서 하고, 프롬프트는 [ai/prompts.py](FitLoop/backend/ai/prompts.py)에 모았습니다. Vue에서는 AI를 직접 부르지 않습니다.

| 기능 | AI에 보내는 것 | AI가 돌려주는 것 | 코드 |
| --- | --- | --- | --- |
| 4주 루틴 추천 | 프로필, 조건에 맞게 거른 후보 운동 | 주차·날짜별 운동, 세트, 횟수 | [services.py](FitLoop/backend/workouts/services.py) |
| 다음 주 조정 | 완료율, 평균 RPE, 통증, 선호 운동 요약 | 고친 다음 주 계획과 이유 | [adjustments.py](FitLoop/backend/workouts/adjustments.py) |
| 인바디 분석 | 인바디 이미지 | 체성분 6개 항목, 인바디 점수, 부위별 근육량과 등급 | [bodymetrics/services.py](FitLoop/backend/bodymetrics/services.py) |

### AI에게 전부 맡기지 않았습니다

운동 897개를 통째로 AI에 넘기지 않습니다. Django가 운동 수준, 장소, 통증 부위로 후보를 먼저 거르고, AI는 그 안에서만 루틴을 짭니다. 무릎이 아픈 초급자(`demo_minsu`)라면 897개 중 69개만 보냅니다. 후보 안에서만 고르게 하니 DB에 없는 운동이 나올 틈이 없고, AI에 보내는 양도 줄었습니다.

### AI의 답은 검사하고 저장합니다

1. JSON 구조, 후보에 있는 운동인지, 날짜 중복, 세트 수를 검사합니다.
2. 틀린 곳이 있으면 무엇이 틀렸는지 알려 주고 한 번만 다시 요청합니다.
3. 그래도 틀리면 저장하지 않습니다. 루틴 생성은 "다시 시도" 버튼을 보여 주고, 다음 주 조정은 정해 둔 규칙으로 대신 계산합니다.
4. 인바디 수치는 사용자가 확인하고 고친 값만 저장합니다. 결과지에서 못 읽은 값은 짐작하지 않고 비워 둡니다.

### 개인정보는 보내지 않습니다

아이디와 닉네임은 AI에 보내지 않습니다. 인바디 이미지는 분석이 끝나면 성공하든 실패하든 서버에서 바로 지웁니다.

## 🔧 기능별 구현

### AI 4주 루틴 추천 · 최성민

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

- **후보 고르기** — 운동 수준과 장소에 맞는 기구만 남기고, 통증 부위에 부담 주는 동작을 뺍니다. 무릎이 아프면 점프와 런지가, 허리가 아프면 데드리프트가 빠집니다. 근육마다 5개씩, 집중 부위는 9개까지 고릅니다. ([selectors.py](FitLoop/backend/workouts/selectors.py))
- **운동 날짜** — 날짜는 AI가 아니라 Django가 정합니다. 희망 요일(예: 월·수·금)을 고르면 그 요일에, 고르지 않으면 쉬는 날이 고르게 들어가도록 나눕니다. AI는 정해진 날짜에 운동만 채웁니다.
- **저장** — 검증을 통과한 루틴만 transaction 하나로 저장합니다. 새 플랜을 만들어도 기존 플랜은 지우지 않고 보관합니다.

### 운동 기록 · 최성민

- 세트별 중량·횟수·완료 여부, 종목별 만족도(0~5), RPE(1~10), 통증을 기록합니다. 중간에 나갔다 와도 이어서 할 수 있습니다.
- 통증에 체크하면 부위를 고르게 하고, 운동을 멈추라는 안내를 띄웁니다.
- 만족도는 `ExercisePreference`에 평균으로 쌓여 다음 주 조정에 쓰입니다. 기록을 고쳐도 두 번 더해지지 않도록 매번 전체 기록으로 다시 계산합니다.
- 끝낸 운동은 수정할 수 없고, 플랜 화면에서 다시 볼 수 있습니다. 아직 오지 않은 날의 운동은 미리 시작할 수 없습니다.

### AI 다음 주 조정 · 최성민

강도를 올릴지 내릴지는 Django가 정하고, AI는 그 범위 안에서 운동 구성만 바꿉니다.

| 이번 주 결과 | 다음 주 |
| --- | --- |
| 완료율 60% 미만 또는 평균 RPE 9 이상 | 세트 수 줄이기 |
| 완료율 80% 이상, 평균 RPE 5 이하, 통증 없음 | 중량 2.5% 올리기 (0.5kg 단위), 세트 수 유지 |
| 그 외 | 비슷하게 유지 |

- 통증을 기록한 주에는 운동이 쉬웠어도 중량을 올리지 않습니다.
- 통증이 있었던 운동과 평균 만족도가 1점 미만인 운동은 다른 운동으로 바꿉니다.
- 완료율과 RPE가 들어간 설명은 Django가 쓰고, AI는 운동을 어떻게 바꿨는지 한 문장만 씁니다.
- AI가 실패하면 기존 계획을 복사해 같은 규칙으로 세트와 운동을 바꿉니다. AI 서버가 멈춰도 조정은 됩니다.

### AI 인바디 분석 · 최성민

1. jpg·png·webp인지, 10MB 이하인지, 실제로 열리는 이미지인지 검사합니다.
2. 사진을 다시 저장하면서 촬영 위치 같은 메타데이터를 지웁니다.
3. AI가 측정일, 키, 체중, 골격근량, 체지방량, 체지방률, BMI, 인바디 점수, 부위별 근육(몸통·양팔·양다리의 근육량과 표준이하·표준·표준이상)을 읽습니다. 결과지에 숫자로 적힌 값만 옮기고, 부위별 근육량이 막대나 등급으로만 나오면 근육량은 비우고 등급만 가져옵니다.
4. 값이 일반적인 범위를 벗어나거나 체중·체지방량·체지방률이 서로 맞지 않으면 확인하라는 안내를 붙입니다. "표준 이하", "Over"처럼 적힌 등급도 같은 값으로 맞춥니다.
5. 사용자가 확인한 값만 저장합니다. 이미지 없이 직접 입력해도 됩니다. 가장 최근 측정을 저장하면 프로필의 체중과 키도 그 값으로 바뀝니다.

### 체성분 기록 화면 · 김유민

인바디 앱처럼 지난 측정과 비교해 무엇이 얼마나 바뀌었는지 한눈에 보이게 만들었습니다. ([BodyCompositionListView.vue](FitLoop/frontend/src/views/BodyCompositionListView.vue))

- **변화 카드** — 인바디 점수, 체중, 골격근량, 체지방량, 체지방률, BMI의 최근 값과 ▲▼ 변화. 점수·골격근량은 오르면, 체지방은 내리면 초록입니다. 체중과 BMI는 목표마다 좋고 나쁨이 달라 회색으로 둡니다.
- **변화 그래프** — 카드를 누르면 그 항목의 선 그래프가 나옵니다. 기록이 8개를 넘으면 글자가 겹치지 않게 처음, 끝, 최댓값, 최솟값에만 값을 적고, 제목 옆에는 처음 기록 대비 변화를 카드와 같은 색으로 보여 줍니다.
- **부위별 근육 그래프** — 사람 모양 위에 몸통·양팔·양다리 오각형을 그립니다. 안쪽부터 표준이하, 표준, 표준이상이고 이전 기록은 점선으로 겹칩니다. 옆 표에서 등급, 근육량, 이전 대비 변화를 숫자로 볼 수 있습니다. ([SegmentRadar.vue](FitLoop/frontend/src/components/body/SegmentRadar.vue))
- **삭제** — 본인 기록만 지울 수 있고, 다른 사람의 기록은 찾을 수 없다고 응답합니다(404).

![사람 모양 위에 부위별 근육 등급을 오각형으로 그리고 이전 기록을 점선으로 겹친 그래프](docs/images/inbody_segments.png)

### 대체 운동 · 김유민

운동 도중에 바꾸는 기능이라 AI를 부르지 않고 Django가 점수로 바로 고릅니다. 기다릴 필요가 없고, 같은 조건이면 늘 같은 결과가 나옵니다. ([replacements/services.py](FitLoop/backend/replacements/services.py))

- **이유** — 기구가 없음, 통증, 다른 운동이 하고 싶음 중에서 고릅니다.
- **후보** — 주동근이 하나라도 겹치는 운동만 봅니다. 운동 수준과 장소(헬스장·집)에 맞는 기구만 쓰고, "기구가 없음"이면 같은 기구를 쓰는 운동도 뺍니다. 통증 부위는 AI 루틴과 같은 규칙으로 거릅니다.
- **통증으로 바꿀 때** — 그 부위에 부담을 주는 근육이 주동근인 운동은 쉬운 운동이라도 뺍니다. 무릎이 아파서 스쿼트를 바꾸면 대퇴사두 운동은 모두 빠지고, 스쿼트가 함께 쓰던 엉덩이·햄스트링 운동(스티프 레그 데드리프트, 레그 컬 등)이 나옵니다.
- **점수** — 아래 점수가 높은 5개를 보여 줍니다. 같으면 자주 쓰는 운동, 사진이 있는 운동이 먼저입니다.

| 기준 | 점수 |
| --- | --- |
| 주동근이 겹침 | 겹치는 근육마다 5 |
| 보조근이 겹침 | 겹치는 근육마다 2 |
| 같은 종류(근력, 파워리프팅 등) | 2 |
| 같은 동작 방식(복합·단일 관절) | 1 |
| 내 선호 | 평균 만족도 3점 기준 -3 ~ +2, 자주 바꿔서 뺀 운동은 최대 -2 |

- **교체** — 계획 종목의 순서는 그대로 두고 운동만 바꿉니다. 처음 계획한 운동은 `replaced_from`에 남겨 두어, 여러 번 바꿔도 원래 운동을 기억합니다. 이미 끝낸 날, 지금과 같은 운동, 그날 계획에 이미 있는 운동으로는 바꿀 수 없습니다.
- **기록** — 바꾼 이유와 통증 부위는 `ReplacementHistory`에 남깁니다. 자주 뺀 운동은 다음 추천에서 점수가 낮아집니다.

### 출석·연속 운동 · 김유민

- **출석** — 그날 필수 종목을 모두 1세트 이상 하고 운동을 마치면 자동으로 출석합니다. 따로 누를 버튼은 없고, 하루에 한 번만 기록됩니다. ([attendance/services.py](FitLoop/backend/attendance/services.py))
- **연속 운동** — 달력 날짜가 아니라 플랜에서 운동하기로 한 날을 셉니다. 달력으로 세면 월·수·금에 운동하는 사람은 계획을 다 지켜도 늘 "1일 연속"이라서 바꿨습니다.
  - 쉬는 날은 건너뛰고, 운동하기로 한 날을 빠뜨렸을 때만 끊깁니다.
  - 오늘 운동을 아직 안 했으면 끊지 않습니다.
  - 계획한 날의 운동을 다음 날 해도 그날 지킨 것으로 칩니다.
  - 새 플랜을 만들면 보관된 이전 플랜의 남은 날은 세지 않습니다.

### 커뮤니티 · 김유민

- **후기** — 본인이 끝낸 운동만, 운동 하나에 후기 하나씩 올릴 수 있습니다. 게시하는 순간의 기록을 `routine_snapshot`(JSON)으로 복사해 두어서, 나중에 기록이 지워져도 후기는 그대로입니다.
- **공개 범위** — 종목, 완료 세트 수, 총 볼륨은 항상 보이고, 세트별 중량과 횟수는 작성자가 고를 때만 보입니다. 플랭크 같은 버티는 운동은 "45초"처럼 시간으로 보여 줍니다.
- **좋아요** — 한 사람이 한 게시물에 한 번만 누를 수 있게 DB 제약을 걸었습니다.
- **댓글** — 500자까지 쓸 수 있고, 작성자만 수정·삭제합니다. 고친 댓글에는 "수정됨"이 붙습니다.
- **목록** — 최신순 20개씩, "더 보기"로 이어 봅니다. 그사이 새 글이 올라와도 같은 글이 두 번 나오지 않습니다. "전체"와 "내 후기" 탭이 있습니다.
- **연속 배지** — 작성자 이름 옆에 "🔥 N회 연속"이 붙습니다.

### 대시보드 · 김유민

`GET /api/dashboard/summary/` 한 번으로 화면의 숫자를 모두 받고, 운동 달력은 `GET /api/dashboard/calendar/`로 한 달씩 받습니다. 볼륨은 완료한 세트만 셉니다. ([dashboard/services.py](FitLoop/backend/dashboard/services.py))

| 항목 | 계산 방법 |
| --- | --- |
| 오늘의 운동 | 오늘 할 운동, 쉬는 날, 플랜 없음을 나눠서 보여 줌 |
| 연속 운동 | 출석 규칙 그대로. 지금 기록과 최고 기록 |
| 완료율 | 기간 안의 운동일 중 필수 종목을 끝낸 비율 (오늘 아직 안 한 운동은 제외) |
| 볼륨 | 세트마다 중량 × 횟수를 더해 날짜별 막대로 |
| 예상 1RM | Epley 공식 `중량 × (1 + 횟수 / 30)`. 기록이 많은 3종목, 버티는 운동 제외 |
| 부위별 볼륨 | 세트 볼륨을 주동근 수로 나눠 근육마다 더함 |
| 체성분 | 체중, 골격근량, 체지방률과 이전 측정 대비 증감 |
| 운동 달력 | 날짜마다 수행(그날 끝낸 운동이 있음), 다른 날 수행(계획을 다른 날 함), 예정(오늘이거나 앞으로), 안 함(지난 계획을 안 함) 중 하나 |

- 단위가 다른 체성분은 한 차트에 겹치지 않고 작은 차트 3개로 나눴습니다.
- 차트마다 "표로 보기"가 있어서, 색을 구분하기 어려워도 숫자로 확인할 수 있습니다.
- 막대가 많으면 볼륨 차트는 옆으로, 부위별 차트는 위아래로 밀어서 봅니다.

### 테스트

AI 응답을 가짜로 바꿔서 돌리기 때문에 네트워크와 GMS 키 없이도 실행됩니다. AI가 없는 운동을 고르거나, 날짜를 틀리거나, 응답하지 않는 경우와 남의 기록에 접근하는 경우까지 확인합니다. **총 207개**

| 앱 | 개수 | 확인하는 것 |
| --- | --- | --- |
| `ai` | 22 | GMS 요청 형식, 시간 초과와 재시도, 잘못된 JSON, 오류 메시지에 키가 남지 않는지 |
| `workouts` | 69 | 후보 고르기, 루틴 검증과 저장, 희망 요일, 미래 날짜 운동 막기, 운동 기록, 다음 주 조정, 데모 데이터 |
| `bodymetrics` | 18 | 이미지 검사, 실패해도 임시 이미지 삭제, 이상한 값 처리, 인바디 점수·부위별 근육, 결과지에 없는 값 비우기, 프로필 키·체중 갱신, 본인 기록만 삭제 |
| `community` | 32 | 본인이 끝낸 운동만 공유, 좋아요 중복, 작성자만 수정·삭제, 20개씩 나누기, 댓글 수정, 연속 배지 |
| `replacements` | 15 | 주동근·기구·통증 조건, 무릎 통증이면 엉덩이·햄스트링 운동, 선호 점수, 원래 운동 기억, 완료한 날·중복 운동 거절 |
| `attendance` | 12 | 필수 종목을 다 해야 출석, 하루 한 번, 쉬는 날 건너뛰기, 다음 날 운동, 새 플랜 |
| `dashboard` | 12 | 기간별 합계, 예상 1RM, 버티는 운동 제외, 남의 기록 제외, 달력 날짜별 상태, 월 형식 검사 |
| `accounts`, `profiles`, `exercises` | 27 | 가입·로그인, 프로필 검증, 희망 요일, 최근 인바디 값, 운동 데이터, 한글 이름 |

## 🔥 트러블슈팅

### AI가 "운동량을 늘렸다"고 했는데, 실제로는 줄어 있었습니다

처음에는 다음 주 세트 수와 그 이유를 모두 AI가 정했습니다. 그런데 "운동량을 늘렸다"는 설명과 달리 실제 계획은 39세트에서 35세트로 줄어 있었습니다. 숫자로 계산할 수 있는 건 코드가 정해야 한다고 판단해, 세트 범위와 강도 설명은 Django가 정하고 AI는 운동 구성만 바꾸도록 나눴습니다.

### 무릎이 아파서 스쿼트를 바꾸는데, 또 스쿼트가 추천됐습니다

루틴 추천용 통증 규칙은 무릎이 아파도 쉬운 대퇴사두 운동을 남겨 둡니다. 루틴을 짤 때는 괜찮지만, 이미 아파서 바꾸는 순간에는 맞지 않았습니다. 통증으로 바꿀 때만 그 근육 운동을 모두 빼고, 원래 운동의 보조근(엉덩이·햄스트링) 운동으로 채우도록 규칙을 따로 만들었습니다.

### 계획을 다 지켰는데 늘 "1일 연속"이었습니다

명세대로 달력 날짜가 이어져야 연속으로 셌더니, 월·수·금에 운동하는 데모 계정은 계획을 다 지켜도 계속 1일이었습니다. 플랜에서 운동하기로 한 날만 세고 쉬는 날은 건너뛰도록 바꿨습니다.

### 잘못 합친 머지 요청, 되돌리지 않기로 했습니다

GitLab이 대상 브랜치를 기본값(`master`)으로 잡아 머지 요청 하나가 `master`로 들어갔습니다. 바로 revert하려다 먼저 시험해 보니, revert한 뒤 마감 때 `develop`을 합치면 파일 227개 중 54개만 남았습니다. 되돌리지 않고 `develop`을 같은 내용으로 맞춘 뒤, 머지 요청 대상을 꼭 확인하는 규칙을 추가했습니다.

<details>
<summary>그 밖에 해결한 문제</summary>

| 문제 | 원인 | 해결 |
| --- | --- | --- |
| 개발 중 AI 호출이 404로 실패 | 쓰던 모델 `gpt-5-mini` 서비스 종료 | 모델 이름을 `.env`에서 읽게 해 두어서 두 줄만 `gpt-5.4-mini`로 교체 |
| 다음 주 조정의 첫 응답이 자주 검증에 걸림 | 통증 때문에 빠져야 할 운동을 AI가 그대로 둠 | 빼야 할 운동을 프롬프트에 따로 적어 보냄. 응답 시간 7초 → 3.5초 |
| 플랭크 목표가 초가 아니라 횟수로 나옴 | 버티는 운동도 횟수로 처리 | `force`가 `static`이면 초로 표시하고 AI에도 초로 적게 함 |
| 운동을 바꿔도 이전 기록이 "기록 완료"로 보임 | 계획 번호만으로 기록을 찾음 | 운동 번호까지 같을 때만 그 운동의 기록으로 봄 |
| 테스트는 통과했는데 로컬 DB에 새 테이블이 없음 | 테스트는 새 DB에서 돌아서 빠진 마이그레이션을 못 잡음 | pull한 뒤 `migrate`를 공유 문서의 요청으로 남김 |
| 운동 이름이 전부 영어 | 데이터셋에 한글 이름이 없고, 운동 번호는 PC마다 다름 | 고유 이름(`external_id`) 기준으로 121개에 한글 이름을 붙이고 `migrate`로 반영 |
| 프로필을 다시 저장하면 기본값으로 덮어써짐 | 화면이 저장된 프로필을 불러오지 않음 | 기존 값을 채우고, 불러오기에 실패하면 저장을 막음 |
| 후기에서 플랭크가 "0kg × 45" | 버티는 운동도 "중량 × 횟수"로 표시 | `is_hold`를 넣어 "45초"로 표시 |
| 쉬는 날과 플랜이 없는 사용자가 똑같이 보임 | 두 경우 모두 빈 값을 줌 | 현재 플랜을 함께 조회해 "쉬는 날"과 "플랜 만들기 안내"를 나눔 |
| 대시보드 막대 차트의 양 끝 막대가 반씩 잘림 | 선 그래프용 축 설정(`offset`)이 막대 차트 기본값까지 꺼 버림 | 막대 차트는 `offset`을 켜고, 막대가 많으면 밀어서 보게 함 |

</details>

원인과 시도한 방법은 [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md)에 더 자세히 적어 두었습니다.

## 🗺 화면과 API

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

대체 운동은 따로 화면 없이 운동 수행 화면에서 창으로 열려요.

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
| POST | `/api/body-compositions/extract/` | 인바디 이미지 분석 (저장 안 함) |
| GET, POST | `/api/body-compositions/` | 체성분 목록, 저장 |
| DELETE | `/api/body-compositions/{id}/` | 체성분 기록 삭제 |
| GET | `/api/exercises/{id}/alternatives/` | 대체 운동 후보 5개 (`reason`, `pain_area`, `workout_day_id`) |
| POST | `/api/workout-days/{id}/replace/` | 운동 교체 |
| GET | `/api/dashboard/summary/` | 대시보드 숫자 (`period=7d`, `30d`, `90d`) |
| GET | `/api/dashboard/calendar/` | 운동 달력 (`month=2026-12`, 없으면 이번 달) |
| GET, POST | `/api/community/posts/` | 후기 목록(20개씩, `mine=true`면 내 후기), 작성 |
| GET, PATCH, DELETE | `/api/community/posts/{id}/` | 후기 상세, 수정, 삭제 |
| PUT, DELETE | `/api/community/posts/{id}/like/` | 좋아요, 취소 |
| GET, POST | `/api/community/posts/{id}/comments/` | 댓글 목록, 작성 |
| PATCH, DELETE | `/api/community/comments/{id}/` | 댓글 수정, 삭제 |

- 출석 API는 따로 없어요. 운동 완료 응답에 출석 결과와 연속 운동 횟수가 함께 와요.
- 가입·토큰 API를 빼면 모두 로그인이 필요하고, 남의 기록은 볼 수 없어요.
- 요청·응답 예시는 [docs/api-samples](docs/api-samples)에 있어요.

## 🗂 데이터 모델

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

- **M:N 관계** — `WorkoutDay`–`Exercise`는 `PlannedExercise`로, `User`–`Exercise`는 `ExercisePreference`로, `User`–`CommunityPost`는 `PostLike`(좋아요)와 `Comment`(댓글)로 이어집니다.
- `Attendance`는 (사용자, 날짜)가 unique라서 하루에 한 번만 기록됩니다.
- `CommunityPost`–`WorkoutSession`은 1:1이라 운동 하나에 후기 하나입니다. 기록이 지워져도 후기는 남도록 `SET_NULL`로 잇고, 내용은 `routine_snapshot`에 복사해 둡니다.
- `PlannedExercise.replaced_from`에는 처음 계획한 운동이 남습니다.

## 🤝 저희는 이렇게 협업했어요

백엔드·프론트엔드로 나누지 않고 **사용자 흐름**을 기준으로 기능을 나눴습니다. 각자 맡은 기능의 Django API와 Vue 화면을 함께 만들어서, 서로를 기다리는 시간을 줄였습니다.

```text
FitLoop/backend/    Django  김유민: accounts, profiles, exercises, community, attendance, replacements, dashboard
                            최성민: ai, workouts, bodymetrics
FitLoop/frontend/   Vue 3   src/views, src/components, src/api, src/stores
docs/               협업 규칙, API 응답 예시, 작업 공유 문서
pjt_12/             12회차 수업 템플릿
```

### 두 사람, 두 AI가 한 문서로 소통했어요

두 사람 모두 AI 코딩 도구(Claude Code)로 작업했습니다. 서로의 파일을 모르게 고치지 않도록 [docs/TEAM_LOG.md](docs/TEAM_LOG.md)를 만들고, 상대에게 할 요청과 바꾼 파일을 여기에 남겼습니다. 각자 자기 칸에만 쓰고, 상대 요청은 처리한 뒤 체크하는 규칙 덕분에 같은 문서를 두 사람이 고쳐도 충돌이 거의 나지 않았습니다.

### Git 규칙

| 브랜치 | 용도 |
| --- | --- |
| `master` | 발표·제출용. 개발이 끝나면 `develop`을 한 번만 병합 |
| `develop` | 기능을 합치는 통합 브랜치 |
| `feature/<기능>` | 기능별 작업 브랜치 (예: `feature/ai-routine`, `feature/community`, `feature/dashboard`) |

- 커밋 메시지는 `타입: 한글 요약` 형식이고, 타입은 `feat`, `fix`, `docs`, `refactor`, `test`, `chore`, `style`을 씁니다.
- 합치기 전에는 원격 변경을 먼저 받고 테스트를 모두 돌립니다.
- 자세한 규칙은 [docs/CONVENTIONS.md](docs/CONVENTIONS.md)에 있습니다.

<details>
<summary>사용한 브랜치 전체 보기</summary>

| 브랜치 | 작업 |
| --- | --- |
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

</details>

### 처음 정한 규칙, 잘 지켰을까요?

| 규칙 | 돌아보면 |
| --- | --- |
| 커밋은 `타입: 한글 요약` | ✅ 저장소를 만들 때의 커밋 2개를 빼고 모두 지켰어요 |
| 기능은 `feature/*`에서 만들어 `develop`에 병합 | ✅ 지켰어요. 다만 이름이 다른 브랜치(`feat/login`, `fix/scenario-feedback`)가 두 개 있어요 |
| `master`에는 마감 때 한 번만 병합 | ⚠️ 한 번 어겼어요. 머지 요청 대상을 확인하지 않아 `master`로 들어갔고, 되돌리지 않고 `develop`을 맞췄어요 |
| 공통 파일을 바꾸면 바로 공유 | ✅ 공유 문서를 만든 뒤로는 바꾼 파일을 모두 적었어요 |
| 비밀 값은 커밋하지 않기 | ✅ `.env`와 DB 파일은 `.gitignore`로 뺐어요 |

### GitLab 기록

| 커밋 목록 | 브랜치 그래프 |
| --- | --- |
| <img src="docs/images/gitlab_commits.jpg" alt="GitLab develop 브랜치 커밋 목록" width="420"> | <img src="docs/images/gitlab_graph.jpg" alt="feature 브랜치가 develop에 합쳐지는 GitLab 브랜치 그래프" width="420"> |

<img src="docs/images/gitlab_merge_requests.jpg" alt="합친 머지 요청 목록 22개" width="640">

머지 요청 22개를 합쳤어요. 제출용 기획서와 간트차트는 [docs/submission/](docs/submission/)에 있어요.

### 일정

12/11에 세운 계획이에요. 주말은 밀린 작업을 하려고 비워 두었어요.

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

## 💡 배우고 느낀 점

| 배운 점 | 계기 |
| --- | --- |
| AI의 답은 검사하고 쓴다. 계산할 수 있는 건 코드가 정하고, AI에는 고르고 구성하는 일만 맡긴다 | 운동량을 늘렸다던 AI의 계획이 실제로는 39세트에서 35세트로 줄어 있었다 |
| 되돌리기 전에 결과부터 시험한다 | 잘못 합친 내용을 revert했다면 마감 때 파일 대부분이 돌아오지 않았을 것이다 |
| "테스트 통과"와 "내 PC에서 돌아감"은 다르다 | 테스트는 다 통과했는데 로컬 DB에는 새 테이블이 없었다 |
| PC마다 바뀌는 번호 대신 고유 이름으로 연결한다 | 운동 번호가 서로 달라 번호로는 한글 이름을 붙일 수 없었다 |
| "불러오기 실패"와 "없음"을 구분한다 | 프로필을 불러오지 못한 채 저장해 기존 값이 기본값으로 바뀌었다 |
| 명세대로 만들어도 실제 사용자 일정으로 돌려 본다 | 주 3일 계획을 다 지켜도 연속 운동이 계속 1일이었다 |
| 누가 어디에 쓸지 정해 두면 충돌이 줄어든다 | 공유 문서를 두 사람이 동시에 고쳐 충돌이 났다 |

### 최성민

AI 기능을 맡으면서 프롬프트를 다듬는 것보다 AI의 답을 그대로 믿지 않는 구조를 만드는 데 시간이 더 들었습니다. 후보 운동을 먼저 거르고, 응답을 검사하고, 실패하면 규칙으로 대신 계산하게 만든 뒤에야 AI가 엉뚱한 답을 해도 저장되는 계획은 틀리지 않는다고 말할 수 있었습니다. 두 사람이 각자 AI 코딩 도구로 작업하다 보니 서로의 파일을 다르게 고칠 위험이 컸는데, 공유 문서에 요청과 바꾼 파일을 남기기로 한 뒤로는 팀원이 제 앱을 고쳐도 무엇을 왜 바꿨는지 바로 알 수 있었습니다. 테스트를 다 통과한 뒤에도 데모 계정으로 처음부터 끝까지 써 보니 연속 운동이 계속 1일로 나오고, 무릎이 아픈데 스쿼트가 추천되는 문제가 보였습니다. 실제 사용자처럼 써 보는 확인이 따로 필요하다는 걸 배웠습니다.

### 김유민

<!-- 김유민: 느낀 점을 직접 적는다 -->

## 📚 데이터 출처

- 운동 정보와 사진: [free-exercise-db](https://github.com/yuhonas/free-exercise-db) (Unlicense, 퍼블릭 도메인). 운동 897개, 사진 1,746장을 썼습니다.

> ⚠️ FitLoop의 운동 추천은 일반적인 정보 제공을 위한 것이며 의료적 진단이나 처방을 대체하지 않습니다. 통증, 어지럼증 또는 이상 증상이 있으면 즉시 운동을 중단하고 의료 전문가와 상담하세요.
