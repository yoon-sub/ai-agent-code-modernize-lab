# 문제 2 코드 리뷰

## 1. review-diff (fix-issue 안에서 — 수정 대화를 모르는 Explore 포크)

기준: `git diff baseline-2`(커밋 전 작업 트리) · `check.py 2` 출력 · `CLAUDE.md` 「공통 규칙」

**결론: 필수 수정 없음.** 바뀐 파일 4개는 모두 「수정 파일」 안에 있고, 회귀 4/4 · 재현 3/3이 통과했다.

| 구분 | 항목 | 결과 | 근거 |
|---|---|---|---|
| 범위 | 바뀐 파일이 「수정 파일」 안에만 있나 | 맞음 | 수정 `catalog/shop_views.py` · `catalog/templatetags/member.py` · `templates/partials/header_extra.html`, 새 파일 `catalog/pricing.py` — 검증 기준 「수정 파일」 4개와 같음 |
| 범위 | 테스트 · 검증 도구 · 제공 테스트 도구 · seed · `bakery/settings.py` | 그대로 | 작업 트리 diff에 위 4개 말고는 없음 |
| 기능 | 영향 범위 기능의 회귀 테스트 | 통과 | `[회귀 테스트] 4개 중 4개 통과` · `[영향 범위] … 테스트가 없는 기능 0개` |
| 기능 | 테스트 데이터에 맞춘 분기 · 상수 | 없음 | `pricing.py`는 어떤 정가에도 같은 정수식과 10원 미만 버림. `if not rate: return price`는 규칙 P1을 옮긴 것 |
| 기능 | 제약 1 · 2 | 지킴 | 설정을 읽는 곳은 `pricing.py` 하나. `0.9` · `ROUND_HALF_UP` · 「10%」가 빠짐 |
| 기능 | 제약 3 · 4 | 지킴 | `bakery/settings.py` 그대로, 배너 문장 · id와 금액 템플릿 4개 그대로 |
| 요청 | 다섯 화면이 같고 설정 한 곳만 바꾸면 따라가나 | 끝냄 | `[재현 테스트] 3개 중 3개 통과` · `test_2_ids.py 3개 중 3개 통과` |
| 매핑 | 새 파일이 매핑에 있나 | 있음 | `catalog/pricing.py 「공용」`, F-PRICING 행들이 가리킴 |

필수 수정: 없음

참고:

| 위치 | 내용 | 할 일 |
|---|---|---|
| `templates/partials/header_extra.html:1` | 「공용」 파일이라 선별 규칙대로면 전체 테스트를 돌려야 한다. 리뷰어는 `check.py 2`만 돌렸다 | 메인 대화 확인: 배너를 고친 직후 `manage.py test` 전체를 돌렸다 — 40개 중 34개 통과, 실패 6건은 모두 `reservations/tests/test_3_problem.py`(문제 3 재현 테스트, 아직 고치기 전)이고 F-COMMON-002 예약 화면 열림 테스트는 통과. 커밋 뒤 `check.py all`로 다시 본다 |
| `catalog/pricing.py:12` | 설정에 없는 등급이면 KeyError — `set_tier`가 TIERS 안의 등급만 저장해 지금은 들어오지 않음. 원래 있던 동작 | 없음(등급을 늘릴 때 설정에도 함께 넣는다) |

## 2. 두 번째 리뷰 — code-review (문제 2 담당, Standards · Spec 두 축)

범위: `git diff baseline-2..fixed-2` (커밋 `c18f9b6 문제 2 수정`) · Spec = `docs/request-2.md` · `docs/rules-2.md` · `harness/CONTRACT-2.md` · Standards = `CLAUDE.md` + smell baseline

### Standards

- 확실한 위반 없음. 바뀐 앱 파일 4개 = 「수정 파일」 4개, `catalog/tests` · `reservations/tests` · `harness` · `docs` · `bakery`는 diff에 없다. 매핑에 `catalog/pricing.py 「공용」`이 있고 F-PRICING 행이 새 함수를 가리킨다.
- `pricing.py:21-22` `if not rate: return price`는 테스트 값 분기가 아니라 P1을 옮긴 것(없으면 2,995원이 2,990원으로 잘린다).
- 냄새(판단일 뿐 위반 아님) 2개:
  - possible Middle Man: `member.py:16-24`의 두 필터는 `pricing`에 넘기기만 한다 — 템플릿에서 쓰려면 필터 등록이 필요하므로 정당.
  - possible Primitive Obsession: 등급을 문자열로 비교(`shop_views.py:18` `tier != "basic"`, `header_extra.html:11` `member_tier == "gold"`) — 원래 있던 코드.

### Spec

- 빠진 요구사항 없음: 상세 · 장바구니 · 주문 · 목록이 모두 `pricing.member_price`를, 배너가 `discount_rate`를 부른다.
- P2 10원 미만 버림은 정수식(4,350 → 3,910, 15%면 3,690), `ROUND_HALF_UP` · `* 0.9` 삭제. P3 식 그대로, P4 배너는 설정값.
- 제약 1: `settings.MEMBER_DISCOUNT_RATES`는 `pricing.py:12` 한 곳. 제약 2: `0.9` · `10%` 리터럴 0곳. 제약 3 · 4: settings · `won` 형식 · 배너 문장과 id 그대로.
- 범위를 넘은 동작 없음(할인율 0이면 등급과 관계없이 정가 — 지금 설정에서는 일반 등급뿐이라 P1과 같다).

필수 수정: 없음

참고:

| 파일:줄 | 내용 | 할 일 |
|---|---|---|
| `catalog/templatetags/member.py:16-24` | possible Middle Man — 필터가 넘기기만 함, 템플릿 등록에 필요 | 없음(유지) |
| `catalog/shop_views.py:18` · `templates/partials/header_extra.html:11` | possible Primitive Obsession — 등급 문자열 비교, 원래 있던 코드 | 등급을 늘릴 때 한곳에 모아 정의할지 검토 |
| `catalog/pricing.py:21-22` | 할인율 0이면 정가 — 기준이 등급이 아니라 할인율 값 | 없음(일반 등급 할인율이 0이 아니게 바뀌면 다시 본다) |

요약: Standards 위반 0 · 냄새 2(가장 큰 것: member.py 필터의 Middle Man, 정당) · Spec 지적 0.
