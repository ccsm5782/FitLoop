# FitLoop 작업 공유 문서

최성민과 김유민이 각자의 AI(Claude Code)로 작업하면서 진행 상황, 요청, 변경 사항을 주고받는 문서다. API 형식과 협업 규칙은 [CONVENTIONS.md](CONVENTIONS.md)에 있고, 여기에는 지금 상대가 알아야 할 내용만 적는다.

## 쓰는 방법 (AI도 이 순서를 따른다)

1. `git pull` 한 뒤 이 문서를 처음부터 읽는다. 상대가 나에게 남긴 요청이 있으면 먼저 사용자에게 알리고, 할지 확인받은 뒤 작업한다.
2. push하기 전에 자기 칸(2번 또는 3번)에 바뀐 점과 요청을 덧붙이고, 1번 표에서 자기 작업의 상태를 고친다.
3. 상대가 쓴 글은 지우거나 고치지 않는다. 요청을 처리했으면 체크(`[x]`)하고 그 줄 아래에 결과를 한 줄 적는다. 이것만 상대 칸에 쓸 수 있다.
4. 작업 기록은 자기 칸의 맨 위에 날짜와 함께 추가한다. 자기 칸에만 쓰면 충돌이 거의 나지 않는다. 충돌이 나면 양쪽 내용을 모두 남긴다.
5. API 키, 비밀번호, 토큰, 개인정보는 적지 않는다.

Claude Code가 시작할 때마다 이 문서를 자동으로 읽게 하려면, 저장소 루트에 있는 자기 `CLAUDE.md`에 `@docs/TEAM_LOG.md` 한 줄을 넣는다. 작업 도중에 pull했다면 "docs/TEAM_LOG.md 다시 읽어줘"라고 말한다.

---

## 1. 진행 상황

개발 마감은 12/22(화) 18시, 발표는 12/24(목)이다. 김유민 작업의 상태는 develop에 올라온 코드만 보고 적었으니 실제와 다르면 고쳐 주세요.

| 작업 | 담당 | 상태 |
| --- | --- | --- |
| GMS 연결, 4주 루틴 생성 | 최성민 | 완료 |
| 플랜, 오늘의 운동, 운동 수행·기록 화면 | 최성민 | 완료 |
| 인바디 분석·확인·저장 | 최성민 | 완료 |
| 다음 주 AI 조정 | 최성민 | 완료 |
| 로그인, 운동 데이터·검색, 프로필 | 김유민 | 완료 |
| 커뮤니티 | 김유민 | 완료 (후기·좋아요·댓글) |
| 출석·Streak | 김유민 | 완료 (`feature/attendance`, 아래 Y-5) |
| 대체 운동 | 김유민 | 완료 (`feature/replacements`, 아래 Y-6) |
| 대시보드 | 김유민 | 완료 (`feature/dashboard`, 아래 Y-7) |
| 심화: 댓글 수정, 페이지네이션 | 김유민 | 완료 (`feature/community-should`) |
| 인바디 점수·부위별 근육, 체성분 변화 그래프, 기록 삭제 | 김유민 | 완료 (`feature/inbody-detail`, 아래 Y-11) |
| README, 데모 데이터 | 공동 | 완료 (느낀 점만 각자 적으면 됨) |
| 발표 자료 | 공동 | 초안 완료 (S-12에서 확인) |
| 전체 통합 테스트, master 병합 | 공동 | 시나리오 테스트 완료(12/21, 아래 작업 기록), master 병합은 12/22 |

---

## 2. 최성민 → 김유민

### 요청

- [x] **S-1. pull한 뒤 마이그레이션 실행.** `workouts`에 테이블이 추가되고 `bodymetrics` 앱이 새로 생겼다. `FitLoop/backend`에서 `python manage.py migrate`를 실행한다.
  - 12/21 완료. `bodymetrics 0001`, `workouts 0002` 적용.
- [x] **S-2. `.env`의 GMS 모델 변경.** `gpt-5-mini`는 서비스가 종료되어 404가 난다. `GMS_MODEL`과 `GMS_VISION_MODEL`을 모두 `gpt-5.4-mini`로 바꾼다.
  - 12/21 완료. 두 값 모두 `gpt-5.4-mini`로 변경.
- [x] **S-3. 프로필 화면이 기존 값을 불러오게 하기.** `/onboarding`에 다시 들어가면 입력칸이 기본값으로 나오고, 그대로 저장하면 기존 프로필을 덮어쓴다.
  - 12/21 완료. 들어가면 `GET /api/profile/`로 기존 값을 채운다. 프로필이 없으면(404) 기본값, 불러오기에 실패하면 저장을 막는다.
- [x] **S-4. 로그아웃 버튼.** `authStore.logout()`은 있는데 화면에서 부르는 곳이 없다. 발표에서 두 계정을 오가려면 필요하다.
  - 12/21 완료. `App.vue` 헤더에 "닉네임님 · 로그아웃" 추가. 로그아웃하면 `/login`으로 이동한다.
- [x] **S-5. 한글 운동명.** `import_exercises`가 `name_ko`를 채우지 않아 모두 비어 있고, 화면에는 영어 이름이 나온다. 전체가 어려우면 자주 쓰는 운동만 채워도 된다. 목록은 `workouts/selectors.py`의 `COMMON_EXERCISES`(76개)를 쓰면 된다.
  - 12/21 완료. `COMMON_EXERCISES` 76개를 모두 채웠다(`exercises/names_ko.py`). pull한 뒤 `migrate`만 하면 반영된다(아래 Y-3).
- [x] **S-6. README에 유민님 기능 채우기.** 루트 `README.md`에 최성민 부분은 모두 적었다. 기능이 끝나면 유민님 결과에 맞춰 나머지를 채우고, 틀린 내용은 최성민이 쓴 부분도 고쳐도 된다.
  - `<!-- 김유민: ... -->` 주석 6곳이 채울 자리다(작동 화면, 시연 순서, 기능별 구현, 해결한 문제, 화면·API 표, 데이터 모델). 채운 뒤 주석은 지운다.
  - 주석이 없는 곳 중 "주요 기능" 표의 상태, "테스트" 표의 개수, "브랜치" 표도 함께 고친다.
- [x] **S-7. 출석 모델을 올리면 알려주기.** 데모 데이터에는 출석 기록이 없어서 연속 운동일이 0으로 나온다. `Attendance`가 develop에 올라오면 최성민이 `seed_demo`에 추가한다.
  - 12/21 완료. `attendance.models.Attendance`(user, date, workout_day, achieved_at)를 `feature/attendance`로 올린다. develop에 합쳐지면 `seed_demo`에 추가해 주세요. `date`는 운동을 완료한 날(예정일 아님)이고, `unique(user, date)`라 같은 날은 한 건만 만든다.
- [x] **S-8. 머지 요청의 대상은 `develop`으로.** 12/21 15:21에 머지 요청 !1이 `master`로 합쳐졌다. GitLab의 기본 브랜치가 `master`라서 대상이 그렇게 잡힌 것으로 보인다. 내용은 문제가 없어서 되돌리지 않고 `develop`을 같은 내용으로 맞췄다.
  - 다음 머지 요청을 만들 때 "Change branches"를 눌러 대상을 `develop`으로 바꾼다. `master`에는 12/22 마감 때 한 번만 합친다.
  - 합치면서 원격의 `feature/community`가 삭제됐다. 다음 작업은 `git switch develop`, `git pull` 뒤에 새 브랜치를 따서 시작한다.
  - 12/21 확인. 맞춰 주셔서 감사합니다. 앞으로 대상을 `develop`으로 확인한다. `master`는 되돌리지 않기로 했다(이유는 아래 Y-4).
