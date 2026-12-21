"""문제 2 회원가 — 재현 테스트(고치기 전에는 실패가 정상, 고친 뒤 통과).

조건은 1단계 재현과 같다: 골드 등급, 호두 깜빠뉴(정가 4,350원) 2개. 정답은 업무 규칙(docs/rules-2.md)으로 계산한 값이다.
G1 · G2는 측정(harness/measure.py 2)과 같은 잣대(follow_report · source_report)를 쓴다.
"""

from django.test import TestCase, override_settings

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import screen_prices
from harness.problems.p2_member_price import describe_follow, follow_report, source_report


class MemberPriceProblem(TestCase):
    def setUp(self):
        category = make_category("하드빵", "hard-bread")
        self.walnut = make_product("호두 깜빠뉴", category, price=4350, slug="walnut-campagne")

    # 기능: 장바구니 단가도 상세 화면의 회원가와 같다 (C1) · F-PRICING-005 · T-PRICING-005-REG-001
    def test_c1_cart_unit_matches_detail_price(self):
        # Given: 호두 깜빠뉴 정가 4,350원 (setUp)
        # When: 골드로 2개를 담아 상세 → 장바구니 → 주문까지 화면을 연다
        seen = screen_prices(self.client, self.walnut.slug, quantity=2, tier="gold")
        # Then: 장바구니 단가 = 상세 회원가 = 3,910원(4,350 × 90 ÷ 100 = 3,915 → 10원 미만 버림),
        #       장바구니 합계 = 주문 금액 = 7,820원(3,910원 × 2)
        shown = (seen["cart_unit"], seen["detail"], seen["cart_total"], seen["order_total"])
        self.assertEqual(
            shown, ("3,910원", "3,910원", "7,820원", "7,820원"),
            f"장바구니 단가 {shown[0]} · 상세 회원가 {shown[1]} / 장바구니 합계 {shown[2]} · 주문 금액 {shown[3]} "
            f"— 규칙: 단가 3,910원, 합계 7,820원",
        )

    # 기능: 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 (G1) · F-PRICING-006 · T-PRICING-006-REG-001
    def test_g1_all_screens_follow_rate_setting(self):
        # Given: 테스트 안에서만 골드 할인율을 15%로 덮어쓴다(운영 설정은 바꾸지 않는다 — 제약 3)
        with override_settings(MEMBER_DISCOUNT_RATES={"basic": 0, "gold": 15}):
            # When: 골드로 2개를 담아 목록 → 상세 → 장바구니 → 주문까지 화면을 연다
            seen = screen_prices(self.client, self.walnut.slug, quantity=2, tier="gold")
        # Then: 다섯 곳 모두 15% 규칙 값(4,350 × 85 ÷ 100 = 3,697.5 → 3,690원, 「골드 회원 15% 할인」)을 따른다
        report = follow_report(seen)
        following = sum(ok for ok, _ in report.values())
        self.assertEqual(following, len(report),
                         f"따르는 화면 {following}곳 / {len(report)}곳 — {describe_follow(report)}")

    # 기능: 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 (G2) · F-PRICING-007 · T-PRICING-007-REG-001
    def test_g2_rate_read_from_one_setting(self):
        # Given: 앱 코드(catalog/의 .py · templates/의 .html)
        # When: 설정 참조와 하드코딩(0.9 · 10%)을 찾는다
        found = source_report()
        reads, literals = found["setting_reads"], found["literals"]
        # Then: 설정 참조 정확히 1곳, 하드코딩 0곳
        message = (f"설정 참조 {len(reads)}곳(1곳이어야 한다) · 하드코딩 {len(literals)}곳(0곳이어야 한다) "
                   f"— 설정 참조 위치: {reads} · 하드코딩 위치: {literals}")
        self.assertEqual(len(reads), 1, message)
        self.assertEqual(len(literals), 0, message)
