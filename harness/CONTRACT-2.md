# 문제 2 회원가 검증 기준 — 지킬 기능과 재현 테스트

- 검증 기준 = 고치기 전후에 바뀌면 안 되는 기능(회귀 테스트)과, 1단계(문제 재현)에서 본 문제를 재현하는 조건(재현 테스트)의 목록이다. 회귀 테스트가 「지킬 기능」 표를, 재현 테스트가 「재현 테스트」 표를 검사한다.
- 개선 요청서: `docs/request-2.md` · 업무 규칙: `docs/rules-2.md`(P1~P4 · 제약 사항)
- 테스트가 「맞다」고 볼 금액은 **업무 규칙으로 계산한 값**이다. 지금 화면에 나오는 금액을 베끼지 않는다(베끼면 버그까지 정답이 된다).
- 표의 번호(R4 · C1 …)는 「기능 한 줄 → 테스트(`test_r4_…`) → 검사 출력에서 그 기능의 한 줄」을 잇는 고리다. 사람은 기능 이름으로 읽는다.

| 이 문서의 절 | 채우는 때 | 채우는 사람 |
|---|---|---|
| 문제 기록 · 재현 | 1단계 문제 재현 | Claude(재서 채우고 내가 승인) |
| 문제 기록 · 원인 분석 추천안, 영향 범위 표의 앞 세 칸 | 2단계 원인 · 범위 | Claude(내가 읽고 판단) |
| 지킬 기능 · 재현 테스트 표의 비어 있는 칸, 영향 범위 표의 마지막 칸, 비교표 | 3단계 기능 중심 테스트 | Claude(내가 쓰기 확인 창에서 확인) |

## 문제 기록

### 재현 — 1단계에 Claude가 재서 채운다(쓰기 확인 창에서 내가 보고 승인한다)

보낼 말: 교안 「1단계 문제 재현」 장의 측정 프롬프트를 내가 Claude 창에 보낸다. 측정 조건: 골드 등급, 호두 깜빠뉴(정가 4,350원) 2개.

| 화면 | 보인 금액·문구 |
|---|---|
| 목록(식빵·하드빵)의 골드 회원가 | 3,910원 |
| 상세 회원가 | 3,910원 |
| 장바구니 단가 / 합계 | 3,920원 / 7,840원 |
| 주문 완료 금액 | 7,820원 |
| 헤더 배너 문구 | 「골드 회원 10% 할인」 |

- 업무 규칙으로 계산한 회원가와 다른 화면: 장바구니 — 단가 3,920원 · 합계 7,840원(규칙 P2 · P3: 4,350 × 90 ÷ 100 = 3,915 → 10원 미만 버림 3,910원, × 2 = 7,820원). 나머지 네 곳은 규칙과 같다.
- 할인율을 15%로 덮어써 본 결과: 설정 반영 화면 2/5(목록 O, 상세 O, 장바구니 X 3,920원, 주문 X 3,910원, 헤더 배너 X 「골드 회원 10% 할인」) · 설정 참조 2곳 · 하드코딩 3곳 · 15%로 바꿀 곳 4곳(설정 1 + 따라가지 않는 화면 3).
- 측정: `harness/measure.py 2 --label repro` → `harness/results/2/measure-repro.json`

### 원인 분석 추천안 — 2단계(원인 · 범위)에 분석이 끝나면 Claude가 채운다(내가 쓰기 확인 창에서 읽고 판단한다)

「함께 영향받는 화면」 = 바꿀 코드를 함께 쓰는 다른 화면이다(예: 문제 1에서는 상품 상세의 별점 · 홈의 종류 메뉴).

