"""ID 검사 — 상품 목록 · 회원가 · 공통 기능(CATALOG · PRICING · COMMON)의 매핑과 테스트 주석."""

from django.test import SimpleTestCase

from catalog.tests import ids

DOMAINS = ("CATALOG", "PRICING", "COMMON")


class CatalogPricingIds(SimpleTestCase):
    # 기능 ID · 테스트 ID가 형식에 맞고, 테스트 ID가 자기 행의 기능을 가리킨다
    def test_ids_format(self):
        self.assertEqual(ids.format_problems(DOMAINS), [])

    # 같은 ID가 매핑이나 테스트 주석에 두 번 나오지 않는다
    def test_ids_unique(self):
        self.assertEqual(ids.duplicate_problems(DOMAINS), [])

    # 매핑의 「테스트 ID → 이름」과 테스트 위 주석이 서로 맞는다
    def test_ids_match_test_comments(self):
        self.assertEqual(ids.link_problems(DOMAINS), [])
