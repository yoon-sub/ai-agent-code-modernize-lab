# 문제 1 원인 분석 — 상품 목록이 점점 느려진다

읽은 것: `docs/request-1.md` · `docs/rules-1.md` · `notes/problems.md` 「요청 1」 · `harness/CONTRACT-1.md` 「문제 기록」 재현 표.
코드는 요청 주소 → 뷰 → 템플릿 → 모델 순서로 따라갔다. 이 분석에서는 코드를 고치지 않았다.

## 1. 코드 경로

| 순서 | 위치 | 하는 일 |
|---|---|---|
| 주소 | `catalog/urls.py:9` | `/products/` → `views.product_list` |
| 뷰 | `catalog/views.py:27-40` | 판매 중 상품을 종류 순서 · 이름순으로 고른다(R1 · R2). `?category=`면 그 종류를 한 번 더 조회한다(`views.py:34`) |
| 템플릿 | `templates/catalog/product_list.html:19-28` | 상품마다 한 줄. 한 줄에서 종류 이름 · 재료 · 재고 · 별점을 읽는다 |
| 모델 | `catalog/models.py:51-73` | `ingredient_names` · `stock_total` · `rating_summary`가 **부를 때마다 쿼리를 하나씩** 실행하는 속성이다 |

## 2. 원인 — 상품 한 줄마다 쿼리 5번 (N+1)

| 템플릿 줄 | 읽는 값 | 실행되는 쿼리 | 상품 1개당 |
|---|---|---|---|
| `product_list.html:20` | `product.category.name` | 종류 조회(뷰가 `select_related` 하지 않음) | 1 |
| `product_list.html:23` | `product.ingredient_names` → `models.py:54` | 재료 조회 | 1 |
| `product_list.html:24` | `product.stock_total` → `models.py:61` | 영업 매장 재고 합계 | 1 |
| `product_list.html:27` | `product.rating_summary` **두 번**(`class` 조건 + 표시) → `models.py:68` | 숨김 뺀 리뷰 집계 | 2 |
| 합계 | | | **5** |

화면마다 고정으로 나가는 쿼리: 상품 목록 1 + 종류 필터(`category_nav`, `views.py:9-13`) 1, 종류를 고르면 그 종류 조회 1(`views.py:34`).

| 화면 | 계산 | 측정 | 맞나 |
|---|---|---|---|
| 케이크(20개) | 3 + 20 × 5 = 103 | 103 | 같다 |
| 식빵·하드빵(120개) | 3 + 120 × 5 = 603 | 603 | 같다 |
| 전체(600개) | 2 + 600 × 5 = 3,002 | 3,002 | 같다 |

계산이 세 측정값과 정확히 같으므로 이것을 원인으로 본다. 디버그 바 「쿼리 패턴별로 보기」에서 별점 쿼리가 상품 수의 2배(케이크 40번)로 보이는 것도 같은 원인이다.

## 3. 고칠 방법 두 가지

| | 방법 A — 목록 쿼리에서 한 번에 가져온다 (추천) | 방법 B — 뷰에서 파이썬으로 모아 템플릿에 넘긴다 |
|---|---|---|
| 내용 | 뷰: 종류는 `select_related`, 재료는 이름순 `Prefetch`, 재고 합계 · 리뷰 합계 · 리뷰 수는 **상품별 서브쿼리**로 목록 쿼리에 붙인다. 모델 속성 셋은 붙은 값이 있으면 그 값을 쓰고, 없으면(상세 화면 등) 지금처럼 조회한다 | 뷰에서 재고 · 리뷰 · 재료를 상품 id별로 한 번씩 모아 dict로 만들고, 템플릿이 속성 대신 그 dict를 읽는다 |
| 바꾸는 파일 | `catalog/views.py` · `catalog/models.py` (2개) | `catalog/views.py` · `templates/catalog/product_list.html` (2개) — 단 R3 · R5 계산을 뷰에 한 벌 더 쓴다 |
| 화면 값 | 계산 규칙(R3 · R4 · R5)이 모델 한 곳에 그대로 남는다 | 같은 규칙이 모델(상세 화면)과 뷰(목록)에 두 벌 생겨, 한쪽만 바뀌면 값이 갈린다 |
| 예상 쿼리 | 고정: 상품 1 + 재료 1 + 종류 필터 1 (+ 고른 종류 1) → 전체 3 · 종류 4. 상품 수와 무관 | 고정 5~6. 상품 수와 무관 |
| 제약 | 페이지 나누기 · 캐시 없음(제약 1 · 2 지킴). 매 요청 DB를 다시 읽으므로 R7 유지 | 같다 |

**추천: A.** 바꾸는 파일 수는 같지만 업무 규칙 계산이 한 곳(모델)에 남아 상세 화면과 목록이 같은 코드로 값을 낸다.

주의할 점: 재고와 리뷰를 **한 쿼리에 JOIN해서** 합치면 행이 서로 곱해져 재고 합계와 리뷰 수가 부풀려진다(예: 재고 3행 × 리뷰 4행). 그래서 둘은 각각 서브쿼리로 붙인다.

## 4. 범위

- 수정 파일: `catalog/views.py` · `catalog/models.py`
- 건드리지 않을 파일: `templates/catalog/product_list.html`(속성이 붙은 값을 쓰면 템플릿은 그대로 둬도 쿼리가 나가지 않는다) · `catalog/shop_views.py` · `templates/catalog/product_detail.html` · `catalog/seeding.py` · 요청 2 · 3의 파일(`catalog/shop_views.py`의 회원가, `reservations/`)
- 함께 영향받는 화면: 상품 상세 `/products/<slug>/` — 리뷰 머리의 별점이 같은 `Product.rating_summary`를 쓴다(`templates/catalog/product_detail.html:21`). 상세의 재료 · 재고는 `shop_views.py:24-25`가 따로 조회하므로 영향이 없다
- `rating_summary` · `ingredient_names` · `stock_total`을 쓰는 곳은 위 두 템플릿뿐이다(`grep` 결과, 테스트 폴더 제외). 픽업 예약(`reservations/views.py:21`)은 `Product`를 쓰지만 이 속성은 쓰지 않는다

## 5. 영향을 받는 기능

| 바꿀 코드 | 영향을 받는 기능 | 근거 |
|---|---|---|
| `catalog/views.py:product_list` | 상품 목록에 나오는 상품(판매 중만)과 나열 순서 (R1 · R2) | `views.py:29-33` |
| `catalog/views.py:product_list` | 상품명을 누르면 상세로 가는 링크 (R6) | `product_list.html:19` (slug를 쓴다) |
| `catalog/views.py:product_list` | 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 (R7) | 목록 쿼리가 서브쿼리 값을 매 요청 다시 읽어야 한다 |
| `catalog/models.py:Product.ingredient_names` | 상품 목록의 「주요 재료」 칸 (R3) | `product_list.html:23` |
| `catalog/models.py:Product.stock_total` | 상품 목록의 「재고」 칸과 「품절」 (R4) | `product_list.html:24-26` |
| `catalog/models.py:Product.rating_summary` | 상품 목록의 「평균 별점」 칸 (R5) | `product_list.html:27` |
| `catalog/models.py:Product.rating_summary` | 상품 상세의 리뷰 머리 별점 (R5) — 화면만 봐서는 안 보이는 기능 | `product_detail.html:21` |

체크리스트(`notes/keep-1.md`)에는 지금 예시 한 줄(품절)만 있다. 위 기능을 모두 ★로 옮겨야 하고, 특히 「상품 상세의 별점」이 빠지기 쉽다.