- 원인: 골드 회원가 계산이 목록 필터(catalog/templatetags/member.py:16-18) · 상세(catalog/shop_views.py:17-19) · 장바구니(shop_views.py:70) · 주문(shop_views.py:92)에 따로 있다. 장바구니만 0.9를 고정으로 곱하고 10원 단위 반올림(ROUND_HALF_UP)을 해서 4,350 × 0.9 = 3,915 → 3,920원(합계 7,840원)이 된다. 상세는 4,350 × 90 // 100 = 3,915 → 10원 미만 버림 3,910원, 주문은 int(3,915.0) // 10 × 10 = 3,910원(합계 7,820원)이다. 장바구니 · 주문 · 배너(templates/partials/header_extra.html:11 「10%」)는 할인율을 설정에서 읽지 않아 15%로 바꿔도 따라가지 않는다(설정 반영 2/5, 하드코딩 3곳, 15%로 바꿀 곳 4곳).
- 추천 방법과 이유: 새 모듈 catalog/pricing.py에 할인율 읽기(discount_rate — 설정을 읽는 유일한 곳)와 회원가 계산(member_price — 정수식, 10원 미만 버림, 할인율 0이면 정가)을 한 번만 두고, 상세 · 장바구니 · 주문 · 목록 필터가 member_price를, 배너가 member 템플릿 라이브러리의 할인율 필터를 부르게 한다. 식이 한 벌만 남아 다섯 화면 금액이 같아지고(C1), 설정 한 줄만 바꿔도 모두 따라가며(G1), 설정 참조 1곳 · 하드코딩 0곳(G2)이 된다. 각 화면에 식을 복사하는 방법은 설정 참조가 5곳이 되어 G2를 못 지키고 다시 어긋날 수 있다.
- 수정 파일(이 파일만 수정 스킬이 고친다 — 경로만): catalog/pricing.py · catalog/shop_views.py · catalog/templatetags/member.py · templates/partials/header_extra.html
- 건드리지 않을 파일: bakery/settings.py(제약 3) · templates/catalog/product_list.html · templates/catalog/product_detail.html · templates/catalog/cart.html · templates/catalog/order_complete.html · catalog/templatetags/bakery_format.py(제약 4) · catalog/context_processors.py · templates/base.html · catalog/views.py · catalog/models.py(문제 1) · reservations/(문제 3) · seed · bakery/diagnostics.py · harness/ · 제공 테스트 도구
- 함께 영향받는 화면: 헤더 배너(header_extra.html)는 base.html:57에서 include하므로 모든 화면(홈 · 상품 목록 · 종류별 목록 · 상품 상세 · 장바구니 · 주문 완료 · 픽업 예약 새 예약/완료)의 머리글이 바뀐다. shop_views.py를 바꾸면 상품 상세의 별점 · 재고 · 재료(문제 1)도 같은 뷰에서 나온다. member.py 필터를 바꾸면 상품 목록(문제 1 화면)의 골드 회원가 칸이 바뀐다.
- 영향 요약(한 문장 — 기능마다의 근거는 아래 「영향 범위」 표): 파일 4개(새 파일 1개 포함)를 바꾸면 목록 · 상세 · 장바구니 · 주문 완료의 회원가 · 줄 금액 · 합계와 모든 화면(픽업 예약 포함) 머리글의 골드 배너 문구가 영향을 받는다.
- 자세한 분석: `notes/analysis-2.md`

## 지킬 기능 (회귀 테스트: 고치기 전후 모두 통과)

데이터 · 금액 칸은 3단계(기능 중심 테스트)에 테스트 스킬이 채운다. 금액은 업무 규칙으로 계산한 값과 그 식이다.

