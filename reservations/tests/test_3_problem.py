"""문제 3 픽업 예약 — 재현 테스트. 고치기 전에는 실패가 정상이다. 검증 기준: harness/CONTRACT-3.md."""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity, Reservation
from reservations.tests.flow import at, frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"  # 화요일
DONE = "예약 완료"
MSG_CLOSED = "선택한 날({}요일)은 {} 휴무일입니다."
MSG_HOURS = "픽업 시각은 08:00~19:30 사이여야 합니다."
MSG_OVER = "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개)."

ACCEPTED = (DONE, 1, 1)  # (안내, 늘어난 예약 수, 늘어난 알림 수)


def rejected(message):
    return (message, 0, 0)


class PickupProblemTest(TestCase):
    def setUp(self):
        self.walnut = make_product("호두 깜빠뉴", make_category("빵", "bread"), slug="walnut-campagne")
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        DailyCapacity.objects.create(store=self.store, product=self.walnut, daily_limit=12)

    def outcome(self, store, pickup, quantity, prior=()):
        """예약을 비우고 「먼저 있던 예약」 [(일시, 수량)]을 넣은 뒤 화면에 예약을 보낸다."""
        Reservation.objects.all().delete()  # subTest 행 사이에 예약이 쌓이지 않게
        for when, count in prior:
            Reservation.objects.create(store=store, product=self.walnut, quantity=count,
                                       pickup_at=at(when), created_at=at(NOW))
        before = saved_counts()
        pickup_date, pickup_time = pickup.split(" ")
        with frozen_now(NOW):
            result = reserve(self.client, store, self.walnut.slug, quantity, pickup_date, pickup_time)
        after = saved_counts()
        return (DONE if result["ok"] else result["message"],
                after["reservations"] - before["reservations"],
                after["notifications"] - before["notifications"])

    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 (C1) · F-PICKUP-008 · T-PICKUP-008-REG-001
    # 경우: 본점(월 휴무) 12-07(월) 11:00 → 「선택한 날(월요일)은 본점 휴무일입니다.」; 12-06(일) 11:00 → 예약 완료; 월 07:00 → 휴무 안내; 월 11:00 한도 참 → 휴무 안내; 일 07:59 → 영업시간 안내; 화 휴무점 12-01(화) 15:30 → 휴무 안내; 12-07(월) 11:00 → 예약 완료; 일 휴무점 12-06(일) → 휴무 안내; 12-05(토) → 예약 완료
    def test_c1_closed_weekday_is_rejected_and_other_days_accepted(self):
        tuesday_off = make_pickup_store("판교점", opens=8, closes=20, closed_weekday=1)
        sunday_off = make_pickup_store("강남점", opens=8, closes=20, closed_weekday=6)
        closed_main = rejected(MSG_CLOSED.format("월", "본점"))
        for store, pickup, held, expected in [
            (self.store, "2026-12-07 11:00", [], closed_main),
            (self.store, "2026-12-06 11:00", [], ACCEPTED),
            (self.store, "2026-12-07 07:00", [], closed_main),
            (self.store, "2026-12-07 11:00", [("2026-12-07 11:00", 12)], closed_main),
            (self.store, "2026-12-06 07:59", [], rejected(MSG_HOURS)),
            (tuesday_off, "2026-12-01 15:30", [], rejected(MSG_CLOSED.format("화", "판교점"))),
            (tuesday_off, "2026-12-07 11:00", [], ACCEPTED),
            (sunday_off, "2026-12-06 11:00", [], rejected(MSG_CLOSED.format("일", "강남점"))),
            (sunday_off, "2026-12-05 11:00", [], ACCEPTED),
        ]:
            with self.subTest(store=store.name, pickup=pickup, held=held):
                # Given: 2개, held는 먼저 있던 예약
                # When
                seen = self.outcome(store, pickup, 2, prior=held)
                # Then
                self.assertEqual(seen, expected)

    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다 (C2) · F-PICKUP-009 · T-PICKUP-009-REG-001
    # 경우: 한도 12, 12-02 11:00에 10개 있을 때 12:00 3개 → 「남은 수량 2개」; 12:00 2개 → 예약 완료; 08:00에 10개 있을 때 12:00 3개 → 「남은 수량 2개」; 11:00 6개+13:00 4개 있을 때 12:00 3개 → 「남은 수량 2개」
    def test_c2_daily_limit_sums_all_times_of_the_day(self):
        for held, quantity, expected in [
            ([("2026-12-02 11:00", 10)], 3, rejected(MSG_OVER)),
            ([("2026-12-02 11:00", 10)], 2, ACCEPTED),
            ([("2026-12-02 08:00", 10)], 3, rejected(MSG_OVER)),  # 08:00 서울은 UTC로 전날
            ([("2026-12-02 11:00", 6), ("2026-12-02 13:00", 4)], 3, rejected(MSG_OVER)),
        ]:
            with self.subTest(held=held, quantity=quantity):
                # Given: held는 먼저 있던 예약
                # When
                seen = self.outcome(self.store, "2026-12-02 12:00", quantity, prior=held)
                # Then
                self.assertEqual(seen, expected)