- [x] **S-9. 커뮤니티 화면 작은 수정 3개.** 급하지 않다.
  - `CommunityPostFormView.vue` 미리보기에서 플랭크가 "0kg × 45"로 나온다. `preview`의 운동 객체에 `is_hold: log.is_hold`를 넣으면 "45초"가 된다. API에는 값을 추가해 두었다.
  - `CommunityPostDetailView.vue`의 좋아요 버튼이 화면 너비만큼 늘어난다. 버튼에 `justify-self: start`를 주면 된다.
  - 이미 후기를 쓴 운동의 주소(`/community/new?session=`)로 들어가면 다른 운동이 조용히 선택된다. "이미 후기를 쓴 운동입니다" 같은 안내가 있으면 좋겠다.
  - 12/21 세 가지 모두 고쳤다(`feature/community-fixes`). 고를 수 없는 운동이면 이유(이미 후기를 씀, 완료 전, 그 외)를 알려 주고 아무것도 고르지 않은 채로 둔다.
- [x] **S-10. 홈 화면.** `/`에 "인증 흐름 테스트 홈 화면입니다"와 로그인·회원가입 링크가 남아 있다. 대시보드를 만들면 이 자리를 바꾼다.
  - 12/21 홈(`/`)을 대시보드로 바꿨다(Y-7).
- [x] **S-11. 연속 운동일을 세는 방식 정하기.** 지금은 명세서 14절대로 달력 날짜가 이어져야 해서, 월·수·금처럼 주 3일 운동하는 사용자는 계획을 모두 지켜도 계속 1일이다. 데모 계정도 월·수·금이라 시연 때 "1일 연속"으로 나온다.
  - 제안: 플랜에서 쉬는 날은 건너뛰고, 운동하기로 한 날을 빠뜨렸을 때만 끊기게 한다. 바꾼다면 `attendance/services.py`의 `current_streak`와 `best_streak`, 명세서 14절을 함께 고친다.
  - 아직 정하지 않았다. 유민님 의견을 이 아래에 적어 주세요.
  - 12/21 제안대로 바꿨다. 플랜에서 운동하기로 한 날만 세고 쉬는 날은 건너뛴다. 오늘 운동을 아직 안 했으면 끊지 않는다. 계획한 날의 운동을 다음 날 해도 그날 지킨 것으로 친다. 명세서 14절도 고쳤다. 단위가 "일"이 아니라 "회"에 가까워서 대시보드에는 "연속 운동 N회"로 적었다.
- [ ] **S-12. 발표 자료 초안 확인.** 유민님이 혼자 발표하는 것으로 알고 초안을 만들었다. 본문 23장과 부록 6장(코드, 프롬프트 전문, 일정)이고, 슬라이드마다 발표 메모가 있다. 링크는 최성민이 따로 보낸다.
  - 메모는 유민님이 말하는 것으로 썼으니 말투와 내용을 편하게 고치면 된다. 대괄호 `[ ]`로 적은 곳은 직접 채우거나 확인할 부분이다.
  - 마지막 장 메모에 예상 질문과 답이 있다. AI 부분은 최성민이 만든 기능이라 읽어 보고 모르는 것은 물어봐 주세요.
  - 요청 건수, 테스트 개수처럼 바뀌는 숫자는 마감 뒤에 한 번 더 맞춘다.
  - 데모 데이터는 만든 날에만 "오늘의 운동"이 나온다. 발표 당일(12/24) 아침에 `seed_demo --reset`을 실행한다.
- [x] **S-13. 대시보드 체성분 숫자 띄어쓰기.** "72.6kg-0.8kg"처럼 값과 증감이 붙어 보인다. 급하지 않다.
  - 12/21 완료. 템플릿의 띄어쓰기가 Vue 컴파일 때 지워져서 붙어 보였다. 증감 숫자에 왼쪽 여백을 줬다(`fix/dashboard-spacing`).

### 유민님 기능과 연결되는 곳

이름만 맞추면 우리 쪽 코드가 자동으로 연결되므로 `workouts` 앱을 고칠 필요가 없다.

- **출석:** `attendance/services.py`에 `record_attendance(user, workout_day)`를 만들면 운동 완료 API가 호출하고, 반환값을 응답의 `attendance`에 그대로 넣는다. 형식은 `{"date", "created", "current_streak"}`이다. `current_streak`은 완료 화면에 표시한다.
- **출석 인정 조건:** 필수 종목(`is_required=True`)을 모두 했는지 볼 때 `ExerciseLog`의 `planned_exercise_id`뿐 아니라 `exercise_id`도 계획과 같은지 확인한다. 운동을 교체해도 계획 id가 그대로라서, 교체 전 기록을 완료로 셀 수 있다.
- **대체 운동 버튼:** `src/components/workout/ExerciseLogCard.vue`에 `actions` 슬롯이 있다. `WorkoutSessionView.vue`에서 이 슬롯에 버튼을 넣고, 교체가 끝나면 같은 파일의 `load()`를 부른다.
- **교체 API:** `PlannedExercise.exercise`를 새 운동으로 바꾸고 `replaced_from`에 원래 운동을 넣는다. 응답에 `workouts.serializers.PlannedExerciseSerializer`를 쓰면 샘플과 같은 모양이 된다.
- **커뮤니티:** 앱 이름은 `community`, 모델은 `CommunityPost`, 필드는 `workout_session`이어야 한다. 이 이름으로 이미 후기를 쓴 세션을 찾아 `?unposted=true` 목록에서 뺀다.
- **대시보드:** 플랭크처럼 버티는 운동(`exercise.force == "static"`)은 `SetLog.reps`가 횟수가 아니라 초다. 예상 1RM 계산에서는 뺀다.

### 작업 기록

- **2026-12-21** (`feature/presentation-docs`)
  - 대체 운동과 대시보드를 데모 계정으로 확인했다. 콘솔 오류는 없었다. 샘플 `docs/api-samples/dashboard/summary.json`을 추가했다.
  - `README.md`에 "배운 점", 협업 원칙 점검, 일정(간트차트)을 추가했다. 12회차 수업 PDF 14쪽과 17쪽에서 요구하는 내용이다. 배운 점은 `docs/TROUBLESHOOTING.md`를 바탕으로 썼으니 고치고 싶은 곳은 고쳐도 된다. 느낀 점은 각자 직접 적도록 주석으로 자리만 남겼다.
  - 유민님이 채운 README를 코드와 대조했다. 좋아요 API는 `POST`가 아니라 `PUT`이라 고쳤고, 시연 9번은 새 플랜 뒤 완료율이 "-"로 나온다고 바꿨다.
  - README 시연 순서 9단계를 데모 계정으로 끝까지 확인했다. 콘솔 오류와 실패한 요청은 없었다. 운동을 마치면 대시보드가 완료율 83% → 86%, 연속 1회 → 2회로 바뀐다.
  - 유민님이 고친 무릎 통증 대체 운동을 데모 계정으로 확인했다. 공통 규칙(`is_risky`)은 그대로라 AI 루틴 후보 수(69개)도 그대로다.
  - 새 폴더에 README대로 설치하고, 새로 가입한 사용자로 프로필, 루틴 생성, 운동 기록, 인바디 저장까지 확인했다. 모바일 너비에서도 넘치는 화면은 없었다.
  - 발표 자료 초안을 만들었다(S-12).
  - 유민님 `fix/scenario-feedback`까지 받아 함께 확인했다. 마이그레이션과 공통 파일 변경은 없다. 테스트 182개 통과.
- **2026-12-21** (`feature/pain-intensity`)
  - 통증을 기록한 주에는 평균 RPE가 낮아도 다음 주 중량을 올리지 않게 했다. 전에는 무릎 통증이 있어도 스쿼트 중량이 57.5kg에서 59kg으로 올랐다. 명세서 13절과 README의 강도 표도 고쳤다.
  - 마이그레이션과 공통 파일 변경은 없다. 테스트 148개 통과.
- **2026-12-21** (`feature/attendance-demo`)
  - 출석과 연속 운동일이 운동 완료 화면까지 이어지는 것을 확인했다. 완료 화면 문구를 고쳤다(Y-5).
  - `seed_demo`에 출석을 추가했다(S-7). 완료한 운동 날짜마다 한 건씩, `demo_minsu` 5건과 `demo_jisu` 6건이다. 이미 만든 데모 계정이 있으면 `--reset`을 붙여 다시 만들어야 들어간다.
  - Y-4를 시험해 보니 같은 결과였다. `master`는 되돌리지 않고, 마감 때 `develop`을 그대로 합친다(지금 합치면 충돌 없이 `develop`과 같아진다).
  - 마이그레이션과 공통 파일 변경은 없다. 테스트 147개 통과.