| 번호 | 지킬 기능 (사람이 읽는 이름) | 확인할 화면과 입력 | 규칙으로 계산한 금액·문구 (식) |
|---|---|---|---|
| P1 | 일반 등급에는 모든 화면에서 정가가 보인다 | 일반 등급 · 목록 · 상세 · 장바구니 · 주문 완료 · 헤더 배너 / 정가 4,350원 1개, 정가 2,995원 3개 (대조: 같은 4,350원 상품을 골드로 — 목록 · 상세 · 주문) | 일반 할인율 0%: 4,350 × 100 ÷ 100 = **4,350원**(네 화면 단가) · 2,995 × 100 ÷ 100 = **2,995원**(끝자리를 버리지 않는다), × 3 = **8,985원**(장바구니 줄 금액 · 합계 · 주문 금액) · 배너 **없음** / 골드 대조: 4,350 × 90 ÷ 100 = 3,915 → **3,910원** |
| P2 | 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 | 골드 · 목록 · 상세 · 주문 완료 단가(장바구니 4,350원은 C1이 본다) / 정가 4,350원 · 5,000원 · 2,990원 각 1개, 5,000원 · 2,990원은 장바구니 단가도 · 함께: 상세의 재료 · 영업 매장 재고(F-CATALOG-009 — 재료 호두 · 밀가루, 본점 3개 · 휴업 수원점 10개) | 할인율 10%(운영 설정): 4,350 × 90 ÷ 100 = 3,915 → **3,910원** · 5,000 × 90 ÷ 100 = **4,500원** · 2,990 × 90 ÷ 100 = 2,691 → **2,690원** / 상세: 재료 「밀가루, 호두」(이름순) · 재고 「본점: 3개」만(휴업 매장 안 보임) |
| P3 | 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 | 골드 · 주문 완료(줄 금액 · 주문 금액) / 4,350원 2개 · 4,350원 2개 + 5,000원 1개 · 장바구니와 주문 완료 / 5,000원 2개 + 2,990원 3개(추가 행 — 장바구니 줄 금액 확인) · 함께: 주문하면 저장되고 장바구니가 비워짐(F-COMMON-003 — 호두 깜빠뉴 2개) | 3,910 × 2 = **7,820원** · 7,820 + 4,500 × 1 = **12,320원** · 4,500 × 2 = **9,000원**, 2,690 × 3 = **8,070원**, 합계 9,000 + 8,070 = **17,070원** / 주문 후: 주문 1건 · 주문 줄 1개 저장, 장바구니 「장바구니가 비어 있습니다.」 · 머리글 「장바구니 (0)」 |
| P4 | 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 | 골드 · 일반 / 홈 · 상품 목록 · 상품 상세 · 장바구니 머리글, 상세 회원가(정가 4,350원) | 할인율 10%(운영 설정 gold 10): 「**골드 회원 10% 할인**」, 같은 할인율로 상세 4,350 × 90 ÷ 100 = 3,915 → **3,910원** / 일반: 배너 **없음**, 상세 **4,350원** |

## 재현 테스트 (1단계의 문제를 재현: 고치기 전에는 실패가 정상, 고친 뒤 통과)

| 번호 | 문제 (한 줄) | 확인할 화면과 입력 | 통과 조건 |
|---|---|---|---|
| C1 | 장바구니 단가도 상세 화면의 회원가와 같다 | 골드 · 상세 · 장바구니 · 주문 완료 / 호두 깜빠뉴 정가 4,350원 2개 → 규칙: 단가 4,350 × 90 ÷ 100 = 3,915 → **3,910원**, 합계 3,910 × 2 = **7,820원** | 골드, 호두 깜빠뉴 2개: 장바구니 단가 = 상세 회원가, 장바구니 합계 = 주문 금액 |
| G1 | 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 | `override_settings(MEMBER_DISCOUNT_RATES={"basic": 0, "gold": 15})` 안에서 골드 · 호두 깜빠뉴 4,350원 2개 · 목록 · 상세 · 장바구니 단가 · 주문 단가 · 헤더 배너 → 규칙: 4,350 × 85 ÷ 100 = 3,697.5 → **3,690원**(네 화면), 「**골드 회원 15% 할인**」 | 테스트 안에서만 할인율을 15%로 덮어쓰고(`override_settings`) `follow_report()`로 다섯 곳 모두 따름(5/5) |
| G2 | 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 | 앱 코드(`catalog/`의 .py · `templates/`의 .html, tests · migrations 제외)를 `source_report()`로 훑는다 → 설정 참조 **1곳**, 하드코딩(`0.9` · `10%`) **0곳** | `source_report()`: 설정 참조 1곳, 하드코딩 0곳 |

