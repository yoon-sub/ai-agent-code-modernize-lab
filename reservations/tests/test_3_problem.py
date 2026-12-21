"""문제 3 픽업 예약 — 재현 테스트(고치기 전에는 실패가 정상, 고친 뒤 통과).

정답은 업무 규칙(docs/rules-3.md RP1 · RP6 · 제약 1 · 2)으로 정한 결과다. 지금 화면의 결과(월요일 예약 완료 ·
한도를 넘긴 예약 완료)를 정답으로 옮겨 적지 않는다.
- 지금 시각은 2026-12-01(화) 14:00(서울)으로 고정한다.
- 행마다 저장을 되돌려(transaction.atomic + set_rollback) 앞 행의 예약이 다음 행에 섞이지 않게 한다.
"""

from django.db import transaction
from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity, Reservation
from reservations.tests.flow import at, frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"  # 화요일, 서울 시각
SLUG = "walnut-campagne"
DONE = "예약 완료"  # 접수되면 결과 문구가 이 말로 시작한다(뒤에 확인 번호)
MSG_OVER_2 = "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개)."  # RP6: 12 - 10 = 2
SAVED_ONE = {"reservations": 1, "notifications": 1}  # 제약 2: 접수 = 예약 1건 + 매장 알림 1건
SAVED_NONE = {"reservations": 0, "notifications": 0}  # 제약 2: 거절 = 아무것도 저장하지 않는다


