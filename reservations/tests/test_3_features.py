"""문제 3 픽업 예약 — 회귀 테스트(고치기 전후 모두 통과).

정답은 업무 규칙(docs/rules-3.md)으로 정한 결과이고, 데이터는 notes/keep-3.md 의 정답 데이터셋 그대로다(한 줄 = subTest 한 행).
화면의 결과 문구(reserve)와 저장된 수(saved_counts)로만 확인한다. 쿼리 모양이나 함수 이름은 보지 않는다.
- 지금 시각은 모든 테스트에서 2026-12-01(화) 14:00(서울)으로 고정한다.
- 픽업 날짜는 화~토요일만 쓴다 — 월 · 일요일은 이번에 고칠 휴무 요일 판단(재현 테스트 C1)이 걸려 있다.
- 행마다 저장을 되돌려(transaction.atomic + set_rollback) 앞 행의 예약이 다음 행의 하루 합계에 섞이지 않게 한다.
"""

import re

from django.db import transaction
from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity, Reservation
from reservations.tests.flow import at, frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"  # 화요일, 서울 시각
SLUG = "walnut-campagne"
DONE = "예약 완료"  # 접수되면 결과 문구가 이 말로 시작한다(뒤에 확인 번호)
MSG_HOURS = "픽업 시각은 08:00~19:30 사이여야 합니다."  # RP2: 20:00 - 30분 = 19:30
MSG_LEAD = "픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다."  # RP3
MSG_DAYS = "픽업은 오늘부터 7일 이내로만 예약할 수 있습니다."  # RP4
MSG_QUANTITY = "한 번에 1~10개까지 예약할 수 있습니다."  # RP5
MSG_OVER_2 = "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개)."  # RP6: 12 - 10 = 2
MSG_INPUT = "입력을 확인해 주세요(매장, 상품, 수량, 날짜, 시각)."
SAVED_ONE = {"reservations": 1, "notifications": 1}  # 제약 2: 접수 = 예약 1건 + 매장 알림 1건
SAVED_NONE = {"reservations": 0, "notifications": 0}  # 제약 2: 거절 = 아무것도 저장하지 않는다

STATUS_TABLE = re.compile(r'id="reservation-status">(.*?)</table>', re.S)
STATUS_ROW = re.compile(r"<tr>(.*?)</tr>", re.S)
STATUS_CELL = re.compile(r'<td[^>]*data-col="(\w+)"[^>]*>(.*?)</td>', re.S)
TAG = re.compile(r"<[^>]+>")