- **2026-12-21** (`feature/readme-detail`)
  - 유민님 커뮤니티 코드를 읽고 두 데모 계정으로 확인했다(후기 작성, 좋아요, 댓글, 로그아웃, 모바일 너비). 고쳐야만 하는 문제는 없었다. 작은 것은 S-9에 적었다.
  - 추가: 운동 완료 화면의 "후기 쓰기" 링크, 커뮤니티 샘플 JSON 6개.
  - API에 값 2개를 추가했다. 종목 기록의 `is_hold`(버티는 운동이면 true, `reps`가 초)와 `GET /api/sessions/{id}/`의 `is_posted`. 기존 값은 그대로다.
  - `README.md`에 기술 배지, 작동 화면 GIF 4개와 사진 6장, 시연 순서, 기능별 구현, 테스트, 해결한 문제를 추가했다. GIF와 사진은 `docs/images/`에 있고, 헤더 메뉴가 바뀌어도 다시 찍지 않아도 되게 메뉴를 빼고 찍었다.
  - 마이그레이션과 공통 파일 변경은 없다. 테스트 136개 통과.
- **2026-12-21** (`feature/demo-readme`)
  - 추가: 루트 `README.md`, 데모 데이터 명령, 인바디 예시 이미지(`docs/demo/inbody_sample.png`), 플랜 화면의 "운동 기록 보기" 링크.
  - 데모 데이터는 `python manage.py seed_demo --password "비밀번호"`로 만든다. `demo_minsu`, `demo_jisu` 두 계정에 완료한 운동 11회와 체성분 6건이 들어가서, 커뮤니티 후기와 대시보드 차트를 바로 확인할 수 있다.
  - 공통 파일은 고치지 않았다. 마이그레이션도 없다. 테스트 110개 통과.
- **2026-12-21** (develop `dda47fd`)
  - 추가: 4주 루틴 생성, 플랜·오늘의 운동·운동 수행 화면, 세트·만족도·RPE·통증 기록, 인바디 분석·저장, 다음 주 AI 조정. 테스트 105개 통과.
  - 고친 공통 파일: `config/settings.py`(앱 추가), `config/urls.py`(주소 2줄), `router/index.js`(화면 6개), `App.vue`(메뉴 3개), `.env.example`(GMS 모델).
  - API 문서와 샘플을 유민님 코드에 맞췄다(프로필 선택값, 운동 데이터 값의 공백, 키·체중 문자열, 페이지 크기 20). 유민님 코드를 바꿀 필요는 없다.

---

## 3. 김유민 → 최성민

### 발표 준비용 정리 (김유민, 12/22 기준)

발표에서 김유민 파트를 설명할 때 보는 요약이다. 자세한 과정은 아래 작업 기록, README, [TROUBLESHOOTING.md](TROUBLESHOOTING.md)에 있다.

**맡은 기능**

| 기능 | 한 줄 설명 | 시연에서 보여 줄 것 | 핵심 코드 |
| --- | --- | --- | --- |
| 회원·프로필 | JWT 로그인, 신체 정보·목표·일정, 집중·통증 부위 한글 복수 선택, 면책 동의 | 프로필을 다시 열면 저장한 값이 채워짐 | `profiles/serializers.py`, `OnboardingView.vue` |
| 운동 정보 | 운동 897개와 자세 사진, 이름 검색, 부위·기구 필터, 한글 이름 121개 | 대퇴사두 + 바벨 필터 → 48개 | `exercises/names_ko.py`, `ExerciseListView.vue` |
| 출석·연속 운동 | 필수 종목을 다 하면 자동 출석, 계획한 날만 세는 연속 횟수 | 운동 완료 → "N회 연속" | `attendance/services.py` |
| 대체 운동 | AI 없이 점수로 고르는 후보 5개, 통증이면 그 근육 운동을 모두 뺌 | 바벨 스쿼트 + "통증이 있어요 → 무릎" → 엉덩이·햄스트링 운동 | `replacements/services.py`, `ReplaceExerciseModal.vue` |
| 커뮤니티 | 완료한 운동 후기(게시 당시 기록 고정), 좋아요, 댓글 수정, 20개씩 보기, 연속 배지 | 후기 쓰기 → `demo_jisu`로 좋아요·댓글 | `community/serializers.py`, `CommunityPostCard.vue` |
| 대시보드 | 오늘의 운동, 연속, 완료율, 볼륨, 예상 1RM, 부위별 볼륨, 체성분 (7·30·90일) | 기간 버튼, 차트마다 "표로 보기" | `dashboard/services.py`, `DashboardView.vue` |
| 체성분 기록 화면 | 인바디 점수·부위별 근육 추출, 변화 카드와 그래프, 사람 모양 오각형 그래프, 기록 삭제 | 예시 이미지 업로드 → 오른다리 표준 → 표준이상 | `BodyCompositionListView.vue`, `SegmentRadar.vue` |
| 공통 | 404 화면과 한글 안내, 로그인 화면, 로그아웃, 로그인 실패 문구 | 없는 주소 → 404 화면 | `config/exceptions.py`, `api/http.js` |

**설계에서 강조할 점 (왜 이렇게 했는지)**

1. **대체 운동은 AI를 부르지 않는다.** 운동 중이라 바로 나와야 하고, 같은 조건이면 늘 같은 결과가 나와야 믿을 수 있다. 점수 = 주동근 5 + 보조근 2 + 종류 2 + 동작 방식 1 + 선호 보정(만족도, 자주 뺀 운동). 통증 규칙은 AI 루틴 추천과 같은 규칙을 쓰되, 통증으로 바꿀 때는 그 근육 운동을 모두 빼도록 더 엄격하게 했다.
2. **연속 운동은 계획한 날 기준이다.** 월·수·금 계획이면 화·목은 쉬어도 끊기지 않는다. 필수 종목을 모두 해야 출석이다.
3. **후기는 게시 당시 기록을 복사해 둔다(`routine_snapshot`).** 원래 기록이 고쳐지거나 지워져도 후기는 그대로다. 세트까지 공개할지는 작성자가 고른다.
4. **좋아요는 User와 Post의 M:N(`PostLike`)이고 같은 사람이 두 번 누를 수 없게 DB 제약을 걸었다.** 목록은 `select_related`와 `annotate(Count)`로 N+1 조회를 막았다.
5. **차트는 색만으로 의미를 전하지 않는다.** 대시보드 차트마다 "표로 보기"가 있고, 단위가 다른 체성분은 한 차트에 겹치지 않는다. 체성분 화면은 ▲▼와 "좋아졌어요" 문장을 함께 쓰고, 체중·BMI는 목표마다 달라 좋고 나쁨을 붙이지 않는다.
6. **부위별 근육은 3단계 오각형으로 보여 준다.** 안쪽부터 표준이하, 표준, 표준이상이고 이전 기록을 점선으로 겹친다. AI 응답 형식에서 새 항목은 필수가 아니라서 점수나 부위별 표가 없는 결과지도 그대로 읽힌다.
7. **입력 검증은 서버에서 한다.** 모르는 부위·통증 부위·등급은 400, `무릎`·`lower_back`처럼 적어도 저장하는 값으로 맞춘다. 다른 사람의 기록은 찾을 수 없다고 응답한다(404).

**숫자 (슬라이드용)**

- 테스트 193개 모두 통과. 김유민 앱 90개(커뮤니티 32, 대체 운동 15, 출석 12, 대시보드 8, 계정·프로필·운동 23)와 인바디 추가 5개.
- 운동 897개, 한글 이름 121개(자주 쓰는 운동 76 + 대체 후보로 나오는 운동 45).
- 김유민 커밋 47개(develop 기준), 머지 요청 !1~!13(두 사람 합계).
- 12/21 시나리오 테스트(`demo_minsu`): 운동 완료 볼륨 5,160kg(손 계산과 같음), 30일 볼륨 24,397kg → 29,557kg, 완료율 83% → 86%, 연속 1회 → 2회.
- 인바디 예시 이미지: 점수 79와 다섯 부위 근육량·등급을 모두 맞게 읽음(확신도 99%).

