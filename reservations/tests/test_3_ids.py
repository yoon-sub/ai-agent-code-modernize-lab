"""ID 검사 — 픽업 예약 · 공통 기능(PICKUP · COMMON)의 매핑과 테스트 주석."""

from django.test import SimpleTestCase

from catalog.tests import ids

DOMAINS = ("PICKUP", "COMMON")


class PickupIds(SimpleTestCase):
    # 기능 ID · 테스트 ID가 형식에 맞고, 테스트 ID가 자기 행의 기능을 가리킨다
    def test_ids_format(self):
        self.assertEqual(ids.format_problems(DOMAINS), [])

    # 같은 ID가 매핑이나 테스트 주석에 두 번 나오지 않는다
    def test_ids_unique(self):
        self.assertEqual(ids.duplicate_problems(DOMAINS), [])

    # 매핑의 「테스트 ID → 이름」과 테스트 위 주석이 서로 맞는다
    def test_ids_match_test_comments(self):
        self.assertEqual(ids.link_problems(DOMAINS), [])