- C1은 지금 틀린 **알려진 버그**다. 지금 화면의 장바구니 단가를 정답으로 옮겨 적지 않는다.
- 설정 참조 = 앱 코드가 할인율 설정 `MEMBER_DISCOUNT_RATES`에 접근하는 곳이다. 하드코딩 = 앱 코드(`catalog/`의 `.py`, `templates/`의 `.html`)에 할인 숫자나 문구(`0.9`, `10%` 등)를 직접 적은 곳이다.

## 영향 범위 — 바꿀 코드가 영향을 주는 기능과 그 기능을 지키는 테스트

이번 수정이 어디까지 영향을 주는지를 **기능의 말로** 적는 표다. 왼쪽에서 오른쪽으로 읽는다: 무엇을 바꾸나 → 어느 기능이 영향을 받나 → 근거 → 그 기능을 어느 테스트가 지키나.

- 2단계(원인 · 범위): 원인 분석이 앞의 세 칸을 채운다. 바꿀 함수 · 템플릿마다 그것을 쓰는 곳을 검색해, 영향을 받는 기능을 화면의 말로 적는다. 「지킬 기능」 표에 있는 기능이면 번호를 괄호에 적고, 없으면 「새 기능」이라고 적는다.
- 3단계(기능 중심 테스트): 테스트 스킬이 마지막 칸을 채운다. 영향을 받는 기능마다 그 코드를 실행하는 테스트 번호를 적고, 테스트가 없는 기능은 이유를 적는다.
- 영향을 받는 기능이 내 체크리스트(`notes/keep-2.md`)에 없으면 ★ 줄로 더한다. 검사 출력은 이 표의 기능에 ★를 붙이고, 테스트가 없는 기능을 `[영향 범위]` 줄로 알린다.