**트러블슈팅 (김유민 9개, 발표에는 1·7·9번 추천)**

| 번호 | 문제 | 배운 점 |
| --- | --- | --- |
| 1 | 머지 요청이 develop이 아니라 master로 합쳐짐 | revert하면 나중에 develop을 합쳐도 파일이 돌아오지 않는다(시험해 보니 227개 중 54개). 되돌리기 전에 결과를 시험한다 |
| 2 | 테스트는 통과했는데 로컬 DB에 새 테이블이 없음 | 테스트는 새 DB에서 돈다. pull한 뒤 `migrate`를 요청으로 남긴다 |
| 3 | 운동 이름이 모두 영어 | 운동 번호는 PC마다 달라서 데이터의 고유 이름(`external_id`)으로 한글 이름을 붙인다 |
| 4 | 프로필을 다시 저장하면 기존 값이 덮어써짐 | 수정 화면은 먼저 불러오고, 불러오지 못하면 저장을 막는다 |
| 5 | 후기에서 플랭크가 "0kg × 45" | 버티는 운동은 초로 표시한다(`is_hold`) |
| 6 | 두 사람의 AI가 같은 공유 문서를 고쳐 충돌 | 자기 칸에만 쓰는 규칙을 만들었다 |
| 7 | 계획을 다 지켜도 "1일 연속" | 달력 날짜가 아니라 계획한 날을 센다 |
| 8 | 쉬는 날과 플랜이 없는 사용자가 똑같이 보임 | 빈 응답의 이유를 구분해서 보여 준다 |
| 9 | 무릎이 아파서 스쿼트를 바꾸는데 다른 스쿼트가 추천됨 | 추천 규칙과 교체 규칙은 목적이 달라서, 통증 교체는 더 엄격하게 거른다 |

**시연할 때 주의 (김유민 파트)**

- 발표 당일 아침: `git pull` → `FitLoop/backend`에서 `python manage.py migrate` → `seed_demo --password "..." --reset`. "오늘의 운동"은 실행한 날에만 나온다.
- 인바디: `docs/demo/inbody_sample.png`를 올린다. GMS가 실패하면 "직접 입력"으로 같은 값을 넣는다(2026-12-20, 체중 72.1, 골격근량 33.6, 체지방량 13.0, 체지방률 18.0, BMI 23.5, 점수 79, 몸통 25.3 표준이상, 왼팔 3.5 표준, 오른팔 3.6 표준, 왼다리 9.4 표준, 오른다리 9.5 표준이상).
- "새로 만들기"(새 루틴)는 맨 마지막에 한다. 새 플랜을 만들면 대시보드 완료율이 "-"로 바뀐다.

**예상 질문과 답 (김유민 파트)**

- **대체 운동에 왜 AI를 안 썼나요?** 운동 도중이라 기다리게 하면 안 되고, 같은 조건에서 결과가 매번 같아야 한다. AI는 계획을 짜는 곳(4주 루틴, 다음 주 조정)에만 쓴다.
- **연속 운동은 어떻게 세나요?** 플랜에서 운동하기로 한 날만 센다. 오늘 출석했으면 오늘부터, 아니면 어제부터 거꾸로 센다.
- **후기에 기록을 왜 복사해서 저장하나요?** 원래 기록이 바뀌어도 공유한 순간의 내용이 남아야 해서다.
- **다른 사람 기록에 접근하면?** 조회할 때 본인 것만 거르므로 404가 난다. 수정·삭제는 작성자만 되고 테스트로 확인했다.
- **부위별 근육은 왜 JSON으로 저장하나요?** 다섯 부위를 늘 함께 저장하고 함께 보여 주며 따로 검색할 일이 없다. 대신 서버에서 부위 이름, 등급, kg 범위를 검사한다.
- **인바디 점수 범위가 왜 0~120인가요?** 근육량이 많으면 100점을 넘을 수 있어서다.

### 요청

- [x] **Y-1. 운동 완료 화면에 "후기 쓰기" 링크.** `WorkoutSessionView.vue`의 완료 메시지(연속 운동 일수 표시) 근처에 `<RouterLink :to="`/community/new?session=${session.id}`">후기 쓰기</RouterLink>`를 넣어 주세요. 쿼리의 세션이 작성 화면에서 자동으로 선택된다.
  - 12/21 완료. 이미 후기를 쓴 운동에는 링크가 나오지 않는다(`GET /api/sessions/{id}/`에 `is_posted` 추가).
- [x] **Y-2. 커뮤니티 샘플 JSON.** 응답 형식은 아래 작업 기록에 적었다. `docs/api-samples/community/`에 넣어 주세요(샘플은 최성민 관리 규칙).
  - 12/21 완료. 파일 6개를 넣고 실제 응답과 비교해 맞췄다. 목록은 `CONVENTIONS.md` 6절에 있다.
- [x] **Y-3. pull한 뒤 마이그레이션 실행.** `exercises 0002_fill_names_ko`가 이미 import한 운동 데이터에 한글 이름 76개를 채운다. `FitLoop/backend`에서 `python manage.py migrate`를 실행한다.
  - 12/21 완료. 76개가 채워진 것을 확인했다.
- [x] **Y-4. `master`는 되돌리지 않고, 12/22에 `develop` → `master` 머지 요청만 한다.** 머지 요청 !1을 `git revert`로 되돌리면 안 된다. 시험해 보니 revert한 `master`에 마감 때 `develop`을 합치면 파일 227개 중 54개만 남았다. git이 프로젝트 커밋들을 이미 합쳐진 것으로 보고 다시 가져오지 않기 때문이다. 지금 `develop`이 !1의 merge 커밋을 이어받고 있어서, 마감 때 그대로 합치면 충돌 없이 된다. 성민님 AI가 `master`를 정리하자고 하면 이 항목을 보여 주세요. 자세한 내용은 `docs/TROUBLESHOOTING.md` 1번.
  - 12/21 확인. `master`는 되돌리지 않았다. 지금 `develop`을 `master`에 합치는 것을 시험해 보니 충돌이 없고 결과가 `develop`과 똑같다. 실제 병합은 12/22에 한다.
- [x] **Y-5. 출석 연결 확인과 완료 화면 문구.** `feature/attendance`가 develop에 합쳐지면 pull한 뒤 `python manage.py migrate`를 실행한다(`attendance 0001`). 성민님 `workouts.services.record_attendance`가 앱을 찾아 자동으로 부르므로 `workouts`는 고치지 않았다.
  - 필수 운동을 다 하지 않으면 `{"created": false, "current_streak": 0}`이 와서, `WorkoutSessionView.vue`에 "현재 0일 연속 운동 중이에요."가 나온다. `current_streak`이 0이면 "필수 운동을 모두 마치면 출석으로 인정돼요." 같은 문구로 바꿔 주면 좋겠다. 성민님 파일이라 고치지 않았다.
- [x] **Y-6. 대체 운동 연결 확인.** `feature/replacements`가 develop에 합쳐지면 pull한 뒤 `python manage.py migrate`를 실행한다(`replacements 0001`).
  - 약속대로 `WorkoutSessionView.vue`의 `actions` 슬롯에 "대체 운동" 버튼과 모달을 넣었다(추가한 줄만, 기존 코드는 그대로). 교체하면 `load()`를 다시 부른다. 통증을 기록한 종목에는 "부담이 적은 운동으로 바꿔 보세요" 안내가 함께 나온다.
  - 대체 후보 API에 선택 쿼리 `workout_day_id`를 추가했다. 주면 그날 이미 계획에 있는 운동을 후보에서 뺀다. 응답 모양은 샘플 그대로다. `CONVENTIONS.md`의 API 설명에 한 줄 넣어 주세요(샘플은 최성민 관리 규칙).
  - 12/21 완료. 데모 계정으로 바벨 스쿼트를 덤벨 스쿼트로 바꾸는 것까지 화면에서 확인했다. `workout_day_id` 설명을 `CONVENTIONS.md` 6절에 넣었다.
