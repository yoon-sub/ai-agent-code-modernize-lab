"""문제 2 회원가 — 회귀 테스트(고치기 전후 모두 통과).

정답은 업무 규칙(docs/rules-2.md)으로 계산한 값이고, 데이터는 notes/keep-2.md 의 정답 데이터셋 그대로다.
할인율은 운영 설정 그대로(일반 0% · 골드 10%, bakery/settings.py)다. 화면에 보이는 글자와 저장된 수로만 확인한다.
4,350원 골드의 장바구니 값은 지금 틀린 알려진 버그(재현 테스트 C1)라서 여기서는 보지 않는다 —
장바구니는 반올림과 버림이 같은 정가(5,000원 · 2,990원)나 일반 등급으로 확인한다.
"""

from django.test import TestCase

from catalog.models import Order, OrderLine
from catalog.tests.factories import make_category, make_product, make_store
from catalog.tests.pricing_flow import _rows, _text, screen_prices, set_tier


class MemberPriceFeatures(TestCase):
    def setUp(self):
        self.category = make_category("하드빵", "hard-bread")

    # 기능: 일반 등급에는 모든 화면에서 정가가 보인다 (P1) · F-PRICING-001 · T-PRICING-001-FUNC-001
    def test_p1_basic_tier_sees_list_price(self):
        rows = [
            # (정가, 수량, 등급, 화면마다 보여야 할 값) — 정답 데이터셋 한 줄 = 한 행
            (4350, 1, "basic", {"list": "4,350원", "detail": "4,350원", "cart_unit": "4,350원", "order_unit": "4,350원",
                                "banner": ""}),
            # 대조: 같은 상품을 골드로 — 4,350 × 90 ÷ 100 = 3,915 → 3,910원 (장바구니는 C1이 본다)
            (4350, 1, "gold", {"list": "3,910원", "detail": "3,910원", "order_unit": "3,910원"}),
            # 할인율 0이면 끝자리도 버리지 않는다: 2,995원 그대로, × 3 = 8,985원
            (2995, 3, "basic", {"list": "2,995원", "detail": "2,995원", "cart_unit": "2,995원", "cart_line": "8,985원",
                                "cart_total": "8,985원", "order_unit": "2,995원", "order_total": "8,985원", "banner": ""}),
        ]
        for price, quantity, tier, expected in rows:
            with self.subTest(price=price, quantity=quantity, tier=tier):
                # Given: 정가 상품 하나
                product = make_product(f"정가 {price}", self.category, price=price)
                # When: 등급을 고르고 목록 → 상세 → 장바구니 → 주문까지 화면을 연다
                seen = screen_prices(self.client, product.slug, quantity=quantity, tier=tier)
                # Then: 화면마다 보이는 금액 · 배너
                self.assertEqual({key: seen[key] for key in expected}, expected,
                                 f"{tier} 등급 · 정가 {price:,}원 {quantity}개")

    # 기능: 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 (P2) · F-PRICING-002 · T-PRICING-002-FUNC-001
    def test_p2_gold_price_floors_to_10won(self):
        rows = [
            # (정가, 보여야 할 회원가, 장바구니 단가도 보나) — 정답 데이터셋 한 줄 = 한 행
            (4350, "3,910원", False),  # 버릴 끝자리가 있다: 3,915 → 3,910 (반올림이면 3,920). 장바구니는 C1이 본다
            (5000, "4,500원", True),  # 버릴 끝자리가 없다
            (2990, "2,690원", True),  # 2,691 → 2,690 (끝자리 1 — 반올림과 버림이 같다)
        ]
        for price, expected, with_cart in rows:
            with self.subTest(price=price):
                # Given: 정가 상품 하나
                product = make_product(f"정가 {price}", self.category, price=price)
                # When: 골드로 목록 → 상세 → 장바구니 → 주문까지 화면을 연다
                seen = screen_prices(self.client, product.slug, quantity=1, tier="gold")
                # Then: 목록 · 상세 · 주문(과 장바구니) 단가가 규칙으로 계산한 회원가다
                keys = ["list", "detail", "order_unit"] + (["cart_unit"] if with_cart else [])
                self.assertEqual({key: seen[key] for key in keys}, {key: expected for key in keys},
                                 f"골드 · 정가 {price:,}원 → 회원가 {expected}")

    # 기능: 상품 상세에 재료와 영업 매장 재고가 보인다 (새 기능 · P2 줄에 묶음) · F-CATALOG-009 · T-CATALOG-009-FUNC-001
    def test_p2_detail_shows_ingredients_and_open_stock(self):
        # Given: 재료 호두 · 밀가루, 본점 3개 · 휴업 매장 10개
        main, closed = make_store("본점"), make_store("수원점", is_open=False)
        product = make_product("호두 깜빠뉴", self.category, price=4350, ingredients=["호두", "밀가루"],
                               stocks=[(main, 3), (closed, 10)])
        set_tier(self.client, "gold")
        # When: 골드로 상세 화면을 연다
        response = self.client.get(f"/products/{product.slug}/")
        # Then: 재료는 이름순으로, 재고는 영업 중인 본점만 보인다
        self.assertContains(response, "재료: 밀가루, 호두")
        self.assertContains(response, "본점: 3개")
        self.assertNotContains(response, "수원점", msg_prefix="휴업 매장(10개)은 재고에 보이지 않아야 한다")

    # 기능: 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3) · F-PRICING-003 · T-PRICING-003-FUNC-001
    def test_p3_line_is_unit_times_quantity_and_total_is_sum(self):
        rows = [
            # (정답 데이터셋 한 줄, [(정가, 수량)], 장바구니도 보나, 줄 금액들, 합계)
            ("회원가 3,910원 × 2개", [(4350, 2)], False, ["7,820원"], "7,820원"),
            ("3,910원 × 2개 + 4,500원 × 1개", [(4350, 2), (5000, 1)], False, ["7,820원", "4,500원"], "12,320원"),
            # 추가 행(체크리스트에 없음): 장바구니 줄 금액도 수량을 곱하는지 본다 — 4,350원 골드 장바구니는 C1이 본다
            ("4,500원 × 2개 + 2,690원 × 3개", [(5000, 2), (2990, 3)], True, ["9,000원", "8,070원"], "17,070원"),
        ]
        for label, items, with_cart, line_totals, total in rows:
            with self.subTest(label):
                # Given: 골드 등급으로 상품들을 장바구니에 담는다
                products = [make_product(f"정가 {price}", self.category, price=price) for price, _ in items]
                set_tier(self.client, "gold")
                self.client.post("/cart/clear/")
                for product, (_, quantity) in zip(products, items):
                    self.client.post(f"/cart/add/{product.slug}/", {"quantity": quantity})
                # When: 장바구니를 열고 주문한다
                cart = self.client.get("/cart/").content.decode("utf-8")
                order_page = self.client.post("/order/", follow=True).content.decode("utf-8")
                # Then: 줄 금액 = 회원가 × 수량, 합계 = 줄 금액의 합
                expected = ({p.slug: line for p, line in zip(products, line_totals)}, total)
                order_seen = ({r["slug"]: r["line_total"] for r in _rows(order_page, "data-line")}, _text(order_page, "order-total"))
                self.assertEqual(order_seen, expected, f"주문 완료 — 줄 금액 · 주문 금액 ({label})")
                if with_cart:
                    cart_seen = ({r["slug"]: r["line_total"] for r in _rows(cart, "data-line")}, _text(cart, "cart-total"))
                    self.assertEqual(cart_seen, expected, f"장바구니 — 줄 금액 · 합계 ({label})")

    # 기능: 주문하면 주문이 저장되고 장바구니가 비워진다 (새 기능 · P3 줄에 묶음) · F-COMMON-003 · T-COMMON-003-INT-001
    def test_p3_order_saved_and_cart_emptied(self):
        # Given: 호두 깜빠뉴(정가 4,350원)
        product = make_product("호두 깜빠뉴", self.category, price=4350)
        # When: 골드로 2개를 담아 주문하고, 장바구니 화면을 다시 연다
        seen = screen_prices(self.client, product.slug, quantity=2, tier="gold")
        cart = self.client.get("/cart/").content.decode("utf-8")
        # Then: 주문 완료 화면이 열려 주문 금액(3,910원 × 2 = 7,820원)이 보이고, 주문 1건 · 줄 1개가 저장되고, 장바구니가 비었다
        self.assertEqual(seen["order_total"], "7,820원", "주문 완료 화면의 주문 금액")
        self.assertEqual((Order.objects.count(), OrderLine.objects.count()), (1, 1), "저장된 주문 수 · 주문 줄 수(1건 · 1개)")
        self.assertEqual(_text(cart, "cart-empty"), "장바구니가 비어 있습니다.")
        self.assertEqual(_text(cart, "nav-cart"), "장바구니 (0)", "머리글 장바구니 수량(0개)")

    # 기능: 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 (P4) · F-PRICING-004 · T-PRICING-004-FUNC-001
    def test_p4_banner_rate_matches_applied_rate(self):
        rows = [
            # (등급, 배너, 같은 할인율로 계산한 상세 금액) — 정답 데이터셋 한 줄 = 한 행
            ("gold", "골드 회원 10% 할인", "3,910원"),  # 할인율 10%: 4,350 × 90 ÷ 100 = 3,915 → 3,910원
            ("basic", "", "4,350원"),  # 일반: 배너 없음, 정가
        ]
        for tier, banner, detail_price in rows:
            with self.subTest(tier=tier):
                # Given: 정가 4,350원 상품
                product = make_product("호두 깜빠뉴", self.category, price=4350)
                # When: 등급을 고르고 화면들을 연다
                seen = screen_prices(self.client, product.slug, quantity=1, tier=tier)
                banners = {url: _text(self.client.get(url).content.decode("utf-8"), "member-banner")
                           for url in ["/", "/products/", f"/products/{product.slug}/", "/cart/"]}
                # Then: 배너의 할인율 = 상세 금액에 적용된 할인율, 모든 화면 머리글이 같다
                self.assertEqual((seen["banner"], seen["detail"]), (banner, detail_price), f"{tier} 등급 상세의 배너 · 금액")
                self.assertEqual(banners, {url: banner for url in banners}, f"{tier} 등급 화면마다 머리글 배너")
