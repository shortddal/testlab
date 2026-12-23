"""문제 2 회원가 — 회귀 테스트(고치기 전후 모두 통과). 기준: harness/CONTRACT-2.md 「지킬 기능」.

맞다고 보는 값은 업무 규칙(docs/rules-2.md P1~P4, 설정 10%)으로 계산한 값이다.
골드 등급의 장바구니 금액은 여기서 확인하지 않는다(알려진 버그, 재현 테스트 C1).
"""

import re

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import _rows, _text, screen_prices, set_tier

BANNER = "골드 회원 10% 할인"


class PricingTestCase(TestCase):
    def setUp(self):
        self.cake = make_category("케이크", "cake")

    def product(self, price):
        slug = f"p{price}"
        make_product(slug, self.cake, price=price, slug=slug)
        return slug


class TierPriceTest(PricingTestCase):
    # 기능: 일반 등급에는 모든 화면에서 정가가 보인다 (P1) · F-PRICING-001 · T-PRICING-001-FUNC-001
    # 경우: 일반, 정가 4,350원 → 목록·상세·장바구니·주문 「4,350원」, 배너 없음; 일반, 4,355원 → 「4,355원」; 골드, 4,350원 → 목록·상세·주문 「3,910원」
    def test_p1_basic_sees_list_price(self):
        cases = [  # 데이터셋 한 줄 = 한 행
            ("basic", 4350, {"list": "4,350원", "detail": "4,350원", "cart_unit": "4,350원", "order_unit": "4,350원", "banner": ""}),
            ("basic", 4355, {"list": "4,355원", "detail": "4,355원", "cart_unit": "4,355원", "order_unit": "4,355원", "banner": ""}),
            ("gold", 4350, {"list": "3,910원", "detail": "3,910원", "order_unit": "3,910원"}),  # 골드 장바구니는 C1
        ]
        slugs = {price: self.product(price) for price in (4350, 4355)}  # Given
        for tier, price, expected in cases:
            with self.subTest(tier=tier, price=price):
                seen = screen_prices(self.client, slugs[price], 2, tier)  # When
                self.assertEqual({key: seen[key] for key in expected}, expected)  # Then

    # 기능: 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 (P2) · F-PRICING-002 · T-PRICING-002-FUNC-001
    # 경우: 골드, 정가 4,350원 → 목록·상세·주문 「3,910원」; 5,000원 → 「4,500원」; 2,990원 → 「2,690원」
    def test_p2_gold_price(self):
        for price, won in [(4350, "3,910원"), (5000, "4,500원"), (2990, "2,690원")]:  # 데이터셋 한 줄 = 한 행
            with self.subTest(price=price):
                slug = self.product(price)  # Given
                seen = screen_prices(self.client, slug, 1, "gold")  # When
                self.assertEqual([seen["list"], seen["detail"], seen["order_unit"]], [won] * 3)  # Then


class LineTotalTest(PricingTestCase):
    def amounts(self, html, total_id):
        lines = {row["slug"]: row["line_total"] for row in _rows(html, "data-line")}
        return lines, _text(html, total_id)

    # 기능: 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3) · F-PRICING-003 · T-PRICING-003-FUNC-001
    # 경우: 일반, 4,350원 2개와 5,000원 3개 → 장바구니·주문 「8,700원」「15,000원」 합 「23,700원」; 골드, 같은 담기 → 주문 「7,820원」「13,500원」 합 「21,320원」
    def test_p3_line_and_total(self):
        basic = ({"p4350": "8,700원", "p5000": "15,000원"}, "23,700원")
        gold = ({"p4350": "7,820원", "p5000": "13,500원"}, "21,320원")
        self.product(4350), self.product(5000)  # Given
        for tier, screen, expected in [("basic", "cart", basic), ("basic", "order", basic), ("gold", "order", gold)]:
            with self.subTest(tier=tier, screen=screen):
                set_tier(self.client, tier)
                self.client.post("/cart/clear/")
                self.client.post("/cart/add/p4350/", {"quantity": 2})
                self.client.post("/cart/add/p5000/", {"quantity": 3})
                if screen == "cart":  # When
                    seen = self.amounts(self.client.get("/cart/").content.decode("utf-8"), "cart-total")
                else:
                    seen = self.amounts(self.client.post("/order/", follow=True).content.decode("utf-8"), "order-total")
                self.assertEqual(seen, expected)  # Then


class HeaderTestCase(PricingTestCase):
    def pages(self, slug):
        """머리글이 붙는 화면마다 (이름, 응답)을 차례로 돌려준다. 주문 완료는 장바구니에 담고 주문해서 연다."""
        for name, url in [("홈", "/"), ("목록", "/products/"), ("상세", f"/products/{slug}/")]:
            yield name, self.client.get(url)
        self.client.post(f"/cart/add/{slug}/", {"quantity": 1})
        yield "장바구니", self.client.get("/cart/")
        yield "주문 완료", self.client.post("/order/", follow=True)
        yield "픽업 예약", self.client.get("/reservations/new/")


class BannerRateTest(HeaderTestCase):
    # 기능: 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 (P4) · F-PRICING-004 · T-PRICING-004-FUNC-001
    # 경우: 골드, 설정 10% → 홈·목록·상세·장바구니·주문 완료·픽업 예약에 「골드 회원 10% 할인」; 정가 4,350원 상세 → 「3,910원」
    def test_p4_banner_shows_applied_rate(self):
        slug = self.product(4350)  # Given
        set_tier(self.client, "gold")
        for name, response in self.pages(slug):  # When
            with self.subTest(page=name):
                self.assertEqual(_text(response.content.decode("utf-8"), "member-banner"), BANNER)  # Then
        with self.subTest(page="상세 회원가"):
            html = self.client.get(f"/products/{slug}/").content.decode("utf-8")
            self.assertEqual(_text(html, "member-price"), "3,910원")


class TierChoiceTest(HeaderTestCase):
    # 기능: 회원 등급을 고르고 적용할 수 있고, 일반 등급에는 배너와 회원가 칸이 없으며, 머리글이 붙는 화면이 열린다 (C2) · F-PRICING-009 · T-PRICING-009-FUNC-001
    # 경우: 처음 방문 → 일반 선택, 배너·회원가 칸 없음; 골드 적용 → 골드 선택, 배너와 목록 「골드 회원가」 칸; 다시 일반 적용 → 일반 선택, 둘 다 없음; 홈·목록·상세·장바구니·주문 완료·픽업 예약 → 모두 200
    def test_c2_choose_tier(self):
        slug = self.product(4350)  # Given
        for step, tier, selected, gold in [("처음 방문", None, "basic", False), ("골드 적용", "gold", "gold", True),
                                           ("다시 일반", "basic", "basic", False)]:
            if tier:
                set_tier(self.client, tier)  # When
            for name, response in self.pages(slug):
                with self.subTest(step=step, page=name):
                    self.assertEqual(response.status_code, 200)  # Then
                    html = response.content.decode("utf-8")
                    self.assertEqual(re.findall(r'<option value="(\w+)" selected>', html)[:1], [selected])
                    self.assertEqual('id="member-banner"' in html, gold)
                    if name == "목록":
                        self.assertEqual("골드 회원가</th>" in html, gold)