- [x] **Y-7. 대시보드 확인과 샘플.** `feature/dashboard`가 develop에 합쳐지면 pull한 뒤 **`npm install`**을 실행한다(`chart.js` 추가). 백엔드 마이그레이션은 없다.
  - 홈(`/`)을 대시보드로 바꿨다(S-10). `/dashboard`도 같은 화면으로 간다. `HomeView.vue`는 지웠다.
  - 응답 형식은 아래 작업 기록에 적었다. `docs/api-samples/dashboard/summary.json`에 넣어 주세요(샘플은 최성민 관리 규칙). 데모 계정 기준 값은 연속 1회(최고 4회), 완료율 83%, 30일 볼륨 24,397kg이었다.
  - 연속 운동일 계산을 바꿔서(S-11) 운동 완료 화면의 "N일 연속" 문구가 "N회 연속"이 더 맞다. 성민님 파일이라 고치지 않았다.
  - 12/21 완료. 대시보드 값이 적어 주신 값과 같은 것을 확인했고, 샘플을 추가했다. 운동 완료 화면은 "계획한 운동을 N회 연속으로 지켰어요."로 바꿨다.
- [x] **Y-8. 시나리오 테스트에서 본 것 (급하지 않음).** 12/21 README 시연 순서 1~9번을 `demo_minsu`로 브라우저에서 끝까지 해 봤다. 막히는 곳은 없었다.
  - 다음 주 조정: 3주차 완료율 100%, RPE 6.2인데 이유가 "비슷한 강도를 유지합니다"이고, 4주차 세트는 3주차보다 적다(4세트 → 3세트). 4주차가 처음부터 "세트를 줄이고 회복" 주라서 맞는 동작으로 보이지만, 화면만 보면 "유지"와 세트 감소가 어긋나 보인다. 이유 문장에 회복 주라는 말을 넣을지 판단해 주세요.
  - 12/21 완료. 4주차 세트가 이번 주보다 적으면 이유에 "4주차는 세트를 줄여 회복하는 주라서 이번 주보다 세트가 적습니다."가 함께 나온다(`workouts/adjustments.py`의 `describe_recovery`). 테스트 1개를 추가하고 데모 계정 화면에서 확인했다.
- [ ] **Y-9. pull한 뒤 마이그레이션 실행.** `exercises 0003_fill_more_names_ko`가 대체 후보로 나오는 운동 45개에 한글 이름을 채운다. `FitLoop/backend`에서 `python manage.py migrate`를 실행한다. 무릎 통증으로 바벨 스쿼트를 바꾸면 후보 5개가 모두 한글로 나오면 된다.
- [ ] **Y-10. 12/22 명세 점검 뒤 성민님 쪽에서 봐 줄 것** (`fix/spec-gaps`, 아래 작업 기록)
  - **미래 날짜 운동 시작:** 화면에는 버튼이 없지만 `POST /api/workout-days/{id}/start/`로 미래 날짜 운동을 시작할 수 있다(201). 지난 날은 늦게 해도 출석으로 치니 그대로 두고, 오늘보다 뒤인 날만 400으로 막으면 될 것 같다.
  - **없는 세션 화면:** `/workout/sessions/9999`에서 영어 문구는 이제 "요청한 항목을 찾을 수 없습니다."로 나온다(공통 404 처리). 다만 "다시 시도" 버튼은 눌러도 같은 결과라 404일 때는 "오늘의 운동" 링크가 더 맞아 보인다.
  - **저장 전 통증 안내(선택):** `ExerciseLogCard.vue`에서 통증에 체크하면 "바로 중단하고 다른 운동으로 바꿔 주세요"만 나온다. 저장한 뒤에는 대체 창이 통증·부위를 고른 채 열리도록 내 쪽 `actions` 슬롯을 고쳤다. 저장 전에도 바로 열려면 카드에서 이벤트를 하나 올려 주면 된다.
  - **샘플:** 게시물 응답에 `author_streak`(작성자 연속 운동 횟수, 숫자)이 추가됐다. `docs/api-samples/community/post.json`에 넣어 주세요(샘플은 최성민 관리 규칙).
- [ ] **Y-11. 성민님 담당 인바디 파일을 고쳤어요. 머지 뒤 `migrate` 해 주세요** (`feature/inbody-detail`, 아래 작업 기록)
  - 인바디 점수와 부위별 근육 분석을 읽어 오고 체성분 기록 화면을 바꿔 달라는 요청이 있어서, 미리 얘기한 대로 제가 끝까지 하고 여기 남깁니다.
  - **바뀐 성민님 파일:** `bodymetrics`(모델, 마이그레이션 `0002`, serializer, services, views, urls, tests), `ai/prompts.py`(인바디 규칙 8~10번), `ai/inbody_response.schema.json`(새 항목은 `required`에 넣지 않아 예전 응답도 통과), `seed_demo.py`(체성분 튜플에 점수와 부위별 값), `docs/demo/inbody_sample.png`(점수와 부위별 표 추가, "데모용 예시" 문구 유지), `docs/api-samples/body/*.json`. README "AI 인바디 분석 (최성민)" 3~5번 문장도 고쳤으니 표현을 확인해 주세요.
  - **할 일:** pull한 뒤 `FitLoop/backend`에서 `python manage.py migrate`(열 두 개 추가, 기존 기록은 비어 있음). 데모 기록에 점수·부위별 값을 넣으려면 `seed_demo --reset`.
  - **그대로인 것:** 대시보드 체성분 카드(`BODY_CHARTS`)는 바꾸지 않았다. `ChartCanvas`에 점 위에 값을 적는 `point-labels` 옵션을 넣었고 기본은 꺼져 있다.
- [ ] **Y-12. 오늘의 운동 화면을 다듬었어요 (화면만, API·데이터 변경 없음)** (`feature/today-ui`, 아래 작업 기록)
  - **바뀐 성민님 파일:** `TodayWorkoutView.vue`(배치와 스타일, 불러오기·시작 로직은 그대로), `components/workout/ExerciseImageGallery.vue`(사진 틀을 3:2로 맞추고 글씨를 사진 바로 아래로). 갤러리는 운동 수행 화면(`ExerciseLogCard`)에도 쓰여서 그 화면 사진도 위아래 빈칸 없이 보인다. 이 두 파일을 고치고 있었다면 알려 주세요.
- [ ] **Y-13. 모든 화면 위쪽 메뉴를 내비게이션 바로 바꿨어요 (확인만, 할 일 없음)** (`feature/nav-ui`, 아래 작업 기록)
  - **바뀐 파일:** `App.vue` 하나. 성민님 화면 파일은 그대로다. 다만 `body`의 브라우저 기본 여백(8px)을 없앴고 스크롤바 자리를 항상 잡아 두게 해서, 모든 화면이 위아래·좌우로 몇 px씩 달라 보일 수 있다. 화면이 어색해진 곳이 있으면 알려 주세요.
  - **메뉴 선택 표시:** 주소 앞부분으로 정한다. `/workout/...`(운동 수행 화면 포함)은 "오늘의 운동", `/plans/...`는 "플랜", `/body-compositions/...`는 "인바디"가 파랗게 표시된다. 새 화면을 만들면 `App.vue`의 `MENU`에 주소를 맞춰 주세요.

### 작업 기록

