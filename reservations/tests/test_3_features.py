"""문제 3 픽업 예약 — 회귀 테스트(지킬 기능). 검증 기준: harness/CONTRACT-3.md."""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity, Reservation
from reservations.tests.flow import at, frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"  # 화요일
DONE = "예약 완료"
MSG_QUANTITY = "한 번에 1~10개까지 예약할 수 있습니다."
MSG_RANGE = "픽업은 오늘부터 7일 이내로만 예약할 수 있습니다."
MSG_HOURS = "픽업 시각은 08:00~19:30 사이여야 합니다."
MSG_LEAD = "픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다."
MSG_OVER = "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 {}개)."

ACCEPTED = (DONE, 1, 1)  # (안내, 늘어난 예약 수, 늘어난 알림 수)


def rejected(message):
    return (message, 0, 0)


class PickupRegressionTest(TestCase):
    def setUp(self):
        self.bread = make_category("빵", "bread")
        self.walnut = make_product("호두 깜빠뉴", self.bread, slug="walnut-campagne")
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        DailyCapacity.objects.create(store=self.store, product=self.walnut, daily_limit=12)

    def outcome(self, pickup, quantity, prior=(), product=None):
        """예약을 비우고 「먼저 있던 예약」을 넣은 뒤 본점에 예약을 보낸다. prior = [(일시, 수량, 매장, 상품)]."""
        Reservation.objects.all().delete()  # subTest 행 사이에 예약이 쌓이지 않게
        for when, count, store, item in prior:
            Reservation.objects.create(store=store or self.store, product=item or self.walnut,
                                       quantity=count, pickup_at=at(when), created_at=at(NOW))
        before = saved_counts()
        pickup_date, pickup_time = pickup.split(" ")
        with frozen_now(NOW):
            result = reserve(self.client, self.store, (product or self.walnut).slug, quantity, pickup_date, pickup_time)
        after = saved_counts()
        self.last_message = result["message"]
        return (DONE if result["ok"] else result["message"],
                after["reservations"] - before["reservations"],
                after["notifications"] - before["notifications"])

    # 기능: 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 (OK) · F-PICKUP-001 · T-PICKUP-001-FUNC-001
    # 경우: 12-02(수) 11:00 2개 → 「예약 완료: 확인 번호 P00001」 꼴, 예약 1건 · 알림 1건; 12-05(토) 17:00 1개 → 같은 결과
    def test_ok_valid_reservation_is_saved_with_notification(self):
        for pickup, quantity in [("2026-12-02 11:00", 2), ("2026-12-05 17:00", 1)]:
            with self.subTest(pickup=pickup, quantity=quantity):
                # Given: 먼저 있던 예약 없음
                # When
                seen = self.outcome(pickup, quantity)
                # Then
                self.assertEqual(seen, ACCEPTED)
                self.assertRegex(self.last_message, r"^예약 완료: 확인 번호 P\d{5}$")

    # 기능: 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 (RP2) · F-PICKUP-002 · T-PICKUP-002-FUNC-001
    # 경우: 19:30 → 예약 완료; 19:31 → 「픽업 시각은 08:00~19:30 사이여야 합니다.」; 08:00 → 예약 완료; 07:59 → 같은 안내로 거절
    def test_rp2_pickup_time_within_opening_hours(self):
        for time, expected in [("19:30", ACCEPTED), ("19:31", rejected(MSG_HOURS)),
                               ("08:00", ACCEPTED), ("07:59", rejected(MSG_HOURS))]:
            with self.subTest(time=time):
                # Given: 12-02(수), 2개
                # When
                seen = self.outcome(f"2026-12-02 {time}", 2)
                # Then
                self.assertEqual(seen, expected)

    # 기능: 픽업은 지금부터 2시간 뒤부터 받는다 (RP3) · F-PICKUP-003 · T-PICKUP-003-FUNC-001
    # 경우: 지금 12-01 14:00, 픽업 16:00 → 예약 완료; 15:59 → 「픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다.」
    def test_rp3_pickup_needs_two_hours_lead(self):
        for time, expected in [("16:00", ACCEPTED), ("15:59", rejected(MSG_LEAD))]:
            with self.subTest(time=time):
                # Given: 오늘 12-01(화), 2개
                # When
                seen = self.outcome(f"2026-12-01 {time}", 2)
                # Then
                self.assertEqual(seen, expected)

    # 기능: 픽업 날짜는 오늘부터 7일 이내만 받는다 (RP4) · F-PICKUP-004 · T-PICKUP-004-FUNC-001
    # 경우: 12-08(7일째) 11:00 → 예약 완료; 12-09 11:00 → 「픽업은 오늘부터 7일 이내로만 예약할 수 있습니다.」; 12-01(오늘) 16:00 → 예약 완료; 11-30(어제) 16:00 → 같은 안내로 거절
    def test_rp4_pickup_date_within_seven_days(self):
        for pickup, expected in [("2026-12-08 11:00", ACCEPTED), ("2026-12-09 11:00", rejected(MSG_RANGE)),
                                 ("2026-12-01 16:00", ACCEPTED), ("2026-11-30 16:00", rejected(MSG_RANGE))]:
            with self.subTest(pickup=pickup):
                # Given: 2개
                # When
                seen = self.outcome(pickup, 2)
                # Then
                self.assertEqual(seen, expected)

    # 기능: 한 번에 1~10개만 받는다 (RP5) · F-PICKUP-005 · T-PICKUP-005-FUNC-001
    # 경우: 1개 → 예약 완료; 0개 → 「한 번에 1~10개까지 예약할 수 있습니다.」; 10개 → 예약 완료; 11개 → 같은 안내로 거절
    def test_rp5_quantity_from_one_to_ten(self):
        for quantity, expected in [(1, ACCEPTED), (0, rejected(MSG_QUANTITY)),
                                   (10, ACCEPTED), (11, rejected(MSG_QUANTITY))]:
            with self.subTest(quantity=quantity):
                # Given: 12-02(수) 11:00
                # When
                seen = self.outcome("2026-12-02 11:00", quantity)
                # Then
                self.assertEqual(seen, expected)

    # 기능: 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 (RP6) · F-PICKUP-006 · T-PICKUP-006-FUNC-001
    # 경우: 한도 12, 11:00에 10개 있을 때 11:00 2개 → 예약 완료; 3개 → 「남은 수량 2개」; 5개+5개 있을 때 3개 → 「남은 수량 2개」; 12개 있을 때 1개 → 「남은 수량 0개」; 한도 행 없음(20), 18개 있을 때 2개 → 예약 완료; 3개 → 「남은 수량 2개」
    def test_rp6_same_time_over_daily_limit_is_rejected(self):
        baguette = make_product("바게트", self.bread, slug="baguette")  # 한도 행이 없는 상품
        when = "2026-12-02 11:00"
        for product, held, quantity, expected in [
            (self.walnut, [10], 2, ACCEPTED),
            (self.walnut, [10], 3, rejected(MSG_OVER.format(2))),
            (self.walnut, [5, 5], 3, rejected(MSG_OVER.format(2))),
            (self.walnut, [12], 1, rejected(MSG_OVER.format(0))),
            (baguette, [18], 2, ACCEPTED),
            (baguette, [18], 3, rejected(MSG_OVER.format(2))),
        ]:
            with self.subTest(product=product.slug, held=held, quantity=quantity):
                # Given
                prior = [(when, count, None, product) for count in held]
                # When
                seen = self.outcome(when, quantity, prior=prior, product=product)
                # Then
                self.assertEqual(seen, expected)

    # 기능: 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 (PRIO) · F-PICKUP-007 · T-PICKUP-007-FUNC-001
    # 경우: 11개+12-09 → 수량 안내; 11개+12-07(월) → 수량 안내; 11개+07:00 → 수량 안내; 11개+오늘 15:00 → 수량 안내; 11개+한도 참 → 수량 안내; 12-14(월) → 날짜 범위 안내; 12-09 07:00 → 날짜 범위 안내; 11-30 11:00 → 날짜 범위 안내; 오늘 07:59 → 영업시간 안내; 19:31+한도 참 → 영업시간 안내; 오늘 15:00+한도 참 → 2시간 안내
    def test_prio_only_highest_priority_message_is_shown(self):
        for pickup, quantity, full, expected in [
            ("2026-12-09 11:00", 11, False, MSG_QUANTITY),
            ("2026-12-07 11:00", 11, False, MSG_QUANTITY),
            ("2026-12-02 07:00", 11, False, MSG_QUANTITY),
            ("2026-12-01 15:00", 11, False, MSG_QUANTITY),
            ("2026-12-02 11:00", 11, True, MSG_QUANTITY),
            ("2026-12-14 11:00", 2, False, MSG_RANGE),
            ("2026-12-09 07:00", 2, False, MSG_RANGE),
            ("2026-11-30 11:00", 2, False, MSG_RANGE),
            ("2026-12-01 07:59", 2, False, MSG_HOURS),
            ("2026-12-02 19:31", 2, True, MSG_HOURS),
            ("2026-12-01 15:00", 2, True, MSG_LEAD),
        ]:
            with self.subTest(pickup=pickup, quantity=quantity, full=full):
                # Given: full이면 같은 일시에 한도 12개가 이미 차 있다
                prior = [(pickup, 12, None, None)] if full else []
                # When
                seen = self.outcome(pickup, quantity, prior=prior)
                # Then
                self.assertEqual(seen, rejected(expected))

    # 기능: 하루 합계에는 같은 매장 · 상품의 그날 예약만 더한다 (C3) · F-PICKUP-010 · T-PICKUP-010-FUNC-001
    # 경우: 한도 12, 12-02 11:00에 3개 예약 — 다른 매장의 같은 일시 10개 → 예약 완료; 다른 상품의 같은 일시 10개 → 예약 완료; 다음 날 11:00 10개 → 예약 완료; 다음 날 08:00 10개 → 예약 완료; 전날 19:30 10개 → 예약 완료
    def test_c3_total_counts_only_same_store_product_and_day(self):
        other_store = make_pickup_store("서초점", opens=8, closes=20, closed_weekday=0)
        other_product = make_product("바게트", self.bread, slug="baguette")
        for label, when, store, product in [
            ("다른 매장", "2026-12-02 11:00", other_store, None),
            ("다른 상품", "2026-12-02 11:00", None, other_product),
            ("다음 날 11:00", "2026-12-03 11:00", None, None),
            ("다음 날 08:00", "2026-12-03 08:00", None, None),  # UTC로는 12-02
            ("전날 19:30", "2026-12-01 19:30", None, None),
        ]:
            with self.subTest(label):
                # Given
                prior = [(when, 10, store, product)]
                # When
                seen = self.outcome("2026-12-02 11:00", 3, prior=prior)
                # Then
                self.assertEqual(seen, ACCEPTED)
