"""문제 1 상품 목록 — 재현 테스트(고치기 전에는 실패가 정상, 고친 뒤 통과)."""

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

from catalog.tests.factories import make_category, make_products, make_store

LIMIT = 8  # 검증 기준 G1의 통과 조건: 쿼리 8개 이하


class ProductListQueryCount(TestCase):
    def count_queries(self):
        with CaptureQueriesContext(connection) as captured:
            response = self.client.get("/products/")
        self.assertEqual(response.status_code, 200)
        return len(captured.captured_queries)

    # 기능: 목록을 여는 쿼리 수가 상품 수와 무관하다 (G1) · F-CATALOG-008 · T-CATALOG-008-REG-001
    def test_g1_query_count_independent_of_products(self):
        category = make_category("대량", "bulk", display_order=1)
        stores = [make_store(), make_store(), make_store(is_open=False)]

        make_products(5, category, stores)
        few = self.count_queries()
        make_products(20, category, stores)
        many = self.count_queries()

        message = f"상품 5개 → 쿼리 {few}개, 상품 25개 → 쿼리 {many}개({many - few}개 증가)"
        self.assertEqual(many, few, message)
        self.assertLessEqual(many, LIMIT, f"{message} — 쿼리가 {LIMIT}개 이하여야 한다")
