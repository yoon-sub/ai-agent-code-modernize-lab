"""문제 1 상품 목록 — 회귀 테스트(고치기 전후 모두 통과).

정답은 업무 규칙(docs/rules-1.md)으로 계산한 값이고, 데이터는 notes/keep-1.md 의 정답 데이터셋 그대로다.
화면에 보이는 글자(read_rows)로만 확인하고, 쿼리 모양이나 함수 이름은 보지 않는다.
"""

import re

from django.test import TestCase

from catalog.models import Review, Stock
from catalog.tests.factories import make_category, make_product, make_store
from catalog.tests.pages import by_name, names, read_rows

RATING_HEAD = re.compile(r"<h2>리뷰\s*<span[^>]*>(.*?)</span>", re.S)


def list_rows(client, url="/products/"):
    return read_rows(client.get(url).content)


def detail_rating(client, slug):
    found = RATING_HEAD.search(client.get(f"/products/{slug}/").content.decode("utf-8"))
    return " ".join(found.group(1).split()) if found else None


class ProductListFeatures(TestCase):
    # 기능: 판매 중인 상품만 목록에 보인다 (R1) · F-CATALOG-001 · T-CATALOG-001-FUNC-001
    def test_r1_only_active_products_listed(self):
        cake = make_category("케이크", "cake", display_order=1)
        for i in range(5):
            make_product(f"판매 상품 {i}", cake)
        make_product("판매 중지 상품", cake, is_active=False)

        rows = list_rows(self.client)

        self.assertEqual(len(rows), 5, "판매 중 5개 + 판매 중지 1개 → 5줄이어야 한다")
        self.assertNotIn("판매 중지 상품", names(rows))

    # 기능: 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다 (R2) · F-CATALOG-002 · T-CATALOG-002-FUNC-001
    def test_r2_category_order_then_name(self):
        bread = make_category("식빵", "bread", display_order=2)
        cake = make_category("케이크", "cake", display_order=1)
        make_product("우유 식빵", bread)
        make_product("호두 롤", cake)
        make_product("녹차 롤", cake)

        self.assertEqual(names(list_rows(self.client)), ["녹차 롤", "호두 롤", "우유 식빵"])

    # 기능: 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다 (R3) · F-CATALOG-003 · T-CATALOG-003-FUNC-001
    def test_r3_ingredients_sorted_and_limited(self):
        cake = make_category("케이크", "cake")
        make_product("재료 셋", cake, ingredients=["버터", "달걀", "밀가루"])
        make_product("재료 넷", cake, ingredients=["설탕", "버터", "달걀", "밀가루"])
        make_product("재료 다섯", cake, ingredients=["호두", "버터", "밀가루", "설탕", "달걀"])

        rows = by_name(list_rows(self.client))

        for name, expected in [
            ("재료 셋", "달걀, 밀가루, 버터"),  # 경계: 딱 3개면 「외」가 붙지 않는다
            ("재료 넷", "달걀, 밀가루, 버터 외 1개"),  # 경계 한 칸 위
            ("재료 다섯", "달걀, 밀가루, 버터 외 2개"),  # 넣은 순서와 다른 가나다순
        ]:
            with self.subTest(product=name):
                self.assertEqual(rows[name]["ingredients"], expected)

    # 기능: 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다 (R4) · F-CATALOG-004 · T-CATALOG-004-FUNC-001
    def test_r4_stock_open_stores_only(self):
        cake = make_category("케이크", "cake")
        main, gangnam, suwon = make_store("본점"), make_store("강남점"), make_store("수원점", is_open=False)
        # 리뷰도 여러 개 둔다: 재고와 리뷰를 한 쿼리에 JOIN하면 재고 합계가 부풀려지는 실수를 잡는다
        make_product("호두 롤", cake, stocks=[(main, 3), (gangnam, 4), (suwon, 10)], reviews=[4, 4, 5, 4, (1, True)])
        make_product("휴업 재고만", cake, stocks=[(suwon, 5)])
        make_product("재고 0개", cake, stocks=[(main, 0)])
        make_product("재고 1개", cake, stocks=[(main, 1)])

        rows = by_name(list_rows(self.client))

        for name, expected in [
            ("호두 롤", "7개"),  # 3 + 4, 휴업 10 제외
            ("휴업 재고만", "품절"),
            ("재고 0개", "품절"),  # 경계: 0이면 품절
            ("재고 1개", "1개"),  # 경계 한 칸 위
        ]:
            with self.subTest(product=name):
                self.assertEqual(rows[name]["stock"], expected)

    # 기능: 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다 (R5) · F-CATALOG-005 · T-CATALOG-005-FUNC-001
    def test_r5_rating_in_list(self):
        cake = make_category("케이크", "cake")
        store = make_store("본점")
        make_product("호두 롤", cake, stocks=[(store, 3), (make_store("강남점"), 4)], reviews=[4, 4, 5, 4, (1, True)])
        make_product("리뷰 없음 상품", cake)
        make_product("숨김 리뷰만", cake, reviews=[(1, True)])
        make_product("리뷰 하나", cake, reviews=[5])

        rows = by_name(list_rows(self.client))

        for name, expected in [
            ("호두 롤", "4.3 (4)"),  # (4+4+5+4)/4 = 4.25 → 둘째 자리에서 반올림 4.3, 숨김 1점 제외
            ("리뷰 없음 상품", "리뷰 없음"),
            ("숨김 리뷰만", "리뷰 없음"),
            ("리뷰 하나", "5.0 (1)"),
        ]:
            with self.subTest(product=name):
                self.assertEqual(rows[name]["rating"], expected)

    # 기능: 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다 (R5) · F-CATALOG-005 · T-CATALOG-005-FUNC-002
    def test_r5_rating_in_detail(self):
        cake = make_category("케이크", "cake")
        walnut = make_product("호두 롤", cake, reviews=[4, 4, 5, 4, (1, True)])
        empty = make_product("리뷰 없음 상품", cake)

        self.assertEqual(detail_rating(self.client, walnut.slug), "4.3 (4)")
        self.assertEqual(detail_rating(self.client, empty.slug), "리뷰 없음")

    # 기능: 상품명을 누르면 그 상품의 상세 화면으로 간다 (R6) · F-CATALOG-006 · T-CATALOG-006-FUNC-001
    def test_r6_name_links_to_detail(self):
        cake = make_category("케이크", "cake")
        make_product("호두 케이크", cake, slug="cake-001")

        row = by_name(list_rows(self.client))["호두 케이크"]

        self.assertEqual(row["href"], "/products/cake-001/")
        self.assertEqual(self.client.get(row["href"]).status_code, 200)

    # 기능: 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 (R7) · F-CATALOG-007 · T-CATALOG-007-FUNC-001
    def test_r7_changes_show_on_next_request(self):
        cake = make_category("케이크", "cake")
        main, gangnam = make_store("본점"), make_store("강남점")
        product = make_product("호두 롤", cake, stocks=[(main, 3), (gangnam, 4)], reviews=[4, 4, 5, 4])
        before = by_name(list_rows(self.client))["호두 롤"]
        self.assertEqual((before["stock"], before["rating"]), ("7개", "4.3 (4)"))

        Stock.objects.filter(product=product, store=main).update(quantity=8)
        Review.objects.create(product=product, rating=5)

        after = by_name(list_rows(self.client))["호두 롤"]
        self.assertEqual(after["stock"], "12개")  # 8 + 4
        self.assertEqual(after["rating"], "4.4 (5)")  # (4+4+5+4+5)/5 = 4.4
