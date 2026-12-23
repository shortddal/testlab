"""문제 1 상품 목록 — 회귀 테스트(고치기 전후 모두 통과). 기준: harness/CONTRACT-1.md 「지킬 기능」.

맞다고 보는 값은 업무 규칙(docs/rules-1.md, 회원가는 docs/rules-2.md P2)으로 계산한 값이다.
"""

from django.test import TestCase

from catalog.models import Review, Stock
from catalog.tests.factories import make_category, make_product, make_store
from catalog.tests.pages import by_name, names, read_rows


class ListTestCase(TestCase):
    def setUp(self):
        self.cake = make_category("케이크", "cake", display_order=1)

    def page(self, url="/products/"):
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        return response.content.decode("utf-8")

    def rows(self, url="/products/"):
        return read_rows(self.page(url))

    def row(self, name):
        return by_name(self.rows())[name]


class ShownProductsTest(ListTestCase):
    # 기능: 판매 중인 상품만 목록에 보인다 (R1) · F-CATALOG-001 · T-CATALOG-001-FUNC-001
    # 경우: 판매 중 3개 + 판매 중지 1개 → 판매 중인 3개만 보임
    def test_r1_only_active_products_are_listed(self):
        for name in ["가 상품", "나 상품", "다 상품"]:
            make_product(name, self.cake)
        make_product("중지 상품", self.cake, is_active=False)

        self.assertEqual(names(self.rows()), ["가 상품", "나 상품", "다 상품"])

    # 기능: 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다 (R2) · F-CATALOG-002 · T-CATALOG-002-FUNC-001
    # 경우: 식빵(2) 「우유 식빵」, 케이크(1) 「호두 롤」·「녹차 롤」 → 녹차 롤, 호두 롤, 우유 식빵 순
    def test_r2_category_order_then_name_order(self):
        bread = make_category("식빵", "bread", display_order=2)
        make_product("우유 식빵", bread)
        make_product("호두 롤", self.cake)
        make_product("녹차 롤", self.cake)

        self.assertEqual(names(self.rows()), ["녹차 롤", "호두 롤", "우유 식빵"])


class IngredientTest(ListTestCase):
    # 기능: 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다 (R3) · F-CATALOG-003 · T-CATALOG-003-FUNC-001
    # 경우: 재료 5개 → 「달걀, 밀가루, 버터 외 2개」; 4개 → 「달걀, 밀가루, 버터 외 1개」; 3개 → 「밀가루, 버터, 호두」; 0개 → 빈칸
    def test_r3_ingredients_sorted_and_shortened_after_three(self):
        make_product("재료 다섯", self.cake, ingredients=["호두", "버터", "밀가루", "설탕", "달걀"])
        make_product("재료 넷", self.cake, ingredients=["호두", "버터", "밀가루", "달걀"])
        make_product("재료 셋", self.cake, ingredients=["호두", "버터", "밀가루"])
        make_product("재료 없음", self.cake)

        rows = by_name(self.rows())
        self.assertEqual(rows["재료 다섯"]["ingredients"], "달걀, 밀가루, 버터 외 2개")
        self.assertEqual(rows["재료 넷"]["ingredients"], "달걀, 밀가루, 버터 외 1개")
        self.assertEqual(rows["재료 셋"]["ingredients"], "밀가루, 버터, 호두")
        self.assertEqual(rows["재료 없음"]["ingredients"], "")


class StockTest(ListTestCase):
    # 기능: 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다 (R4) · F-CATALOG-004 · T-CATALOG-004-FUNC-001
    # 경우: 영업 매장 재고 0개 → 「품절」; 1개 → 「1개」; 재고 행 없음 → 「품절」
    def test_r4_zero_is_sold_out_and_one_is_counted(self):
        store = make_store("본점")
        make_product("재고 0", self.cake, stocks=[(store, 0)])
        make_product("재고 1", self.cake, stocks=[(store, 1)])
        make_product("재고 행 없음", self.cake)

        rows = by_name(self.rows())
        self.assertEqual(rows["재고 0"]["stock"], "품절")
        self.assertEqual(rows["재고 1"]["stock"], "1개")
        self.assertEqual(rows["재고 행 없음"]["stock"], "품절")

    # 기능: 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다 (R4) · F-CATALOG-004 · T-CATALOG-004-FUNC-002
    # 경우: 영업 3·4 + 휴업 10 → 「7개」; 영업 0 + 휴업 5 → 「품절」
    def test_r4_only_open_stores_are_added(self):
        main, gangnam = make_store("본점"), make_store("강남점")
        closed = make_store("수원점", is_open=False)
        # 리뷰를 여러 개 두어, 재고와 리뷰를 함께 묶어 합이 부풀려지는 실수를 드러낸다.
        make_product("합산", self.cake, stocks=[(main, 3), (gangnam, 4), (closed, 10)], reviews=[4, 4, 5])
        make_product("휴업에만", self.cake, stocks=[(main, 0), (closed, 5)])

        rows = by_name(self.rows())
        self.assertEqual(rows["합산"]["stock"], "7개")
        self.assertEqual(rows["휴업에만"]["stock"], "품절")


