# 기능–코드–테스트 매핑

한 행 = 기능 하나. 이 기능을 구현한 코드와, 이 기능을 지키는 테스트를 한 줄에 잇는다. 고칠 때 바뀐 파일을 「코드」 칸에서 찾아 그 행의 테스트만 먼저 돌린다(CLAUDE.md 「공통 규칙」의 선별 규칙).

- ID 규칙은 CLAUDE.md 「이름 규칙」의 「기능 ID · 테스트 ID」를 따른다. ID는 바꾸지 않고, 지운 ID는 다시 쓰지 않는다.
- 코드 칸: `파일:함수`(템플릿은 `파일`)를 ` · `로 잇는다. 모든 화면이 실행하는 코드에는 「공용」을 붙인다 — 바뀌면 전부 돌린다.
- 테스트 칸: `테스트 ID → 테스트 함수 이름`을 ` · `로 잇는다. 아직 테스트를 만들기 전인 기능은 비워 둔다(ID 검사가 건너뛴다).
- 선별 실행: `.\.venv\Scripts\python.exe manage.py test catalog reservations -k <테스트 함수 이름> -k <…>`
- 이 파일은 메인 대화가 적는다. 담당 서브에이전트는 보고에 행을 담는다(CLAUDE.md 「공통 규칙」의 병렬 처리 규칙 4).

## 공용 코드 — 모든 화면이 실행한다(바뀌면 전부 돌린다)

| 파일 | 무엇 |
|---|---|
| templates/base.html 「공용」 | 모든 화면의 틀(머리글 · 메뉴) |
| templates/partials/header_extra.html 「공용」 | 머리글의 회원 등급 선택 · 골드 배너 |
| templates/partials/nav_extra.html 「공용」 | 메뉴의 장바구니 · 픽업 예약 링크 |
| catalog/context_processors.py:member 「공용」 | 모든 화면에 회원 등급 · 장바구니 수를 넘긴다 |
| bakery/settings.py 「공용」 | 운영 설정(할인율 · 예약 숫자) |
| bakery/urls.py 「공용」 | 주소 연결 |
| catalog/templatetags/member.py 「공용」 | 회원가 필터 — 문제 2 수정 뒤 머리글 배너가 이 라이브러리의 할인율 필터를 쓴다 |
| catalog/pricing.py 「공용」 | 문제 2에서 새로 만든다 — 회원가 · 할인율(배너를 거쳐 모든 화면이 실행) |

## 매핑