class PickupFeatures(TestCase):
    longMessage = False  # 실패하면 테스트가 붙인 한 줄(입력 · 규칙 문구 · 화면 문구)만 보이게

    def setUp(self):
        # Given(공통): 본점 08:00~20:00 · 월요일 휴무, 호두 깜빠뉴 본점 하루 한도 12개
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        self.category = make_category("빵", "bread", display_order=1)
        self.product = make_product("호두 깜빠뉴", self.category, price=6500, slug=SLUG)
        DailyCapacity.objects.create(store=self.store, product=self.product, daily_limit=12)

    # 기능: 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 (OK) · F-PICKUP-001 · T-PICKUP-001-FUNC-001
    def test_ok_accepts_valid_reservation_and_notifies(self):
        # Given: 정답 데이터셋 — 수요일(12-02) 11:00, 2개, 그날 예약 0개
        case = "2026-12-02(수) 11:00 2개"
        # When
        with frozen_now(NOW):
            result = reserve(self.client, self.store, SLUG, 2, "2026-12-02", "11:00")
        # Then: 예약 완료 문구와 확인 번호, 예약 1건 · 알림 1건
        expected = "예약 완료: 확인 번호 P00001"
        self.assertEqual(result["message"], expected, f"{case}: 규칙 「{expected}」 / 화면 「{result['message']}」")
        counts = saved_counts()
        self.assertEqual(counts, SAVED_ONE, f"{case}: 규칙 예약 1건 · 알림 1건 / 저장 예약 {counts['reservations']}건 · 알림 {counts['notifications']}건")

    # 기능: 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 (RP2) · F-PICKUP-002 · T-PICKUP-002-FUNC-001
    def test_rp2_pickup_time_within_hours(self):
        for pickup_time, expected in [
            ("19:30", DONE),  # 마감 30분 전 시각(포함)
            ("19:31", MSG_HOURS),  # 한 칸 넘음
            ("08:00", DONE),  # 여는 시각(포함)
            ("07:59", MSG_HOURS),  # 한 칸 넘음
        ]:
            case = f"2026-12-02(수) {pickup_time} 2개"
            with self.subTest(case), transaction.atomic():
                # Given: 그날 예약 0개
                before = saved_counts()
                # When
                with frozen_now(NOW):
                    result = reserve(self.client, self.store, SLUG, 2, "2026-12-02", pickup_time)
                after = saved_counts()
                # Then
                shown = result["message"]
                self.assertEqual(DONE if result["ok"] else shown, expected, f"{case}: 규칙 「{expected}」 / 화면 「{shown}」")
                saved = {k: after[k] - before[k] for k in after}
                want = SAVED_ONE if expected == DONE else SAVED_NONE
                self.assertEqual(saved, want, f"{case}: 규칙 저장 {want['reservations']}건 / 저장 예약 {saved['reservations']}건 · 알림 {saved['notifications']}건")
                transaction.set_rollback(True)

    # 기능: 픽업은 지금부터 2시간 뒤부터 받는다 (RP3) · F-PICKUP-003 · T-PICKUP-003-FUNC-001
    def test_rp3_lead_time_two_hours(self):
        for pickup_time, expected in [
            ("16:00", DONE),  # 14:00 + 2시간 — 정확히 2시간 뒤(포함)
            ("15:59", MSG_LEAD),  # 한 칸 넘음
        ]:
            case = f"지금 14:00, 2026-12-01(화) {pickup_time} 2개"
            with self.subTest(case), transaction.atomic():
                # Given: 그날 예약 0개
                before = saved_counts()
                # When
                with frozen_now(NOW):
                    result = reserve(self.client, self.store, SLUG, 2, "2026-12-01", pickup_time)
                after = saved_counts()
                # Then
                shown = result["message"]
                self.assertEqual(DONE if result["ok"] else shown, expected, f"{case}: 규칙 「{expected}」 / 화면 「{shown}」")
                saved = {k: after[k] - before[k] for k in after}
                want = SAVED_ONE if expected == DONE else SAVED_NONE
                self.assertEqual(saved, want, f"{case}: 규칙 저장 {want['reservations']}건 / 저장 예약 {saved['reservations']}건 · 알림 {saved['notifications']}건")
                transaction.set_rollback(True)

    # 기능: 픽업 날짜는 오늘부터 7일 이내만 받는다 (RP4) · F-PICKUP-004 · T-PICKUP-004-FUNC-001
    def test_rp4_within_seven_days(self):
        for pickup_date, label, expected in [
            ("2026-12-08", "7일째(화)", DONE),  # 12-01 + 7일(포함)
            ("2026-12-09", "8일째(수)", MSG_DAYS),  # 한 칸 넘음
        ]:
            case = f"{pickup_date} {label} 11:00 2개"
            with self.subTest(case), transaction.atomic():
                # Given: 그날 예약 0개
                before = saved_counts()
                # When
                with frozen_now(NOW):
                    result = reserve(self.client, self.store, SLUG, 2, pickup_date, "11:00")
                after = saved_counts()
                # Then
                shown = result["message"]
                self.assertEqual(DONE if result["ok"] else shown, expected, f"{case}: 규칙 「{expected}」 / 화면 「{shown}」")
                saved = {k: after[k] - before[k] for k in after}
                want = SAVED_ONE if expected == DONE else SAVED_NONE
                self.assertEqual(saved, want, f"{case}: 규칙 저장 {want['reservations']}건 / 저장 예약 {saved['reservations']}건 · 알림 {saved['notifications']}건")
                transaction.set_rollback(True)

    # 기능: 한 번에 1~10개만 받는다 (RP5) · F-PICKUP-005 · T-PICKUP-005-FUNC-001
    def test_rp5_quantity_one_to_ten(self):
        for quantity, expected in [
            (1, DONE),  # 아래 끝(포함)
            (10, DONE),  # 위 끝(포함) — 한도 12개 안
            (0, MSG_QUANTITY),  # 아래로 한 칸 넘음
            (11, MSG_QUANTITY),  # 위로 한 칸 넘음
        ]:
            case = f"2026-12-02(수) 11:00 {quantity}개"
            with self.subTest(case), transaction.atomic():
                # Given: 그날 예약 0개
                before = saved_counts()
                # When
                with frozen_now(NOW):
                    result = reserve(self.client, self.store, SLUG, quantity, "2026-12-02", "11:00")
                after = saved_counts()
                # Then
                shown = result["message"]
                self.assertEqual(DONE if result["ok"] else shown, expected, f"{case}: 규칙 「{expected}」 / 화면 「{shown}」")
                saved = {k: after[k] - before[k] for k in after}
                want = SAVED_ONE if expected == DONE else SAVED_NONE
                self.assertEqual(saved, want, f"{case}: 규칙 저장 {want['reservations']}건 / 저장 예약 {saved['reservations']}건 · 알림 {saved['notifications']}건")
                transaction.set_rollback(True)

    # 기능: 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 (RP6) · F-PICKUP-006 · T-PICKUP-006-FUNC-001
    def test_rp6_same_time_daily_limit(self):
        for has_limit, quantity, expected in [
            (True, 2, DONE),  # 한도 12개: 10 + 2 = 12 ≤ 12(한도를 딱 채움)
            (True, 3, MSG_OVER_2),  # 한 칸 넘음: 10 + 3 = 13 > 12, 남은 수량 12 - 10 = 2개
            (False, 10, DONE),  # 한도 행 없음 → 기본 20개: 10 + 10 = 20 ≤ 20
            (False, 11, MSG_QUANTITY),  # 11개는 수량 규칙(RP5)이 먼저 걸린다(제약 1)
        ]:
            limit = "한도 12개" if has_limit else "한도 행 없음(기본 20개)"
            case = f"{limit}, 2026-12-02(수) 11:00에 10개가 있을 때 같은 시각 {quantity}개"
            with self.subTest(case), transaction.atomic():
                # Given: 같은 날 같은 시각에 먼저 잡힌 예약 10개
                product = self.product if has_limit else make_product("우유 식빵", self.category, price=4000, slug="milk-bread")
                Reservation.objects.create(store=self.store, product=product, quantity=10,
                                           pickup_at=at("2026-12-02 11:00"), created_at=at(NOW))
                before = saved_counts()
                # When
                with frozen_now(NOW):
                    result = reserve(self.client, self.store, product.slug, quantity, "2026-12-02", "11:00")
                after = saved_counts()
                # Then
                shown = result["message"]
                self.assertEqual(DONE if result["ok"] else shown, expected, f"{case}: 규칙 「{expected}」 / 화면 「{shown}」")
                saved = {k: after[k] - before[k] for k in after}
                want = SAVED_ONE if expected == DONE else SAVED_NONE
                self.assertEqual(saved, want, f"{case}: 규칙 저장 {want['reservations']}건 / 저장 예약 {saved['reservations']}건 · 알림 {saved['notifications']}건")
                transaction.set_rollback(True)

    # 기능: 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 (PRIO) · F-PICKUP-007 · T-PICKUP-007-FUNC-001
    def test_prio_first_rule_message_only(self):
        for quantity, pickup_date, pickup_time, expected in [
            (11, "2026-12-09", "07:59", MSG_QUANTITY),  # RP5 · RP4 · RP2 위반 → 수량 안내만
            (2, "2026-12-09", "07:59", MSG_DAYS),  # RP4 · RP2 위반 → 7일 안내만
            (2, "2026-12-01", "07:59", MSG_HOURS),  # RP2 · RP3 위반(지금부터 2시간 안) → 영업시간 안내만
        ]:
            case = f"{pickup_date} {pickup_time} {quantity}개"
            with self.subTest(case), transaction.atomic():
                # Given: 그날 예약 0개
                before = saved_counts()
                # When
                with frozen_now(NOW):
                    result = reserve(self.client, self.store, SLUG, quantity, pickup_date, pickup_time)
                after = saved_counts()
                # Then: 결과 문구 전체가 안내 하나와 같다(다른 안내가 덧붙지 않는다)
                shown = result["message"]
                self.assertEqual(shown, expected, f"{case}: 규칙 「{expected}」 / 화면 「{shown}」")
                saved = {k: after[k] - before[k] for k in after}
                self.assertEqual(saved, SAVED_NONE, f"{case}: 규칙 저장 0건 / 저장 예약 {saved['reservations']}건 · 알림 {saved['notifications']}건")
                transaction.set_rollback(True)

    # 기능: 「예약 현황」 표는 픽업 날짜 · 매장 · 상품별 합계와 한도를 보여 준다 (새 기능) · F-PICKUP-010 · T-PICKUP-010-INT-001
    def test_ok_status_table_shows_daily_total(self):
        # Given: 한도 12개, 아직 예약 없음
        with frozen_now(NOW):
            empty_html = self.client.get("/reservations/new/").content.decode("utf-8")
        self.assertIn("아직 예약이 없습니다.", STATUS_TABLE.search(empty_html).group(1), "예약 전: 규칙 「아직 예약이 없습니다.」 / 화면에 없음")
        # When: 예약 화면에서 12-02 11:00에 10개를 예약하고, 예약 화면을 다시 연다
        with frozen_now(NOW):
            result = reserve(self.client, self.store, SLUG, 10, "2026-12-02", "11:00")
            html = self.client.get("/reservations/new/").content.decode("utf-8")
        self.assertTrue(result["ok"], f"2026-12-02(수) 11:00 10개: 규칙 「예약 완료」 / 화면 「{result['message']}」")
        # Then: 표에 한 행 — 12-02(수) · 합계 10개 · 한도 12개 · 한도 초과 표시 없음
        rows = [
            {col: " ".join(TAG.sub("", text).split()) for col, text in STATUS_CELL.findall(row)}
            for row in STATUS_ROW.findall(STATUS_TABLE.search(html).group(1))
            if "data-col" in row
        ]
        expected = [{"date": "12-02(수)", "store": "본점 (08:00~20:00, 월요일 휴무)", "product": "호두 깜빠뉴",
                     "total": "10개", "limit": "12개", "state": "정상"}]
        self.assertEqual(rows, expected, f"예약 현황 표: 규칙 {expected} / 화면 {rows}")
        self.assertNotIn("한도 초과", html, "합계 10개 ≤ 한도 12개: 규칙 「한도 초과」 없음 / 화면에 「한도 초과」가 있다")

    # 기능: 잘못된 입력은 거절하고 저장하지 않는다 (새 기능) · F-PICKUP-011 · T-PICKUP-011-FUNC-001
    def test_ok_invalid_input_rejected(self):
        # Given: 정답 데이터셋 — 날짜 「2026-13-40」(없는 날짜)
        case = "날짜 2026-13-40 11:00 2개"
        # When
        with frozen_now(NOW):
            result = reserve(self.client, self.store, SLUG, 2, "2026-13-40", "11:00")
        # Then
        self.assertEqual(result["message"], MSG_INPUT, f"{case}: 규칙 「{MSG_INPUT}」 / 화면 「{result['message']}」")
        counts = saved_counts()
        self.assertEqual(counts, SAVED_NONE, f"{case}: 규칙 저장 0건 / 저장 예약 {counts['reservations']}건 · 알림 {counts['notifications']}건")

    # 기능: 픽업 예약 화면이 열리고 기본값이 채워진다 (새 기능) · F-COMMON-002 · T-COMMON-002-FUNC-001
    def test_ok_reservation_page_opens_with_defaults(self):
        # Given: 지금 2026-12-01(화) 14:00
        # When: 예약 화면을 연다
        with frozen_now(NOW):
            response = self.client.get("/reservations/new/")
        html = response.content.decode("utf-8")
        # Then: 응답 200 · 날짜 내일(2026-12-02) · 시각 11:00 · 수량 1
        self.assertEqual(response.status_code, 200, f"예약 화면: 규칙 응답 200 / 화면 응답 {response.status_code}")
        for field, expected in [("pickup_date", "2026-12-02"), ("pickup_time", "11:00"), ("quantity", "1")]:
            with self.subTest(field):
                found = re.search(rf'id="{field}"[^>]*value="([^"]*)"', html)
                shown = found.group(1) if found else "(칸 없음)"
                self.assertEqual(shown, expected, f"예약 화면 {field} 기본값: 규칙 「{expected}」 / 화면 「{shown}」")