| 바꿀 코드 (파일:함수) | 영향을 받는 기능 (어느 화면의 무엇) | 근거 (쓰는 곳 파일:줄) | 실행하는 테스트 |
|---|---|---|---|
| catalog/pricing.py:discount_rate · member_price (새 파일) | 할인율 설정만 바꾸면 목록 · 상세 · 장바구니 · 주문 · 배너가 모두 따라간다 (G1) | 지금 설정을 읽는 곳 catalog/shop_views.py:17 · catalog/templatetags/member.py:16 — 새 함수를 부를 곳은 아래 행들 | G1 (test_g1_all_screens_follow_rate_setting — 15%로 덮어써 목록 · 상세 · 장바구니 · 주문 · 배너를 모두 연다) |
| catalog/pricing.py:discount_rate (새 파일) | 할인율은 설정 한 곳에서만 읽고 화면 코드에 숫자를 적지 않는다 (G2) | harness/problems/p2_member_price.py:40-43 · 지금 하드코딩 shop_views.py:70 · :92 · header_extra.html:11 | G2 (test_g2_rate_read_from_one_setting) |
| catalog/templatetags/member.py:member_price | 상품 목록의 골드 회원가 칸 (P2) · 일반 등급은 회원가 칸 없이 정가 (P1) | templates/catalog/product_list.html:2 · :14 · :21-22 | P2 · P1 (test_p2_gold_price_floors_to_10won · test_p1_basic_tier_sees_list_price — 목록 칸) |
| catalog/shop_views.py:product_detail | 상품 상세의 골드 회원가 (P2) · 일반 등급 정가 (P1) | catalog/urls.py:10 → shop_views.py:17-19 → templates/catalog/product_detail.html:9 | P2 · P1 · P4 (test_p2_gold_price_floors_to_10won · test_p1_basic_tier_sees_list_price · test_p4_banner_rate_matches_applied_rate — 상세 금액) |
| catalog/shop_views.py:product_detail | 상품 상세의 별점 · 리뷰 수 (새 기능 — 문제 1 R5, F-CATALOG-005) | shop_views.py:26 → product_detail.html:21-22 | 문제 1 회귀 테스트가 지킨다 (test_r5_rating_in_detail — check.py 1 · all에서 실행) |
| catalog/shop_views.py:product_detail | 상품 상세의 재료 · 영업 매장 재고 (새 기능 — F-CATALOG-009) | shop_views.py:24-25 → product_detail.html:14 · :18 | P2 (test_p2_detail_shows_ingredients_and_open_stock) |
| catalog/shop_views.py:cart_view | 장바구니 단가가 상세 회원가와 같다 (C1) | catalog/urls.py:12 → shop_views.py:68-73 → templates/catalog/cart.html:13 | C1 (test_c1_cart_unit_matches_detail_price) |
| catalog/shop_views.py:cart_view | 장바구니 줄 금액 = 단가 × 수량, 합계 = 줄 금액의 합 (P3) · 일반 등급 단가는 정가 (P1) | shop_views.py:71-74 → cart.html:13 · :15 · :20 | P3 · P1 · P2 (test_p3_line_is_unit_times_quantity_and_total_is_sum — 5,000원 2개 + 2,990원 3개 · test_p1_basic_tier_sees_list_price — 2,995원 3개 · test_p2_gold_price_floors_to_10won — 5,000원 · 2,990원 단가) |
| catalog/shop_views.py:order_create | 주문 완료의 단가 · 줄 금액 · 주문 금액 (P2 · P3) · 일반 등급 정가 (P1) · 장바구니 합계 = 주문 금액 (C1) | catalog/urls.py:15 → shop_views.py:91-98 → :104-106 → templates/catalog/order_complete.html:12 · :14 · :19 | P2 · P3 · P1 · C1 (test_p2_gold_price_floors_to_10won · test_p3_line_is_unit_times_quantity_and_total_is_sum · test_p1_basic_tier_sees_list_price · test_c1_cart_unit_matches_detail_price) |
| catalog/shop_views.py:order_create | 주문하면 주문이 저장되고 장바구니가 비워진다 (새 기능 — F-COMMON-003) | shop_views.py:85 · :96 · :100 → cart.html:21 | P3 (test_p3_order_saved_and_cart_emptied) |
| templates/partials/header_extra.html (배너) | 모든 화면 머리글의 「골드 회원 N% 할인」이 실제 할인율과 같다 (P4) · 일반 등급에는 배너가 없다 (P1) | templates/base.html:57 include ← 모든 화면 템플릿 · header_extra.html:11 | P4 · P1 (test_p4_banner_rate_matches_applied_rate — 홈 · 목록 · 상세 · 장바구니 머리글 · test_p1_basic_tier_sees_list_price — 배너 없음) |
| templates/partials/header_extra.html (배너) | 픽업 예약 화면(새 예약 · 완료)이 머리글과 함께 열린다 (새 기능 — F-COMMON-002, 문제 3 테스트) | reservations/views.py:27 · :84 → templates/reservations/new.html:1 · done.html:1 → base.html:57 | 이 문제 테스트에는 없음 — 픽업 화면은 문제 3 담당의 reservations 테스트가 연다(F-COMMON-002), 끝에 check.py all로 함께 돌린다 |

## 비교표 — 규칙으로 계산한 값과 지금 코드가 낸 값 (3단계에 테스트를 돌린 뒤 Claude가 채운다)

회귀는 같아야 하고(지금 코드도 규칙을 지킨다), 재현은 지금 달라야 한다(4단계 수정에서 고칠 이번 문제다). 회귀인데 다르면 Claude가 멈추고 묻는다.