class RatingTest(ListTestCase):
    # 기능: 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다 (R5) · F-CATALOG-005 · T-CATALOG-005-FUNC-001
    # 경우: 4·4·5·4 + 숨김 1 → 「4.3 (4)」; 4점 19개 + 5점 6개 → 「4.2 (25)」; 5점 1개 → 「5.0 (1)」; 숨김만 → 「리뷰 없음」; 0개 → 「리뷰 없음」
    def test_r5_average_rounds_half_up_without_hidden_reviews(self):
        main, gangnam = make_store("본점"), make_store("강남점")
        make_product("평균 4.25", self.cake, stocks=[(main, 1), (gangnam, 1)], reviews=[4, 4, 5, 4, (1, True)])
        make_product("평균 4.24", self.cake, reviews=[4] * 19 + [5] * 6)
        make_product("리뷰 하나", self.cake, reviews=[5])
        make_product("숨김만", self.cake, reviews=[(1, True)])
        make_product("리뷰 0개", self.cake)

        rows = by_name(self.rows())
        self.assertEqual(rows["평균 4.25"]["rating"], "4.3 (4)")
        self.assertEqual(rows["평균 4.24"]["rating"], "4.2 (25)")
        self.assertEqual(rows["리뷰 하나"]["rating"], "5.0 (1)")
        self.assertEqual(rows["숨김만"]["rating"], "리뷰 없음")
        self.assertEqual(rows["리뷰 0개"]["rating"], "리뷰 없음")


class LinkTest(ListTestCase):
    # 기능: 상품명을 누르면 그 상품의 상세 화면으로 간다 (R6) · F-CATALOG-006 · T-CATALOG-006-FUNC-001
    # 경우: slug cake-001·cake-002 → 링크 /products/cake-001/·/products/cake-002/, 링크를 열면 그 상품의 상세
    def test_r6_name_links_to_own_detail_page(self):
        make_product("가 상품", self.cake, slug="cake-001")
        make_product("나 상품", self.cake, slug="cake-002")

        rows = by_name(self.rows())
        self.assertEqual(rows["가 상품"]["href"], "/products/cake-001/")
        self.assertEqual(rows["나 상품"]["href"], "/products/cake-002/")
        self.assertIn('<h1 id="product-name">나 상품</h1>', self.page(rows["나 상품"]["href"]))


class FreshValueTest(ListTestCase):
    # 기능: 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 (R7) · F-CATALOG-007 · T-CATALOG-007-FUNC-001
    # 경우: 영업 3+4·리뷰 5 → 「7개」「5.0 (1)」; 본점 8·리뷰 4 추가 → 「12개」「4.5 (2)」; 새 리뷰 숨김·본점 휴업 → 「4개」「5.0 (1)」; 강남점 재고 0 → 「품절」
    def test_r7_stock_and_review_changes_show_on_next_request(self):
        main, gangnam = make_store("본점"), make_store("강남점")
        product = make_product("바뀌는 상품", self.cake, stocks=[(main, 3), (gangnam, 4)], reviews=[5])
        self.assertEqual(self.row("바뀌는 상품")["stock"], "7개")
        self.assertEqual(self.row("바뀌는 상품")["rating"], "5.0 (1)")

        Stock.objects.filter(product=product, store=main).update(quantity=8)
        review = Review.objects.create(product=product, rating=4)
        self.assertEqual(self.row("바뀌는 상품")["stock"], "12개")
        self.assertEqual(self.row("바뀌는 상품")["rating"], "4.5 (2)")

        review.is_hidden = True
        review.save()
        main.is_open = False
        main.save()
        self.assertEqual(self.row("바뀌는 상품")["rating"], "5.0 (1)")
        self.assertEqual(self.row("바뀌는 상품")["stock"], "4개")

        Stock.objects.filter(product=product, store=gangnam).update(quantity=0)
        self.assertEqual(self.row("바뀌는 상품")["stock"], "품절")