class PickupProblem(TestCase):
    longMessage = False  # 실패하면 테스트가 붙인 한 줄(입력 · 규칙 문구 · 화면 문구)만 보이게

    def setUp(self):
        # Given(공통): 본점 08:00~20:00 · 월요일 휴무, 호두 깜빠뉴 본점 하루 한도 12개
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        self.category = make_category("빵", "bread", display_order=1)
        self.product = make_product("호두 깜빠뉴", self.category, price=6500, slug=SLUG)
        DailyCapacity.objects.create(store=self.store, product=self.product, daily_limit=12)

    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 (C1) · F-PICKUP-008 · T-PICKUP-008-REG-001
    def test_c1_closed_weekday_main_store(self):
        closed = "선택한 날(월요일)은 본점 휴무일입니다."  # RP1: 본점 휴무 요일 0 = 월요일
        for pickup_date, label, pickup_time, expected in [
            ("2026-12-07", "월", "11:00", closed),  # 휴무 요일 → 거절
            ("2026-12-06", "일", "11:00", DONE),  # 휴무가 아닌 요일 → 접수
            ("2026-12-07", "월", "07:59", closed),  # 휴무 + 영업시간 밖 → 휴무 안내가 먼저(제약 1: RP1 → RP2)
        ]:
            case = f"본점 {pickup_date}({label}) {pickup_time} 2개"
            with self.subTest(case), transaction.atomic():
                # Given: 그날 예약 0개
                before = saved_counts()
                # When
                with frozen_now(NOW):
                    result = reserve(self.client, self.store, SLUG, 2, pickup_date, pickup_time)
                after = saved_counts()
                # Then
                shown = result["message"]
                self.assertEqual(DONE if result["ok"] else shown, expected, f"{case}: 규칙 「{expected}」 / 화면 「{shown}」")
                saved = {k: after[k] - before[k] for k in after}
                want = SAVED_ONE if expected == DONE else SAVED_NONE
                self.assertEqual(saved, want, f"{case}: 규칙 저장 {want['reservations']}건 / 저장 예약 {saved['reservations']}건 · 알림 {saved['notifications']}건")
                transaction.set_rollback(True)

    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 (C1) · F-PICKUP-008 · T-PICKUP-008-REG-002
    def test_c1_closed_weekday_follows_store_setting(self):
        # Given: 휴무 요일이 다른 매장 — 강남점 08:00~20:00 · 일요일(6) 휴무. 요일 번호가 고정값이 아님을 확인한다
        other = make_pickup_store("강남점", opens=8, closes=20, closed_weekday=6)
        closed = "선택한 날(일요일)은 강남점 휴무일입니다."  # RP1: 6 = 일요일
        for pickup_date, label, expected in [
            ("2026-12-06", "일", closed),  # 휴무 요일 → 거절
            ("2026-12-07", "월", DONE),  # 휴무가 아닌 요일 → 접수
        ]:
            case = f"강남점 {pickup_date}({label}) 11:00 2개"
            with self.subTest(case), transaction.atomic():
                before = saved_counts()
                # When
                with frozen_now(NOW):
                    result = reserve(self.client, other, SLUG, 2, pickup_date, "11:00")
                after = saved_counts()
                # Then
                shown = result["message"]
                self.assertEqual(DONE if result["ok"] else shown, expected, f"{case}: 규칙 「{expected}」 / 화면 「{shown}」")
                saved = {k: after[k] - before[k] for k in after}
                want = SAVED_ONE if expected == DONE else SAVED_NONE
                self.assertEqual(saved, want, f"{case}: 규칙 저장 {want['reservations']}건 / 저장 예약 {saved['reservations']}건 · 알림 {saved['notifications']}건")
                transaction.set_rollback(True)

    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다 (C2) · F-PICKUP-009 · T-PICKUP-009-REG-001
    def test_c2_daily_total_across_times(self):
        for quantity, expected in [
            (3, MSG_OVER_2),  # 10 + 3 = 13 > 12 → 남은 수량 2개 안내
            (2, DONE),  # 10 + 2 = 12 ≤ 12 → 한도를 딱 채운다(E9)
        ]:
            case = f"한도 12개, 2026-12-02 11:00에 10개가 있을 때 12:00에 {quantity}개"
            with self.subTest(case), transaction.atomic():
                # Given: 같은 날 다른 시각(11:00)에 먼저 잡힌 예약 10개
                Reservation.objects.create(store=self.store, product=self.product, quantity=10,
                                           pickup_at=at("2026-12-02 11:00"), created_at=at(NOW))
                before = saved_counts()
                # When
                with frozen_now(NOW):
                    result = reserve(self.client, self.store, SLUG, quantity, "2026-12-02", "12:00")
                after = saved_counts()
                # Then
                shown = result["message"]
                self.assertEqual(DONE if result["ok"] else shown, expected, f"{case}: 규칙 「{expected}」 / 화면 「{shown}」")
                saved = {k: after[k] - before[k] for k in after}
                want = SAVED_ONE if expected == DONE else SAVED_NONE
                self.assertEqual(saved, want, f"{case}: 규칙 저장 {want['reservations']}건 / 저장 예약 {saved['reservations']}건 · 알림 {saved['notifications']}건")
                transaction.set_rollback(True)

    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다 (C2) · F-PICKUP-009 · T-PICKUP-009-REG-002
    def test_c2_daily_total_by_seoul_date(self):
        # 「그날」은 서울 날짜다. 서울 08:00은 UTC로 전날 23:00이라, UTC로 날짜를 자르면 두 행이 모두 틀린다.
        for prior, quantity, expected in [
            ("2026-12-02 08:00", 3, MSG_OVER_2),  # 같은 서울 날짜 08:00의 10개도 더한다: 10 + 3 = 13 > 12
            ("2026-12-03 08:00", 10, DONE),  # 다음 날 08:00(UTC로는 12-02 23:00)의 10개는 세지 않는다: 0 + 10 = 10 ≤ 12
        ]:
            case = f"한도 12개, {prior}에 10개가 있을 때 2026-12-02 12:00에 {quantity}개"
            with self.subTest(case), transaction.atomic():
                # Given: 서울 08:00(영업 시작 시각)에 먼저 잡힌 예약 10개
                Reservation.objects.create(store=self.store, product=self.product, quantity=10,
                                           pickup_at=at(prior), created_at=at(NOW))
                before = saved_counts()
                # When
                with frozen_now(NOW):
                    result = reserve(self.client, self.store, SLUG, quantity, "2026-12-02", "12:00")
                after = saved_counts()
                # Then
                shown = result["message"]
                self.assertEqual(DONE if result["ok"] else shown, expected, f"{case}: 규칙 「{expected}」 / 화면 「{shown}」")
                saved = {k: after[k] - before[k] for k in after}
                want = SAVED_ONE if expected == DONE else SAVED_NONE
                self.assertEqual(saved, want, f"{case}: 규칙 저장 {want['reservations']}건 / 저장 예약 {saved['reservations']}건 · 알림 {saved['notifications']}건")
                transaction.set_rollback(True)

    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다 (C2) · F-PICKUP-009 · T-PICKUP-009-REG-003
    def test_c2_other_day_not_counted(self):
        case = "한도 12개, 2026-12-03 11:00에 10개가 있을 때 2026-12-02 12:00에 10개"
        # Given: 다른 날(12-03) 11:00에 먼저 잡힌 예약 10개
        Reservation.objects.create(store=self.store, product=self.product, quantity=10,
                                   pickup_at=at("2026-12-03 11:00"), created_at=at(NOW))
        before = saved_counts()
        # When
        with frozen_now(NOW):
            result = reserve(self.client, self.store, SLUG, 10, "2026-12-02", "12:00")
        after = saved_counts()
        # Then: 그날(12-02) 합계 0 + 10 = 10 ≤ 12 → 예약 완료
        shown = result["message"]
        self.assertEqual(DONE if result["ok"] else shown, DONE, f"{case}: 규칙 「{DONE}」 / 화면 「{shown}」")
        saved = {k: after[k] - before[k] for k in after}
        self.assertEqual(saved, SAVED_ONE, f"{case}: 규칙 저장 1건 / 저장 예약 {saved['reservations']}건 · 알림 {saved['notifications']}건")