| 번호 | 규칙으로 계산한 값 | 지금 코드가 낸 값 | 같나 | 뜻 |
|---|---|---|---|---|
| P1 | 일반: 4,350원(목록 · 상세 · 장바구니 · 주문 단가) · 2,995원 × 3 = 8,985원 · 배너 없음 / 골드 대조 3,910원 | 같음 — 회귀 「통과 ★ 일반 등급에는 모든 화면에서 정가가 보인다 (P1 · 테스트 1개)」 | 같다 | 지금 코드도 규칙을 지킨다 |
| P2 | 골드 3,910원(4,350) · 4,500원(5,000) · 2,690원(2,990) — 목록 · 상세 · 주문(5,000 · 2,990은 장바구니도) · 상세 재료 「밀가루, 호두」 · 재고 본점만 | 같음 — 회귀 「통과 ★ 골드 회원가는 … 10원 미만을 버린 값이다 (P2 · 테스트 2개)」 | 같다 | 지금 코드도 규칙을 지킨다(장바구니 4,350원은 C1) |
| P3 | 7,820원 · 12,320원 · 9,000원 + 8,070원 = 17,070원 · 주문 후 주문 1건 · 줄 1개, 장바구니 비움 · 「장바구니 (0)」 | 같음 — 회귀 「통과 ★ 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3 · 테스트 2개)」 | 같다 | 지금 코드도 규칙을 지킨다 |
| P4 | 골드 「골드 회원 10% 할인」 + 상세 3,910원(홈 · 목록 · 상세 · 장바구니 머리글) / 일반 배너 없음 + 4,350원 | 같음 — 회귀 「통과 ★ 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 (P4 · 테스트 1개)」 | 같다 | 지금 코드도 규칙을 지킨다(할인율 10%에서) |
| C1 | 장바구니 단가 = 상세 회원가 = 3,910원, 장바구니 합계 = 주문 금액 = 7,820원 | 장바구니 단가 3,920원 · 상세 회원가 3,910원 / 장바구니 합계 7,840원 · 주문 금액 7,820원 | 다르다 | 이번 문제 — 장바구니만 반올림(4단계에서 고친다) |
| G1 | 15%에서 다섯 곳 모두 3,690원 · 「골드 회원 15% 할인」(5/5) | 설정 반영 화면 2/5: 목록 O, 상세 O, 장바구니 X(3,920원), 주문 X(3,910원), 헤더 배너 X(골드 회원 10% 할인) | 다르다 | 이번 문제 — 장바구니 · 주문 · 배너가 설정을 따르지 않는다 |
| G2 | 설정 참조 1곳 · 하드코딩 0곳 | 설정 참조 2곳(shop_views.py:17 · member.py:16) · 하드코딩 3곳(shop_views.py:70 · :92 · header_extra.html:11) | 다르다 | 이번 문제 — 계산식이 여러 곳에 있고 숫자를 직접 적었다 |

## 테스트 작성 규칙

- 테스트 파일: `catalog/tests/test_2_features.py`(회귀) · `catalog/tests/test_2_problem.py`(재현). 테스트 이름은 이 문서의 번호로 시작한다(`test_p2_…` · `test_c1_…` · `test_g1_…`).
- 제공 도구(고치지 않는다):
  - `catalog/tests/pricing_flow.py`: `screen_prices(client, slug, quantity, tier)` — 등급 선택 → 목록 → 상세 → 장바구니 → 주문을 따라 하고, 다섯 곳에 보이는 금액과 문구를 읽는다
  - `harness/problems/p2_member_price.py`: `follow_report(seen)`(할인율 15%일 때 다섯 곳이 따르는가), `source_report()`(설정 참조와 하드코딩 위치)
  - `catalog/tests/factories.py`: `make_category` · `make_product`

## 하지 말 것

- 베이스라인 커밋(`baseline-2` 태그) 뒤 테스트 · 검증 기준(「문제 기록」 절은 빼고) · 검증 도구 · seed 수정