| 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 이름) | 검증 기준 번호 |
|---|---|---|---|---|
| F-CATALOG-001 | 판매 중인 상품만 목록에 보인다 | catalog/views.py:product_list | T-CATALOG-001-FUNC-001 → test_r1_only_active_products_listed | 1:R1 |
| F-CATALOG-002 | 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다 | catalog/views.py:product_list | T-CATALOG-002-FUNC-001 → test_r2_category_order_then_name | 1:R2 |
| F-CATALOG-003 | 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다 | catalog/models.py:Product.ingredient_names · catalog/views.py:with_list_values · templates/catalog/product_list.html | T-CATALOG-003-FUNC-001 → test_r3_ingredients_sorted_and_limited | 1:R3 |
| F-CATALOG-004 | 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다 | catalog/models.py:Product.stock_total · catalog/views.py:with_list_values · templates/catalog/product_list.html | T-CATALOG-004-FUNC-001 → test_r4_stock_open_stores_only | 1:R4 |
| F-CATALOG-005 | 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다(목록 · 상세) | catalog/models.py:Product.rating_summary · catalog/views.py:with_list_values · templates/catalog/product_list.html · catalog/shop_views.py:product_detail · templates/catalog/product_detail.html | T-CATALOG-005-FUNC-001 → test_r5_rating_in_list · T-CATALOG-005-FUNC-002 → test_r5_rating_in_detail | 1:R5 |
| F-CATALOG-006 | 상품명을 누르면 그 상품의 상세 화면으로 간다 | templates/catalog/product_list.html · catalog/urls.py · catalog/shop_views.py:product_detail | T-CATALOG-006-FUNC-001 → test_r6_name_links_to_detail | 1:R6 |
| F-CATALOG-007 | 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 | catalog/views.py:product_list · catalog/views.py:with_list_values · catalog/models.py:Product | T-CATALOG-007-FUNC-001 → test_r7_changes_show_on_next_request | 1:R7 |
| F-CATALOG-008 | 목록을 여는 쿼리 수가 상품 수와 무관하다 | catalog/views.py:product_list · catalog/views.py:with_list_values · catalog/models.py:Product | T-CATALOG-008-REG-001 → test_g1_query_count_independent_of_products | 1:G1 |
| F-COMMON-001 | 홈 · 상품 목록 · 종류별 목록 · 상품 상세 화면이 열린다 | catalog/views.py:home · catalog/views.py:product_list · catalog/shop_views.py:product_detail · templates/base.html 「공용」 | T-COMMON-001-FUNC-001 → test_pages_open | (없음 — 기존 화면 열림 확인) |
| F-CATALOG-009 | 상품 상세에 재료와 영업 매장 재고가 보인다 | catalog/shop_views.py:product_detail · templates/catalog/product_detail.html | T-CATALOG-009-FUNC-001 → test_p2_detail_shows_ingredients_and_open_stock | (없음 — 문제 2 영향 범위의 새 기능, 이름은 P2 줄에 묶임) |
| F-PRICING-001 | 일반 등급에는 모든 화면에서 정가가 보인다 | catalog/pricing.py:member_price · catalog/templatetags/member.py:member_price · catalog/shop_views.py:product_detail · catalog/shop_views.py:cart_view · catalog/shop_views.py:order_create · catalog/shop_views.py:set_tier · catalog/context_processors.py:member 「공용」 · templates/partials/header_extra.html 「공용」 | T-PRICING-001-FUNC-001 → test_p1_basic_tier_sees_list_price | 2:P1 |
| F-PRICING-002 | 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 | catalog/pricing.py:member_price · catalog/pricing.py:discount_rate · catalog/templatetags/member.py:member_price · catalog/shop_views.py:product_detail · catalog/shop_views.py:cart_view · catalog/shop_views.py:order_create · bakery/settings.py 「공용」 | T-PRICING-002-FUNC-001 → test_p2_gold_price_floors_to_10won | 2:P2 |
| F-PRICING-003 | 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 | catalog/shop_views.py:cart_view · catalog/shop_views.py:order_create · templates/catalog/cart.html · templates/catalog/order_complete.html | T-PRICING-003-FUNC-001 → test_p3_line_is_unit_times_quantity_and_total_is_sum | 2:P3 |
| F-PRICING-004 | 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 | templates/partials/header_extra.html 「공용」 · catalog/templatetags/member.py 「공용」 · catalog/pricing.py:discount_rate · bakery/settings.py 「공용」 | T-PRICING-004-FUNC-001 → test_p4_banner_rate_matches_applied_rate | 2:P4 |
| F-PRICING-005 | 장바구니 단가도 상세 화면의 회원가와 같다 | catalog/shop_views.py:cart_view · catalog/shop_views.py:product_detail · catalog/shop_views.py:order_create · catalog/pricing.py:member_price | T-PRICING-005-REG-001 → test_c1_cart_unit_matches_detail_price | 2:C1 |
| F-PRICING-006 | 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 | catalog/pricing.py:discount_rate · catalog/pricing.py:member_price · catalog/shop_views.py:product_detail · catalog/shop_views.py:cart_view · catalog/shop_views.py:order_create · catalog/templatetags/member.py 「공용」 · templates/partials/header_extra.html 「공용」 | T-PRICING-006-REG-001 → test_g1_all_screens_follow_rate_setting | 2:G1 |
| F-PRICING-007 | 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 | catalog/pricing.py:discount_rate · catalog/shop_views.py · catalog/templatetags/member.py 「공용」 · templates/partials/header_extra.html 「공용」 | T-PRICING-007-REG-001 → test_g2_rate_read_from_one_setting | 2:G2 |
| F-COMMON-002 | 픽업 예약 화면이 머리글과 함께 열리고 기본값(내일 · 11:00 · 1개)이 채워진다 | reservations/views.py:reservation_new · templates/reservations/new.html · templates/partials/header_extra.html 「공용」 · templates/partials/nav_extra.html 「공용」 | T-COMMON-002-FUNC-001 → test_ok_reservation_page_opens_with_defaults | (없음 — 문제 2 · 3 영향 범위의 새 기능, 이름은 3:OK 줄에 묶임) |
| F-COMMON-003 | 주문하면 주문이 저장되고 장바구니가 비워진다 | catalog/shop_views.py:order_create · catalog/shop_views.py:order_complete · templates/catalog/cart.html | T-COMMON-003-INT-001 → test_p3_order_saved_and_cart_emptied | (없음 — 문제 2 영향 범위의 새 기능, 이름은 P3 줄에 묶임) |
| F-PICKUP-001 | 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 | reservations/views.py:reservation_new · reservations/models.py:Reservation.confirmation_code · templates/reservations/done.html | T-PICKUP-001-FUNC-001 → test_ok_accepts_valid_reservation_and_notifies | 3:OK |
| F-PICKUP-002 | 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 | reservations/views.py:reservation_new · reservations/models.py:PickupSetting | T-PICKUP-002-FUNC-001 → test_rp2_pickup_time_within_hours | 3:RP2 |
| F-PICKUP-003 | 픽업은 지금부터 2시간 뒤부터 받는다 | reservations/views.py:reservation_new | T-PICKUP-003-FUNC-001 → test_rp3_lead_time_two_hours | 3:RP3 |
| F-PICKUP-004 | 픽업 날짜는 오늘부터 7일 이내만 받는다 | reservations/views.py:reservation_new | T-PICKUP-004-FUNC-001 → test_rp4_within_seven_days | 3:RP4 |
| F-PICKUP-005 | 한 번에 1~10개만 받는다 | reservations/views.py:reservation_new | T-PICKUP-005-FUNC-001 → test_rp5_quantity_one_to_ten | 3:RP5 |
| F-PICKUP-006 | 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 | reservations/views.py:reservation_new · reservations/models.py:DailyCapacity | T-PICKUP-006-FUNC-001 → test_rp6_same_time_daily_limit | 3:RP6 |
| F-PICKUP-007 | 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 | reservations/views.py:reservation_new · templates/reservations/new.html | T-PICKUP-007-FUNC-001 → test_prio_first_rule_message_only | 3:PRIO |
| F-PICKUP-008 | 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 | reservations/views.py:reservation_new · reservations/models.py:PickupSetting | T-PICKUP-008-REG-001 → test_c1_closed_weekday_main_store · T-PICKUP-008-REG-002 → test_c1_closed_weekday_follows_store_setting | 3:C1 |
| F-PICKUP-009 | 하루 한도는 시각이 달라도 그날(서울 날짜) 합계로 센다 | reservations/views.py:reservation_new · reservations/models.py:DailyCapacity | T-PICKUP-009-REG-001 → test_c2_daily_total_across_times · T-PICKUP-009-REG-002 → test_c2_daily_total_by_seoul_date · T-PICKUP-009-REG-003 → test_c2_other_day_not_counted | 3:C2 |
| F-PICKUP-010 | 「예약 현황」 표는 픽업 날짜 · 매장 · 상품별 합계와 한도, 한도 초과를 보여 준다 | reservations/status.py:daily_status · templates/reservations/_status.html · reservations/views.py:reservation_new | T-PICKUP-010-INT-001 → test_ok_status_table_shows_daily_total | (없음 — 문제 3 영향 범위의 새 기능, 이름은 OK 줄에 묶임) |
| F-PICKUP-011 | 잘못된 입력은 「입력을 확인해 주세요…」로 거절하고 저장하지 않는다 | reservations/views.py:reservation_new | T-PICKUP-011-FUNC-001 → test_ok_invalid_input_rejected | (없음 — 문제 3 영향 범위의 새 기능, 이름은 OK 줄에 묶임) |