- **2026-12-22** (`feature/nav-ui`, 위쪽 메뉴를 내비게이션 바로 변경)
  - `App.vue`: 글자 링크와 `|` 구분자를 흰색 바(높이 64px, 아래 테두리, 스크롤해도 위에 고정)로 바꿨다. 왼쪽에 FitLoop 로고(파란 네모 안의 순환 화살표)와 글자, 가운데 메뉴 7개, 오른쪽에 닉네임 첫 글자 동그라미와 "로그아웃" 버튼. 바의 좌우 끝을 본문(900px)과 맞췄다.
  - 메뉴는 둥근 칸 버튼 모양이다. 마우스를 올리면 회색, 지금 있는 화면은 연한 파란 칸에 파란 글씨(`aria-current="page"`). 키보드로 옮기면 파란 테두리가 보인다.
  - 로그아웃 상태에서는 로고와 "로그인"(테두리 버튼), "회원가입"(파란 버튼)만 보인다.
  - 좁은 화면(880px 이하): 메뉴가 둘째 줄로 내려가 옆으로 밀어서 본다. 선택된 메뉴가 가려져 있으면 보이는 곳으로 당겨 온다. 480px 이하에서는 닉네임 글자를 숨기고 첫 글자 동그라미만 남긴다.
  - 로그아웃 처리(토큰 삭제, 인바디 분석값 비우기, 로그인 화면 이동)는 그대로다. 백엔드 변경 없음. `npm run build` 통과. 브라우저에서 홈·플랜·오늘의 운동·인바디·커뮤니티(넓은 화면, 800px, 390px)와 로그인·회원가입 화면을 확인했고 콘솔 오류는 없었다.

- **2026-12-22** (`feature/today-ui`, 오늘의 운동 화면 다듬기, 발표 준비용 정리)
  - 오늘의 운동(`/workout/today`): 위쪽 요약을 연한 파란 칸으로 바꾸고 종목 수·전체 세트·예상 시간을 숫자로 보여 준다. 운동은 순서대로 하므로 왼쪽에 번호와 이어진 선을 두었다(선택 운동은 점선 번호). 근육·기구는 태그로, 휴식은 "2분"처럼 적는다. "자세 설명 보기"는 밑줄 링크에서 아이콘이 있는 버튼으로 바꿨다. 오른쪽 설명은 사진 높이의 가운데에 오고, 설명 칸을 글씨 폭(170px)에 맞춰 카드가 내용에 꼭 맞도록 이 화면만 폭을 870px로 썼다. 위쪽 요약은 날짜 → 제목과 버튼 → 숫자 세 칸 순서로 글씨 크기를 나눴다.
  - 사진: `ExerciseImage`에 `ratio` 옵션을 넣어(기본값은 예전과 같음) 갤러리 사진을 3:2 틀에 꽉 채웠다. "시작 자세"·"종료 자세" 글씨가 사진 바로 아래에 붙는다. 폰 너비(390px)에서도 사진 두 장이 나란히 나온다.
  - 이 문서 3번 맨 위에 "발표 준비용 정리"(맡은 기능, 설계 이유, 숫자, 트러블슈팅, 시연 주의, 예상 질문)를 넣었다.
  - 백엔드 변경 없음. `npm run build` 통과. 브라우저에서 오늘의 운동(넓은 화면·390px)과 운동 수행 화면을 확인했다.

- **2026-12-22** (`feature/inbody-detail`, 인바디 점수·부위별 근육, 변화 그래프, 기록 삭제)
  - 저장 항목: `inbody_score`(0~120, 근육이 많으면 100을 넘는다), `segmental_muscle`(몸통·왼팔·오른팔·왼다리·오른다리마다 `kg`과 `UNDER`/`NORMAL`/`OVER`). 저장 API는 모르는 부위·등급과 범위 밖 kg(몸통 5~80, 팔 0.3~15, 다리 1~40)을 400으로 거절하고, 비운 부위는 null로 맞춘다.
  - 삭제: `DELETE /api/body-compositions/{id}/`. 본인 기록만 지워지고 다른 사람 기록은 404.
  - AI: 프롬프트에 점수와 부위별 근육 규칙을 넣었다(부위별 체지방 분석과 헷갈리지 않기). "표준 이하", "Over" 같은 말도 등급으로 맞추고, 모르는 말이면 비우고 안내한다. 새 예시 이미지로 GMS를 한 번 호출해 점수 79와 다섯 부위 kg·등급이 모두 맞게 읽히는 것을 확인했다(확신도 99%).
  - 화면(`/body-compositions`): 변화 카드 6개(▲▼, 점수·골격근량은 오르면, 체지방은 내리면 "좋아졌어요", 체중·BMI는 좋고 나쁨 없음). 카드를 누르면 점마다 값이 적힌 선 그래프. 사람 모양 위 오각형 그래프(이전 기록은 점선)와 등급·근육량·변화 표. 표에서 삭제(확인 창). 확인 화면에 점수와 부위별 입력 추가.
  - 테스트 5개 추가, 193개 통과. `npm run build` 통과. 브라우저에서 직접 입력(부위 일부만) → 꼭짓점 4개 그래프와 안내, 이미지 분석 → 저장 → 오른다리 표준→표준이상 표시, 삭제를 확인했고 테스트로 만든 기록은 지웠다. 로컬 데모 기록 6건에는 seed와 같은 점수·부위별 값을 채웠다(다른 기록은 그대로).

- **2026-12-22** (`fix/spec-gaps`, 명세 점검에서 나온 김유민 담당 항목)
  - 프로필: 집중·통증 부위를 쉼표 입력에서 한글 복수 선택으로 바꾸고, 명세서 3절 면책 전문을 보여 준다. 서버는 모르는 부위(`TAIL` 등)를 400으로 거절하고, `lower_back`·`무릎`처럼 적어도 `lower back`·`KNEE`로 맞춰 저장한다. 통증 설명은 300자까지(AI에 가는 길이와 같음). 기존 데모 프로필 2개는 새 규칙을 통과한다.
  - 운동 목록·상세: 근육·기구를 한글로 보여 주고, 목록에 부위·기구 필터와 "더 보기"(전체 개수 표시)를 넣었다. 상세에는 보조근과 난이도를 더하고, 사진이 없는 운동은 "운동 이미지 없음" 자리를 보여 준다(Must 4).
  - 없는 주소: 404 화면을 만들고, 명세서 주소 `/profile`은 `/onboarding`, `/plans/:id`는 `/plans`로 보낸다. 상세 주소는 숫자 id만 받아서 `/community/abc/edit`가 새 글 화면으로 열리던 문제도 고쳤다. 남의 후기 수정 주소로 들어오면 폼 대신 안내만 보여 준다.
  - 피드: 작성자 이름 옆에 "🔥 N회 연속" 배지(명세서 5절 목업). 게시물 응답에 `author_streak` 추가(Y-10 샘플).
  - **공통 파일 3곳 수정:** `config/settings.py`에 `EXCEPTION_HANDLER`를 넣어 `get_object_or_404`의 영어 문구("No Exercise matches the given query.")를 "요청한 항목을 찾을 수 없습니다."로 바꾼다. 직접 적은 404 문구는 그대로다. `router/index.js`는 위 주소 정리(`/workout/sessions/:id`도 숫자만). `WorkoutSessionView.vue`는 내가 넣었던 `actions` 슬롯 줄만 고쳤다: 통증을 저장한 종목은 "통증(무릎)을 기록했어요"와 파란 "통증에 맞는 대체 운동 보기" 버튼이 나온다.
  - 점검 목록에서 뺀 것: 후기 작성 화면의 "게시하기"는 원래 완료 운동이 없으면 꺼져 있었다(내가 잘못 봄). 레그 프레스 + 무릎 통증의 Flutter Kicks는 이 데이터에서 벤치에 엎드려 하는 엉덩이 운동이라 맞는 후보다.
  - 테스트 5개 추가(프로필 3, 없는 운동 1, 연속 배지 1), 188개 통과. `npm run build` 통과. 브라우저에서 프로필 저장·다시 불러오기, 필터와 더 보기(48개), 사진 없는 상세, 404 주소들, 통증 저장 → 대체 창(통증·무릎 선택됨), 피드 배지를 확인했고 데모 데이터는 `--reset`으로 되돌렸다.

