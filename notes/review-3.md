# 문제 3 코드 리뷰

## 1. review-diff (fix-issue 안에서 — 수정 대화를 모르는 Explore 포크)

기준: `git diff fixed-2`(커밋 전 작업 트리) · `check.py 3` 출력 · `CLAUDE.md` 「공통 규칙」

**결론: 필수 수정 없음.** 바뀐 파일은 「수정 파일」 `reservations/views.py` 하나이고, 지킬 기능 7개와 재현 테스트 2개가 모두 통과했다.

| 구분 | 항목 | 결과 | 근거 |
|---|---|---|---|
| 범위 | 바뀐 파일 | 「수정 파일」 하나만 | `git diff fixed-2 --stat`: `reservations/views.py`만 |
| 범위 | 테스트 · 검증 도구 · 제공 테스트 도구 · seed · 건드리지 않을 파일 | 그대로 | diff에 `reservations/tests` · `harness` · `status.py` · `models.py` · 템플릿 · `settings.py`가 없음 |
| 기능 | 영향 범위 | 빈틈 없음 | `[영향 범위] 바꿀 코드 12곳 → 영향을 받는 기능 9개 · 그중 테스트가 없는 기능 0개` |
| 기능 | 지킬 기능 | 모두 통과 | `[회귀 테스트] 7개 중 7개 통과` · `test_3_ids.py 3개 중 3개 통과` |
| 기능 | 테스트 데이터에 맞춘 분기 · 상수 | 없음 | `views.py:51` `pickup_date.weekday()`를 매장 설정과 비교(둘 다 0 = 월요일), `:66-69` 어떤 날짜에도 맞는 서울 하루 범위 |
| 기능 | 제약 1 · 2 · 3 | 지킴 | elif 순서 그대로, 문구 · 저장 · 알림 코드는 diff에 없음 |
| 기능 | 서울 날짜 기준 | 맞음 | `make_aware`가 서울 00:00으로 경계를 잡고, 「예약 현황」 표(`status.py:25`)와 같은 하루로 묶음 |
| 완료 | 휴무 요일 · 하루 한도 | 규칙과 같음 | `통과 … (C1 · 테스트 2개)` · `통과 … (C2 · 테스트 3개)` — 서울 08:00 경계 · 다른 날 예약 포함 |

필수 수정: 없음

참고:

| 위치 | 내용 | 할 일 |
|---|---|---|
| `reservations/views.py` | git의 「LF will be replaced by CRLF」 경고 — diff는 8줄뿐이라 줄 끝 전체가 바뀐 것은 아님 | 없음 |
| `reservations/views.py:65-67` | 서울 00:00 경계는 서머타임이 없다는 전제에서 맞음(지금 Asia/Seoul은 서머타임 없음) | 없음(알아 두기) |
| `notes/FEATURE_MAP.md` | 코드 칸이 이미 `reservations/views.py:reservation_new`라 바꿀 줄 없음 | 없음 |

메인 대화 확인: 수정 뒤 `mutate.py 3` — 고친 뒤 코드에서도 6개 중 6개 잡았다. `check.py all` — 문제 1 · 2 · 3 모두 통과.

## 2. 두 번째 리뷰 — code-review (문제 3 담당, Standards · Spec 두 축)

범위: `git diff fixed-2..HEAD` (커밋 `e097d77 문제 3 수정`) · Spec = `docs/request-3.md` · `docs/rules-3.md` · `harness/CONTRACT-3.md` · Standards = `CLAUDE.md` + smell baseline

### Standards

- 확실한 위반 없음. 앱 코드는 「수정 파일」 `reservations/views.py`에서만 바뀌었고, `harness` · `reservations/tests` · `catalog`는 diff에 없다. 테스트 값에 맞춘 분기 · 상수가 없고 `git diff --check`도 깨끗하다.
- 냄새(판단일 뿐 위반 아님) 2개:
  - possible Duplicated Code: `make_aware(combine(날짜, time.min))` 꼴이 `:66-67`에 두 번, `:42`에 한 번 나온다.
  - possible Duplicated Code: 「서울 날짜 하루」를 `status.py:25`는 `localtime(...).date()`로, `views.py:66-69`는 범위 쿼리로 센다. 지금은 결과가 같지만 따로 바뀌면 표와 판단이 어긋날 수 있다. status.py는 추천안에서 「건드리지 않을 파일」이라 지금 합칠 일은 아니다.

### Spec

- RP1 휴무 요일: `:51` `weekday()`(0 = 월요일)와 `models.py`의 `closed_weekday` 규약(0=월 … 6=일)이 맞다. E2(12-07 월) 거절 · E3(12-06 일) 받음.
- RP6 하루 한도: `TIME_ZONE = "Asia/Seoul"` · `USE_TZ = True`, `timezone.activate` 없음 → 경계는 서울 00:00. UTC로 전날에 저장되는 서울 08:00 예약도 포함된다. E8(10 + 3 > 12) 거절 · E9(10 + 2 = 12) 받음. 같은 시각 예약도 범위 안이라 RP6 유지, 다른 날은 세지 않는다.
- 제약 1 · 2 · 3: elif 순서(RP5 → RP4 → RP1 → RP2 → RP3 → RP6) 그대로, 문구 · 숫자 · 저장 · 알림 코드는 diff에 없다.
- 빠진 요구사항 없음 · 범위를 넘은 동작 없음.

필수 수정: 없음

참고:

| 파일:줄 | 내용 | 할 일 |
|---|---|---|
| `reservations/views.py:66-67` (· `:42`) | possible Duplicated Code — 하루 시작 시각 만드는 꼴 반복 | 없음. 다시 쓸 일이 생기면 작은 도우미로 묶을지 판단 |
| `reservations/views.py:66-69` ↔ `reservations/status.py:25` | possible Duplicated Code — 「서울 날짜 하루」를 두 방식으로 센다 | 없음. 다음에 status.py를 고칠 때 하나로 묶을지 판단 |
| `reservations/views.py:66-67` | 서머타임이 없다는 전제의 경계 | 없음(알아 두기) |

요약: Standards 위반 0 · 냄새 2(가장 큰 것: views와 status가 「서울 하루」를 따로 셈) · Spec 지적 0.