class FilterTest(ListTestCase):
    # 기능: 종류를 고르면 그 종류만 보이고, 종류 칸에 판매 중 상품 수가 보인다 (C1) · F-CATALOG-008 · T-CATALOG-008-FUNC-001
    # 경우: 케이크 판매 2 + 중지 1·식빵 1·쿠키 0 → 고른 종류만, 「케이크 (2)」「식빵 (1)」「쿠키 (0)」; 쿠키 선택 → 「판매 중인 상품이 없습니다.」; 없는 slug → 404
    def test_c1_category_filter_and_counts(self):
        bread = make_category("식빵", "bread", display_order=2)
        make_category("쿠키", "cookie", display_order=3)
        make_product("녹차 롤", self.cake)
        make_product("호두 롤", self.cake)
        make_product("중지 롤", self.cake, is_active=False)
        make_product("우유 식빵", bread)

        self.assertEqual(names(self.rows("/products/?category=cake")), ["녹차 롤", "호두 롤"])
        self.assertEqual(names(self.rows("/products/?category=bread")), ["우유 식빵"])
        html = self.page()
        for label in ["케이크 (2)", "식빵 (1)", "쿠키 (0)"]:
            self.assertIn(label, html)
        empty = self.page("/products/?category=cookie")
        self.assertEqual(read_rows(empty), [])
        self.assertIn("판매 중인 상품이 없습니다.", empty)
        self.assertEqual(self.client.get("/products/?category=none").status_code, 404)


class CountTest(ListTestCase):
    def assert_count(self, count):
        self.assertIn(f'<span class="muted" id="row-count">{count}개</span>', self.page())

    # 기능: 목록 위의 상품 수가 보이는 줄 수와 같게 「N개」로 보인다 (C2) · F-CATALOG-009 · T-CATALOG-009-FUNC-001
    # 경우: 판매 중지 1개에 판매 중 0·1·2개 → 「0개」「1개」「2개」
    def test_c2_row_count_matches_listed_products(self):
        make_product("중지 상품", self.cake, is_active=False)
        self.assert_count(0)
        make_product("가 상품", self.cake)
        self.assert_count(1)
        make_product("나 상품", self.cake)
        self.assert_count(2)


class MemberPriceTest(ListTestCase):
    # 기능: 골드 회원에게만 회원가 칸이 보이고, 10원 미만을 버린 값이다 (C3) · F-PRICING-008 · T-PRICING-008-FUNC-001
    # 경우: 정가 4,350원, 일반 → 회원가 칸 없음; 골드 → 「3,910원」
    def test_c3_gold_member_price_column(self):
        make_product("호두 파운드", self.cake, price=4350)
        self.assertNotIn("member_price", self.row("호두 파운드"))

        self.client.post("/member/tier/", {"tier": "gold"})
        row = self.row("호두 파운드")
        self.assertEqual(row["price"], "4,350원")
        self.assertEqual(row["member_price"], "3,910원")


class DetailRatingTest(ListTestCase):
    # 기능: 상품 상세의 리뷰 제목 옆 별점이 목록과 같은 규칙으로 보인다 (C4) · F-CATALOG-010 · T-CATALOG-010-FUNC-001
    # 경우: 4·4·5·4 + 숨김 1 → 「4.3 (4)」; 숨김만 → 「리뷰 없음」
    def test_c4_detail_page_rating(self):
        make_product("평균 4.25", self.cake, slug="rated", reviews=[4, 4, 5, 4, (1, True)])
        make_product("숨김만", self.cake, slug="hidden-only", reviews=[(1, True)])

        self.assertIn('<h2>리뷰 <span class="muted">4.3 (4)</span></h2>', self.page("/products/rated/"))
        self.assertIn('<h2>리뷰 <span class="muted">리뷰 없음</span></h2>', self.page("/products/hidden-only/"))
