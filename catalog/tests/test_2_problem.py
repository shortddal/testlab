"""문제 2 회원가 — 재현 테스트(고치기 전에는 실패가 정상). 기준: harness/CONTRACT-2.md 「재현 테스트」."""

from django.test import TestCase, override_settings

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import screen_prices
from harness.problems.p2_member_price import describe_follow, follow_report, source_report


class MemberPriceProblemTest(TestCase):
    def setUp(self):
        self.cake = make_category("케이크", "cake")

    # 기능: 장바구니 단가도 상세 화면의 회원가와 같다 (C1) · F-PRICING-005 · T-PRICING-005-REG-001
    # 경우: 골드, 4,350원 2개 → 상세·장바구니 단가 「3,910원」, 장바구니 합계·주문 금액 「7,820원」; 5,000원 2개 → 「4,500원」「9,000원」; 2,990원 2개 → 「2,690원」「5,380원」
    def test_c1_cart_price_matches_detail(self):
        for price, unit, total in [(4350, "3,910원", "7,820원"), (5000, "4,500원", "9,000원"), (2990, "2,690원", "5,380원")]:
            with self.subTest(price=price):
                slug = f"p{price}"
                make_product(slug, self.cake, price=price, slug=slug)  # Given
                seen = screen_prices(self.client, slug, 2, "gold")  # When
                self.assertEqual(  # Then
                    [seen["detail"], seen["cart_unit"], seen["cart_total"], seen["order_total"]],
                    [unit, unit, total, total],
                    f"정가 {price:,}원: 상세 {seen['detail']}, 장바구니 {seen['cart_unit']} / {seen['cart_total']}, 주문 {seen['order_total']}",
                )

    # 기능: 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 (G1) · F-PRICING-006 · T-PRICING-006-REG-001
    # 경우: 설정 15%, 골드, 호두 깜빠뉴 4,350원 2개 → 목록·상세·장바구니·주문 「3,690원」, 배너 「골드 회원 15% 할인」
    def test_g1_all_screens_follow_the_setting(self):
        make_product("호두 깜빠뉴", self.cake, price=4350, slug="walnut-campagne")  # Given
        with override_settings(MEMBER_DISCOUNT_RATES={"basic": 0, "gold": 15}):
            report = follow_report(screen_prices(self.client, "walnut-campagne", quantity=2, tier="gold"))  # When
        self.assertEqual([name for name, (ok, _) in report.items() if not ok], [], describe_follow(report))  # Then

    # 기능: 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 (G2) · F-PRICING-007 · T-PRICING-007-REG-001
    # 경우: 앱 코드 → 설정 참조 1곳, 하드코딩 0곳
    def test_g2_setting_read_once_and_no_literals(self):
        # Given: 지금의 앱 코드
        found = source_report()  # When
        reads, literals = len(found["setting_reads"]), len(found["literals"])
        self.assertEqual((reads, literals), (1, 0), f"설정 참조 {reads}곳, 하드코딩 {literals}곳")  # Then
