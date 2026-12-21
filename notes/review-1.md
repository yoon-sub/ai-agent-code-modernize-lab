# 문제 1 코드 리뷰 — review-diff (수정 대화를 모르는 Explore 서브에이전트)

기준: `git diff baseline-1`(커밋 전 작업 트리) · `check.py 1` 출력 · `CLAUDE.md` 「공통 규칙」

**결론: 필수 수정 없음.** 바뀐 앱 파일은 승인한 2개뿐이고, 회귀 7개 · 재현 1개가 모두 통과했다.

## 확인 결과

| 구분 | 항목 | 결과 | 근거 |
|---|---|---|---|
| 범위 | 바뀐 앱 파일이 「수정 파일」 안에만 있나 | 지킴 | `git status`: `catalog/models.py` · `catalog/views.py` 뿐 — `harness/CONTRACT-1.md` 「수정 파일」 줄과 같다 |
| 범위 | 테스트 · 검증 도구 · seed · 템플릿 · shop_views · reservations · bakery | 그대로 | `git diff baseline-1 --stat -- harness catalog/tests reservations docs templates catalog/seeding.py bakery catalog/shop_views.py` 0줄 |
| 기능 | 영향 범위 | 빈틈 없음 | `[영향 범위] 바꿀 코드 8곳 → 영향을 받는 기능 7개 · 그중 테스트가 없는 기능 0개` |
| 기능 | 회귀 테스트 | 통과 | `[회귀 테스트] 7개 중 7개 통과` |
| 기능 | 상품 상세의 별점(함께 영향받는 화면) | 통과 | 별점 기능 `(R5 · 테스트 2개)` 통과. 상세는 붙은 값이 없어 `models.py` 원래 조회로 간다 |
| 기능 | 테스트 데이터에 맞춘 분기 · 상수 | 없음 | `views.py`는 일반적인 서브쿼리와 Prefetch, `models.py`는 붙은 값이 있는지(hasattr)로만 가른다 |
| 기능 | 제약 1(페이지 나누기 없음) · 제약 2(결과 저장 없음) | 지킴 | 슬라이싱 · 캐시 없음. 매 요청 서브쿼리를 다시 실행 — 「재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다」 통과 |
| 기능 | 재고와 리뷰 JOIN으로 값이 부풀려지는 문제 | 없음 | 재고 합계 · 리뷰 합계 · 리뷰 수를 각각 서브쿼리로 붙이고 `Coalesce(…, 0)` |
| 기능 | 업무 규칙 계산이 한 곳에 있나 | 모델 한 곳 | 반올림(ROUND_HALF_UP) · 「외 N개」 · 「리뷰 없음」은 `models.py`에만 있다 |
| 완료 | 재현 테스트 | 통과 | `[재현 테스트] 1개 중 1개 통과` — 목록을 여는 쿼리 수가 상품 수와 무관하다 (G1) |
| 완료 | 「상품이 늘어도 시간이 늘지 않는다」 | 리뷰 때는 못 봄 | `--label after` 측정은 커밋 뒤 5단계에서 한다 |

## 지적

필수 수정: 없음

참고:

| 파일:줄 | 내용 | 할 일 |
|---|---|---|
| (명령) | 시간 비교와 `[범위]` 줄은 `--label after`에서만 나온다 | 커밋 뒤 `check.py 1 --label after`로 확인한다 |
| catalog/models.py:76-77 | `visible_review_count`가 있는지만 보고 `visible_review_sum`도 함께 읽는다. 지금은 `views.py`가 둘을 늘 같이 붙여 문제없다 | 나중에 하나만 붙이는 곳이 생기면 AttributeError — 지금은 고칠 필요 없음 |
