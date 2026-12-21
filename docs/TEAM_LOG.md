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
| 커뮤니티 | 김유민 | 완료 (후기·좋아요·댓글, 아래 Y-1 남음) |
| 대체 운동, 출석·Streak | 김유민 | develop에 없음 |
| 대시보드 | 김유민 | develop에 없음 |
| README, 데모 데이터 | 최성민 | 완료 (유민님 기능 부분은 S-6 필요) |
| 전체 통합 테스트, master 병합 | 공동 | 12/22 마감 전 |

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
- [ ] **S-6. README에 유민님 기능 채우기.** 기능이 끝나면 루트 `README.md`에서 "주요 기능" 표의 상태를 고치고, "화면과 API" 표와 "데이터 모델" 그림에 커뮤니티, 대체 운동, 출석, 대시보드를 추가한다.
- [ ] **S-7. 출석 모델을 올리면 알려주기.** 데모 데이터에는 출석 기록이 없어서 연속 운동일이 0으로 나온다. `Attendance`가 develop에 올라오면 최성민이 `seed_demo`에 추가한다.

### 유민님 기능과 연결되는 곳

이름만 맞추면 우리 쪽 코드가 자동으로 연결되므로 `workouts` 앱을 고칠 필요가 없다.

- **출석:** `attendance/services.py`에 `record_attendance(user, workout_day)`를 만들면 운동 완료 API가 호출하고, 반환값을 응답의 `attendance`에 그대로 넣는다. 형식은 `{"date", "created", "current_streak"}`이다. `current_streak`은 완료 화면에 표시한다.
- **출석 인정 조건:** 필수 종목(`is_required=True`)을 모두 했는지 볼 때 `ExerciseLog`의 `planned_exercise_id`뿐 아니라 `exercise_id`도 계획과 같은지 확인한다. 운동을 교체해도 계획 id가 그대로라서, 교체 전 기록을 완료로 셀 수 있다.
- **대체 운동 버튼:** `src/components/workout/ExerciseLogCard.vue`에 `actions` 슬롯이 있다. `WorkoutSessionView.vue`에서 이 슬롯에 버튼을 넣고, 교체가 끝나면 같은 파일의 `load()`를 부른다.
- **교체 API:** `PlannedExercise.exercise`를 새 운동으로 바꾸고 `replaced_from`에 원래 운동을 넣는다. 응답에 `workouts.serializers.PlannedExerciseSerializer`를 쓰면 샘플과 같은 모양이 된다.
- **커뮤니티:** 앱 이름은 `community`, 모델은 `CommunityPost`, 필드는 `workout_session`이어야 한다. 이 이름으로 이미 후기를 쓴 세션을 찾아 `?unposted=true` 목록에서 뺀다.
- **대시보드:** 플랭크처럼 버티는 운동(`exercise.force == "static"`)은 `SetLog.reps`가 횟수가 아니라 초다. 예상 1RM 계산에서는 뺀다.

### 작업 기록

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

### 요청

- [ ] **Y-1. 운동 완료 화면에 "후기 쓰기" 링크.** `WorkoutSessionView.vue`의 완료 메시지(연속 운동 일수 표시) 근처에 `<RouterLink :to="`/community/new?session=${session.id}`">후기 쓰기</RouterLink>`를 넣어 주세요. 쿼리의 세션이 작성 화면에서 자동으로 선택된다.
- [ ] **Y-2. 커뮤니티 샘플 JSON.** 응답 형식은 아래 작업 기록에 적었다. `docs/api-samples/community/`에 넣어 주세요(샘플은 최성민 관리 규칙).
- [ ] **Y-3. pull한 뒤 마이그레이션 실행.** `exercises 0002_fill_names_ko`가 이미 import한 운동 데이터에 한글 이름 76개를 채운다. `FitLoop/backend`에서 `python manage.py migrate`를 실행한다.

### 작업 기록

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