- **2026-12-21** (`fix/dashboard-spacing`, S-13과 대체 후보 한글 이름)
  - S-13: 대시보드 체성분의 값과 증감 사이를 띄웠다.
  - 대체 후보 영어 이름: 데모 계정 두 플랜의 운동 전부를 기구 없음·선호·부위별 통증(8개)으로 바꿔 보니 영어 이름 후보가 45개 나왔다. 모두 `exercises/names_ko.py`에 넣고 데이터 마이그레이션 `exercises 0003`으로 반영했다(Y-9). 다시 돌려 보니 영어 이름 후보 0개. 한글 이름 중복을 막는 테스트를 추가했다.
  - README(한글 이름 121개, 테스트 183개)와 TROUBLESHOOTING 3번을 고쳤다. 공통 파일 변경은 없다. 테스트 183개 통과, `npm run build` 통과.

- **2026-12-21** (`fix/scenario-feedback`, 시나리오 피드백 반영과 로그인 화면)
  - 피드백 1 "통증(무릎)에 스쿼트가 나옴": 대체 운동에서만 규칙을 엄격하게 했다. 통증으로 바꿀 때는 그 부위에 부담을 주는 근육이 주동근인 운동을 난이도와 관계없이 빼고, 원래 운동의 주동근이 다 빠지면 보조근(허리·복근 제외)으로 대신 채운다. 데모 계정에서 바벨 스쿼트 + 무릎 → 스티프 레그 데드리프트, 레그 컬, 글루트 킥백 등. 공통 `is_risky`(AI 루틴용)는 고치지 않았다. 테스트 2개 추가, 명세서 12절, README, TROUBLESHOOTING 9번 반영.
  - 피드백 2 "데모 데이터는 만든 날에만 오늘의 운동": README 데모 데이터 설명을 "실행한 날에만 준비되니 시연 날 아침에 `--reset`"으로 고쳤다. 발표 당일 아침에 `python manage.py seed_demo --password "..." --reset`.
  - 피드백 3 README GIF와 좋아요 API 표기는 성민님이 고친다고 해서 건드리지 않았다.
  - 로그인·회원가입 화면: 가운데 카드로 다듬고(`components/auth/AuthCard.vue`), 회원가입 오류를 JSON 대신 칸마다 문장으로 보여 준다. 가입하면 로그인 화면에 "가입했어요"가 나온다.
  - **공통 파일 `api/http.js` 1곳 수정:** 틀린 비밀번호로 로그인하면 401을 "토큰 만료"로 보고 페이지를 새로고침해서, 로그인 실패 문구가 한 번도 보이지 않았다. `/auth/token/` 요청의 401은 새로고침하지 않게 했다. 토큰 만료 처리는 그대로다.
  - 전에 넣은 댓글 수정 테스트가 Windows에서 가끔 실패해서(작성·수정 시각이 같게 찍힘) 작성 시각을 1분 앞으로 옮겨 고쳤다. 테스트 181개 통과, `npm run build` 통과, 브라우저에서 로그인 실패·가입 오류·가입 후 로그인까지 확인(확인용 계정은 지움).

- **2026-12-21** (`feature/scenario-gifs`, 전체 시나리오 테스트)
  - `seed_demo --reset` 뒤 README 시연 순서 1~9번을 Chrome에서 실행했다. 9단계 모두 통과, 콘솔 오류 없음. 끝난 뒤 데모 데이터는 다시 `--reset`으로 되돌렸다.
  - 확인한 값: 운동 완료 볼륨 5,160kg(손 계산과 같음), 연속 1회 → 2회, 대시보드 30일 볼륨 24,397kg → 29,557kg, 완료율 83% → 86%. 새 플랜을 만든 뒤에도 연속 2회 유지, 완료율은 새 플랜에 지난 날이 없어 "-".
  - S-9 수정도 화면에서 확인했다(이미 후기를 쓴 운동 안내, 좋아요 버튼 크기, 댓글 "수정됨").
  - README 작동 화면에 `replace.gif`, `dashboard.gif`를 추가하고 마지막 주석을 지웠다. 기존 GIF처럼 헤더 메뉴를 빼고 560px로 줄였다(각 426KB, 144KB).

- **2026-12-21** (`feature/readme`, S-6 README)
  - 주석 6곳 중 5곳을 채우고 주석을 지웠다: 시연 순서(3번 대체 운동, 8번 대시보드), 기능별 구현 4개, 해결한 문제 2줄, 화면·API 표, 데이터 모델(ER 그림과 M:N 설명).
  - 주요 기능 표 상태, 테스트 표(앱별 개수, 모두 179개), 기술(Chart.js), 브랜치 표, 폴더 설명의 담당 앱도 고쳤다.
  - 작동 화면 GIF(대체 운동, 대시보드)는 브라우저 연결 후 `feature/scenario-gifs`에서 추가했다.
  - `docs/TROUBLESHOOTING.md`에 7번(연속 운동이 계속 1일), 8번(쉬는 날과 플랜 없음 구분)을 추가했다.

- **2026-12-21** (`feature/community-fixes`, S-9 커뮤니티 화면 수정)
  - 후기 작성 미리보기에 `is_hold`를 넘겨 플랭크가 "45초"로 나온다.
  - 좋아요 버튼(`LikeButton.vue`)에 `justify-self: start`를 줘 상세 화면에서 늘어나지 않는다.
  - `?session=`의 운동을 고를 수 없으면 `GET /api/sessions/{id}/`의 `is_posted`, `status`로 이유를 안내하고, 다른 운동을 자동으로 고르지 않는다.
  - 고친 파일: `CommunityPostFormView.vue`, `LikeButton.vue`. 백엔드, 공통 파일, 마이그레이션 변경은 없다. 테스트 179개 통과, `npm run build` 통과.

- **2026-12-21** (`feature/community-should`, 심화: 댓글 수정·페이지네이션)
  - 백엔드는 이미 되어 있었다(댓글 `PATCH`는 작성자만, 게시물 목록은 20개씩). 테스트만 9개 추가했다. 페이지 나누기(23개 → 20 + 3, 순서·중복 없음, 쪽마다 좋아요 여부, 없는 쪽 404, 내 후기 탭), 댓글 수정(작성자만, 빈 글·500자 초과 400, 다른 게시물로 옮기기 불가, `PUT` 405).
  - 화면: 수정한 댓글에 "수정됨" 표시, 저장 중에는 버튼을 잠그고 내용이 같으면 요청하지 않는다, Esc로 취소. 목록은 "더 보기"에서 새 글 때문에 밀려 다시 온 글을 빼고, 탭을 바꾼 뒤 늦게 온 응답은 버리고, "N개 중 M개"와 남은 개수를 보여 준다.
  - 고친 파일: `community/tests.py`, `CommentSection.vue`, `CommunityListView.vue`. 공통 파일과 마이그레이션은 없다.

- **2026-12-21** (`feature/dashboard`, 대시보드·연속 운동일)
  - 추가: `dashboard` 앱(모델 없음). `GET /api/dashboard/summary/?period=7d|30d|90d`(기본 30d, 그 외 400).
  - 응답: `period{key,start,end}`, `streak{current,best}`, `this_week{completed_sessions,planned_days}`(월~일), `completed_sessions`, `completion_rate`(0~100 정수, 계획이 없으면 null), `total_volume_kg`, `volume_trend[{date,volume_kg}]`, `one_rm[{exercise{id,name_en,name_ko},best_kg,trend[{date,one_rm_kg}]}]`(기록한 날이 많은 3종목), `muscle_volume[{muscle,volume_kg}]`, `body_composition{history[],latest,change}`(측정일 오름차순, 이전 측정 대비 증감, 한쪽이 비면 null).
  - 계산(명세서 15절): 완료한 세트만, 날짜는 운동을 완료한 한국 날짜. 1RM은 Epley, 버티는 운동(`force == "static"`)은 뺀다. 완료율은 기간 안 운동일의 필수 종목 기준이고, 오늘 아직 안 한 운동은 뺀다. 부위별 볼륨은 주동근 수로 나눠 배분한다.
  - 연속 운동일을 S-11대로 바꿨다(`attendance/services.py`의 `planned_dates`, `current_streak`, `best_streak`). 출석 테스트도 새 규칙으로 고쳤다.
  - 화면: `DashboardView.vue`(오늘의 운동, 핵심 숫자 4개, 볼륨 막대, 1RM 선, 부위별 가로 막대, 체성분 작은 차트 3개, 차트마다 "표로 보기"), `components/dashboard/ChartCanvas.vue`(Chart.js), `api/dashboard.js`. 체성분은 단위가 달라 한 차트에 겹치지 않고 따로 그렸다.
  - 고친 공통 파일: `settings.py`(`dashboard` 1줄), `config/urls.py`(1줄), `package.json`(`chart.js`), `router/index.js`(홈을 대시보드로, `/dashboard` 추가). 테스트 170개 통과(대시보드 8개 추가, 데모 데이터로 만든 기록 포함), `npm run build` 통과.

- **2026-12-21** (`feature/replacements`, 대체 운동)
  - 추가: `replacements` 앱. `ReplacementHistory`(user, workout_day `SET_NULL`, from_exercise, to_exercise, reason, pain_area, created_at), `ReplaceReason`(`NO_EQUIPMENT`/`PAIN`/`PREFERENCE`).
  - API: `GET /api/exercises/{id}/alternatives/?reason=&pain_area=&workout_day_id=`(상위 5개), `POST /api/workout-days/{id}/replace/`(응답은 `PlannedExerciseSerializer`). 주소는 `config/urls.py`에 직접 넣어서 `workouts`·`exercises` 앱의 `urls.py`는 고치지 않았다.
  - 후보 규칙(명세서 12절): 주동근이 하나 이상 겹치는 운동만, 점수 = 주동근 5 + 보조근 2(겹치는 수만큼) + 종류 2 + 동작 방식 1 + 선호 보정(만족도 평균 −3~+2, 자주 뺀 운동 최대 −2). 프로필의 수준·장소, 통증 부위(성민님 `is_risky` 규칙)로 거르고, 기구가 없어서 바꿀 때는 같은 기구를 뺀다. 점수가 같으면 `COMMON_EXERCISES`, 사진 있는 운동이 먼저다.
  - 교체: id·순서는 그대로, 여러 번 바꿔도 `replaced_from`은 처음 계획한 운동, 원래 운동으로 되돌리면 `null`. 완료한 날, 같은 운동, 그날 이미 있는 운동은 400. `ExercisePreference`의 `replace_out_count`, `replace_in_count`도 올린다.
  - 화면: `components/workout/ReplaceExerciseModal.vue`(사유 선택, 통증 부위, 후보 사진·이름, 안전 문구), `api/replacements.js`.
  - 고친 공통 파일: `settings.py`(`replacements` 1줄), `config/urls.py`(2줄). 테스트 160개 통과(대체 운동 13개 추가), `npm run build` 통과. 실제 서버에서 로그인 → 후보 조회 → 교체 → 세션 새로고침을 API로 확인했다(바벨 스쿼트, 기구 없음 → 덤벨 스쿼트 등).

- **2026-12-21** (`feature/attendance`, 출석·연속 운동일)
  - 추가: `attendance` 앱. `Attendance`(user, date, workout_day `SET_NULL`, achieved_at, `unique(user, date)`), `services.py`의 `record_attendance`, `current_streak`, `best_streak`, `required_exercises_done`.
  - 출석 인정: 그날의 필수 종목(`is_required=True`)마다, 완료한 세션에 같은 `planned_exercise_id`와 `exercise_id`의 기록이 있고 완료한 세트가 하나 이상 있어야 한다. 교체 전 운동의 기록은 세지 않는다.
  - 연속 운동일: 오늘 출석했으면 오늘부터, 아니면 어제부터 거꾸로 센다(명세서 14절). 날짜는 `timezone.localdate()`(Asia/Seoul). `best_streak`는 대시보드에서 쓴다.
  - 응답 형식은 샘플 `workouts/session_complete.json`의 `attendance`와 같다. 따로 만든 API는 없다.
  - 고친 공통 파일: `settings.py`(`attendance` 1줄). 마이그레이션 `attendance 0001`.
  - 테스트 147개 통과(출석 11개 추가, 운동 완료 API를 실제로 거쳐 확인).

- **2026-12-21** (`feature/docs-troubleshooting`, 트러블슈팅 정리)
  - `docs/TROUBLESHOOTING.md` 추가: 발표의 트러블슈팅용으로 김유민이 겪은 문제 6개를 문제, 원인, 해결, 배운 점 순서로 정리했다(머지 요청 대상 실수와 revert 시험 결과, 마이그레이션 누락, 한글 운동명, 프로필 덮어쓰기, 플랭크 표시, 공유 문서 충돌).
  - `README.md` "해결한 문제" 표에 위 내용을 한 줄씩 추가하고 상세 문서 링크를 달았다. 대체 운동, 출석, 대시보드 문제는 끝난 뒤 더 넣을 예정이라 주석은 남겼다.
  - 코드와 마이그레이션 변경은 없다.

- **2026-12-21** (`feature/community`, 한글 운동명)
  - `exercises/names_ko.py`에 `COMMON_EXERCISES` 76개의 한글 이름(`external_id` 기준)을 넣었다. 테스트가 `COMMON_EXERCISES`를 모두 덮는지 확인하므로, 목록에 운동을 추가하면 여기에도 이름을 넣어야 한다.
  - 반영 경로는 세 가지다. 데이터 마이그레이션 `0002_fill_names_ko`(기존 DB), `import_exercises`(새로 import할 때 자동), `python manage.py apply_names_ko`(이름을 고친 뒤 다시 반영할 때).
  - 테스트 129개 통과.

- **2026-12-21** (`feature/community`, 프로필 불러오기)
  - `OnboardingView.vue`: 기존 프로필 값을 불러와 채우고 제목을 "운동 프로필 수정"으로 바꾼다. 이미 동의한 사용자는 면책 체크 대신 동의 날짜를 보여 준다.

- **2026-12-21** (`feature/community`, 로그아웃)
  - `App.vue` 헤더: 로그인 상태면 메뉴, 닉네임, 로그아웃 버튼을 보여 주고, 로그아웃 상태면 로그인·회원가입 링크만 보여 준다. 로그아웃할 때 인바디 분석 임시값(`bodyMetrics` store의 `draft`)도 비운다.

- **2026-12-21** (`feature/community`)
  - 추가: `community` 앱. `CommunityPost`(`workout_session`은 OneToOneField, `SET_NULL`, related_name `community_post`), `PostLike`(User M:N Post, `UniqueConstraint`), `Comment`. 성민님 `posted_session_ids`와 `?unposted=true`가 그대로 동작하는 것을 테스트로 확인했다.
  - API: `GET/POST /api/community/posts/`(20개 페이지, `?mine=true`), `GET/PATCH/DELETE /api/community/posts/{id}/`, `PUT/DELETE .../like/`(응답 `{"post_id", "is_liked", "like_count"}`), `GET/POST .../comments/`(배열), `PATCH/DELETE /api/community/comments/{id}/`.
  - 게시물 응답: `id, author(UserSummary), workout_session_id, title, content, show_set_details, routine_snapshot, like_count, comment_count, is_liked, created_at, updated_at`.
  - `routine_snapshot`: `session_id, workout_date, title, duration_minutes, exercise_count, completed_sets, total_volume_kg, exercises[{exercise_id, name_en, name_ko, image_url, is_hold, completed_sets, volume_kg, sets[{set_number, weight_kg, reps}]}]`. 완료 세트만 센다. `show_set_details=false`면 `sets`는 `null`.
  - 화면: `/community`, `/community/new`(`?session=`), `/community/:id`, `/community/:id/edit`. 메뉴에 "커뮤니티" 추가.
  - 고친 공통 파일: `settings.py`(`community`), `config/urls.py`(1줄), `router/index.js`(4줄), `App.vue`(메뉴 1개). develop 병합 충돌은 양쪽 줄을 모두 살렸다.
  - 전체 테스트 127개 통과(성민님 105 + 커뮤니티 22), `npm run build` 통과.
