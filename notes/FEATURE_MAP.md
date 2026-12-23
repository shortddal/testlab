# 기능 · 코드 · 테스트 매핑

파일을 고쳤을 때 어느 테스트를 먼저 돌릴지 찾는 표다.

1. 바뀐 파일(새 파일 포함)을 「코드」 칸에서 찾는다.
2. 그 행의 테스트 이름을 `manage.py test -k <이름>`에 붙여 돌린다(여러 개면 `-k`를 되풀이한다).
3. 바뀐 파일이 「공용 코드」에 있거나 어느 행에도 없으면 전부(`manage.py test`) 돌린다.

표의 형식 · ID · 「번호」 규칙은 `CLAUDE.md` 「이름 규칙」을 따른다. 「번호」(C1 · G1 …)는 문제마다 따로 매기므로 절 제목으로 문제를 구분한다.

## 공용 코드

모든 화면이 실행하는 파일이다. 기능 행에 되풀이해 적지 않는다.

- 공용 `bakery/settings.py`
- 공용 `bakery/urls.py`
- 공용 `bakery/diagnostics.py`
- 공용 `catalog/urls.py` (머리글 메뉴가 주소를 만든다)
- 공용 `reservations/urls.py` (머리글 메뉴가 주소를 만든다)
- 공용 `catalog/context_processors.py:member`
- 공용 `templates/base.html`
- 공용 `templates/partials/nav_extra.html`
- 공용 `templates/partials/header_extra.html`

## 문제 1 상품 목록

| 기능 ID | 기능 | 코드 | 테스트 (ID → 이름) | 번호 |
|---|---|---|---|---|
| F-CATALOG-001 | 판매 중인 상품만 목록에 보인다 | `catalog/views.py:product_list` · `templates/catalog/product_list.html` | T-CATALOG-001-FUNC-001 → test_r1_only_active_products_are_listed (판매 중 3개 + 판매 중지 1개 → 판매 중인 3개만 보임) | R1 |
| F-CATALOG-002 | 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다 | `catalog/views.py:product_list` · `templates/catalog/product_list.html` | T-CATALOG-002-FUNC-001 → test_r2_category_order_then_name_order (식빵(2) 「우유 식빵」, 케이크(1) 「호두 롤」·「녹차 롤」 → 녹차 롤, 호두 롤, 우유 식빵 순) | R2 |
| F-CATALOG-003 | 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다 | `catalog/models.py:ingredient_names` · `catalog/views.py:product_list` · `templates/catalog/product_list.html` | T-CATALOG-003-FUNC-001 → test_r3_ingredients_sorted_and_shortened_after_three (재료 5개 → 「달걀, 밀가루, 버터 외 2개」; 4개 → 「달걀, 밀가루, 버터 외 1개」; 3개 → 「밀가루, 버터, 호두」; 0개 → 빈칸) | R3 |
| F-CATALOG-004 | 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다 | `catalog/models.py:stock_total` · `catalog/views.py:product_list` · `templates/catalog/product_list.html` | T-CATALOG-004-FUNC-001 → test_r4_zero_is_sold_out_and_one_is_counted (영업 매장 재고 0개 → 「품절」; 1개 → 「1개」; 재고 행 없음 → 「품절」)<br>T-CATALOG-004-FUNC-002 → test_r4_only_open_stores_are_added (영업 3·4 + 휴업 10 → 「7개」; 영업 0 + 휴업 5 → 「품절」) | R4 |
| F-CATALOG-005 | 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다 | `catalog/models.py:rating_summary` · `catalog/views.py:product_list` · `templates/catalog/product_list.html` | T-CATALOG-005-FUNC-001 → test_r5_average_rounds_half_up_without_hidden_reviews (4·4·5·4 + 숨김 1 → 「4.3 (4)」; 4점 19개 + 5점 6개 → 「4.2 (25)」; 5점 1개 → 「5.0 (1)」; 숨김만 → 「리뷰 없음」; 0개 → 「리뷰 없음」) | R5 |
| F-CATALOG-006 | 상품명을 누르면 그 상품의 상세 화면으로 간다 | `catalog/views.py:product_list` · `templates/catalog/product_list.html` · `catalog/shop_views.py:product_detail` · `templates/catalog/product_detail.html` | T-CATALOG-006-FUNC-001 → test_r6_name_links_to_own_detail_page (slug cake-001·cake-002 → 링크 /products/cake-001/·/products/cake-002/, 링크를 열면 그 상품의 상세) | R6 |
| F-CATALOG-007 | 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 | `catalog/views.py:product_list` · `catalog/models.py:stock_total` · `catalog/models.py:rating_summary` · `templates/catalog/product_list.html` | T-CATALOG-007-FUNC-001 → test_r7_stock_and_review_changes_show_on_next_request (영업 3+4·리뷰 5 → 「7개」「5.0 (1)」; 본점 8·리뷰 4 추가 → 「12개」「4.5 (2)」; 새 리뷰 숨김·본점 휴업 → 「4개」「5.0 (1)」; 강남점 재고 0 → 「품절」) | R7 |
| F-CATALOG-008 | 종류를 고르면 그 종류만 보이고, 종류 칸에 판매 중 상품 수가 보인다 | `catalog/views.py:product_list` · `catalog/views.py:category_nav` · `templates/catalog/product_list.html` | T-CATALOG-008-FUNC-001 → test_c1_category_filter_and_counts (케이크 판매 2 + 중지 1·식빵 1·쿠키 0 → 고른 종류만, 「케이크 (2)」「식빵 (1)」「쿠키 (0)」; 쿠키 선택 → 「판매 중인 상품이 없습니다.」; 없는 slug → 404) | C1 |
| F-CATALOG-009 | 목록 위의 상품 수가 보이는 줄 수와 같게 「N개」로 보인다 | `catalog/views.py:product_list` · `templates/catalog/product_list.html` | T-CATALOG-009-FUNC-001 → test_c2_row_count_matches_listed_products (판매 중지 1개에 판매 중 0·1·2개 → 「0개」「1개」「2개」) | C2 |
| F-PRICING-008 | 골드 회원에게만 회원가 칸이 보이고, 10원 미만을 버린 값이다 | `catalog/templatetags/member.py:member_price` · `catalog/templatetags/bakery_format.py:won` · `catalog/shop_views.py:set_tier` · `catalog/views.py:product_list` · `templates/catalog/product_list.html` | T-PRICING-008-FUNC-001 → test_c3_gold_member_price_column (정가 4,350원, 일반 → 회원가 칸 없음; 골드 → 「3,910원」) | C3 |
| F-CATALOG-010 | 상품 상세의 리뷰 제목 옆 별점이 목록과 같은 규칙으로 보인다 | `catalog/models.py:rating_summary` · `catalog/shop_views.py:product_detail` · `templates/catalog/product_detail.html` | T-CATALOG-010-FUNC-001 → test_c4_detail_page_rating (4·4·5·4 + 숨김 1 → 「4.3 (4)」; 숨김만 → 「리뷰 없음」) | C4 |
| F-CATALOG-011 | 목록을 여는 쿼리 수가 상품 수와 무관하다 | `catalog/views.py:product_list` · `catalog/views.py:category_nav` · `catalog/models.py:ingredient_names` · `catalog/models.py:stock_total` · `catalog/models.py:rating_summary` · `templates/catalog/product_list.html` | T-CATALOG-011-REG-001 → test_g1_query_count_does_not_grow_with_products (상품 5개와 25개로 /products/ 열기 → 쿼리 수가 같고 8개 이하) | G1 |
| F-COMMON-001 | 홈 · 상품 목록 · 상품 상세 화면이 열린다 | `catalog/views.py:home` · `catalog/views.py:product_list` · `catalog/shop_views.py:product_detail` · `templates/catalog/home.html` · `templates/catalog/product_list.html` · `templates/catalog/product_detail.html` | T-COMMON-001-FUNC-001 → test_pages_open (/, /products/, /products/?category=cake, 상품 상세 → 모두 200) | 공통 |

## 문제 2 회원가

| 기능 ID | 기능 | 코드 | 테스트 (ID → 이름) | 번호 |
|---|---|---|---|---|
| F-PRICING-001 | 일반 등급에는 모든 화면에서 정가가 보인다 | `catalog/shop_views.py:product_detail` · `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` · `templates/catalog/product_list.html` · `templates/catalog/product_detail.html` · `templates/catalog/cart.html` · `templates/catalog/order_complete.html` | T-PRICING-001-FUNC-001 → test_p1_basic_sees_list_price (일반, 정가 4,350원 → 목록·상세·장바구니·주문 「4,350원」, 배너 없음; 일반, 4,355원 → 「4,355원」; 골드, 4,350원 → 목록·상세·주문 「3,910원」) | P1 |
| F-PRICING-002 | 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 | `catalog/templatetags/member.py:member_price` · `catalog/shop_views.py:product_detail` · `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` · `templates/catalog/product_list.html` | T-PRICING-002-FUNC-001 → test_p2_gold_price (골드, 정가 4,350원 → 목록·상세·주문 「3,910원」; 5,000원 → 「4,500원」; 2,990원 → 「2,690원」) | P2 |
| F-PRICING-003 | 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 | `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` · `templates/catalog/cart.html` · `templates/catalog/order_complete.html` | T-PRICING-003-FUNC-001 → test_p3_line_and_total (일반, 4,350원 2개와 5,000원 3개 → 장바구니·주문 「8,700원」「15,000원」 합 「23,700원」; 골드, 같은 담기 → 주문 「7,820원」「13,500원」 합 「21,320원」) | P3 |
| F-PRICING-004 | 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 | `catalog/templatetags/member.py:discount_rate` · `catalog/shop_views.py:set_tier` | T-PRICING-004-FUNC-001 → test_p4_banner_shows_applied_rate (골드, 설정 10% → 홈·목록·상세·장바구니·주문 완료·픽업 예약에 「골드 회원 10% 할인」; 정가 4,350원 상세 → 「3,910원」) | P4 |
| F-PRICING-005 | 장바구니 단가도 상세 화면의 회원가와 같다 | `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:product_detail` · `catalog/shop_views.py:order_create` | T-PRICING-005-REG-001 → test_c1_cart_price_matches_detail (골드, 4,350원 2개 → 상세·장바구니 단가 「3,910원」, 장바구니 합계·주문 금액 「7,820원」; 5,000원 2개 → 「4,500원」「9,000원」; 2,990원 2개 → 「2,690원」「5,380원」) | C1 |
| F-PRICING-006 | 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 | `catalog/templatetags/member.py:member_price` · `catalog/shop_views.py:product_detail` · `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` · `templates/catalog/product_list.html` · `catalog/templatetags/member.py:discount_rate` | T-PRICING-006-REG-001 → test_g1_all_screens_follow_the_setting (설정 15%, 골드, 호두 깜빠뉴 4,350원 2개 → 목록·상세·장바구니·주문 「3,690원」, 배너 「골드 회원 15% 할인」) | G1 |
| F-PRICING-007 | 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 | `catalog/templatetags/member.py:member_price` · `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` · `catalog/templatetags/member.py:discount_rate` | T-PRICING-007-REG-001 → test_g2_setting_read_once_and_no_literals (앱 코드 → 설정 참조 1곳, 하드코딩 0곳) | G2 |
| F-PRICING-009 | 회원 등급을 고르고 적용할 수 있고, 일반 등급에는 배너와 회원가 칸이 없으며, 머리글이 붙는 화면이 열린다 | `catalog/shop_views.py:set_tier` · `templates/catalog/product_list.html` | T-PRICING-009-FUNC-001 → test_c2_choose_tier (처음 방문 → 일반 선택, 배너·회원가 칸 없음; 골드 적용 → 골드 선택, 배너와 목록 「골드 회원가」 칸; 다시 일반 적용 → 일반 선택, 둘 다 없음; 홈·목록·상세·장바구니·주문 완료·픽업 예약 → 모두 200) | C2 |

## 문제 3 픽업 예약

| 기능 ID | 기능 | 코드 | 테스트 (ID → 이름) | 번호 |
|---|---|---|---|---|
| F-PICKUP-001 | 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 | `reservations/views.py:reservation_new` · `reservations/models.py:Reservation` · `reservations/models.py:Notification` · `reservations/status.py:daily_status` · `templates/reservations/done.html` · `templates/reservations/_status.html` | T-PICKUP-001-FUNC-001 → test_ok_valid_reservation_is_saved_with_notification (12-02(수) 11:00 2개 → 「예약 완료: 확인 번호 P00001」 꼴, 예약 1건 · 알림 1건; 12-05(토) 17:00 1개 → 같은 결과) | OK |
| F-PICKUP-002 | 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 | `reservations/views.py:reservation_new` · `reservations/models.py:PickupSetting` · `templates/reservations/new.html` | T-PICKUP-002-FUNC-001 → test_rp2_pickup_time_within_opening_hours (19:30 → 예약 완료; 19:31 → 「픽업 시각은 08:00~19:30 사이여야 합니다.」; 08:00 → 예약 완료; 07:59 → 같은 안내로 거절) | RP2 |
| F-PICKUP-003 | 픽업은 지금부터 2시간 뒤부터 받는다 | `reservations/views.py:reservation_new` · `templates/reservations/new.html` | T-PICKUP-003-FUNC-001 → test_rp3_pickup_needs_two_hours_lead (지금 12-01 14:00, 픽업 16:00 → 예약 완료; 15:59 → 「픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다.」) | RP3 |
| F-PICKUP-004 | 픽업 날짜는 오늘부터 7일 이내만 받는다 | `reservations/views.py:reservation_new` · `templates/reservations/new.html` | T-PICKUP-004-FUNC-001 → test_rp4_pickup_date_within_seven_days (12-08(7일째) 11:00 → 예약 완료; 12-09 11:00 → 「픽업은 오늘부터 7일 이내로만 예약할 수 있습니다.」; 12-01(오늘) 16:00 → 예약 완료; 11-30(어제) 16:00 → 같은 안내로 거절) | RP4 |
| F-PICKUP-005 | 한 번에 1~10개만 받는다 | `reservations/views.py:reservation_new` · `templates/reservations/new.html` | T-PICKUP-005-FUNC-001 → test_rp5_quantity_from_one_to_ten (1개 → 예약 완료; 0개 → 「한 번에 1~10개까지 예약할 수 있습니다.」; 10개 → 예약 완료; 11개 → 같은 안내로 거절) | RP5 |
| F-PICKUP-006 | 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 | `reservations/views.py:reservation_new` · `reservations/models.py:DailyCapacity` · `templates/reservations/new.html` | T-PICKUP-006-FUNC-001 → test_rp6_same_time_over_daily_limit_is_rejected (한도 12, 11:00에 10개 있을 때 11:00 2개 → 예약 완료; 3개 → 「남은 수량 2개」; 5개+5개 있을 때 3개 → 「남은 수량 2개」; 12개 있을 때 1개 → 「남은 수량 0개」; 한도 행 없음(20), 18개 있을 때 2개 → 예약 완료; 3개 → 「남은 수량 2개」) | RP6 |
| F-PICKUP-007 | 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 | `reservations/views.py:reservation_new` · `templates/reservations/new.html` | T-PICKUP-007-FUNC-001 → test_prio_only_highest_priority_message_is_shown (11개+12-09 → 수량 안내; 11개+12-07(월) → 수량 안내; 11개+07:00 → 수량 안내; 11개+오늘 15:00 → 수량 안내; 11개+한도 참 → 수량 안내; 12-14(월) → 날짜 범위 안내; 12-09 07:00 → 날짜 범위 안내; 11-30 11:00 → 날짜 범위 안내; 오늘 07:59 → 영업시간 안내; 19:31+한도 참 → 영업시간 안내; 오늘 15:00+한도 참 → 2시간 안내) | PRIO |
| F-PICKUP-008 | 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 | `reservations/views.py:reservation_new` · `reservations/models.py:PickupSetting` · `templates/reservations/new.html` | T-PICKUP-008-REG-001 → test_c1_closed_weekday_is_rejected_and_other_days_accepted (본점(월 휴무) 12-07(월) 11:00 → 「선택한 날(월요일)은 본점 휴무일입니다.」; 12-06(일) 11:00 → 예약 완료; 월 07:00 → 휴무 안내; 월 11:00 한도 참 → 휴무 안내; 일 07:59 → 영업시간 안내; 화 휴무점 12-01(화) 15:30 → 휴무 안내; 12-07(월) 11:00 → 예약 완료; 일 휴무점 12-06(일) → 휴무 안내; 12-05(토) → 예약 완료) | C1 |
| F-PICKUP-009 | 하루 한도는 시각이 달라도 그날 합계로 센다 | `reservations/views.py:reservation_new` · `reservations/models.py:DailyCapacity` · `reservations/models.py:Reservation` · `templates/reservations/new.html` | T-PICKUP-009-REG-001 → test_c2_daily_limit_sums_all_times_of_the_day (한도 12, 12-02 11:00에 10개 있을 때 12:00 3개 → 「남은 수량 2개」; 12:00 2개 → 예약 완료; 08:00에 10개 있을 때 12:00 3개 → 「남은 수량 2개」; 11:00 6개+13:00 4개 있을 때 12:00 3개 → 「남은 수량 2개」) | C2 |
| F-PICKUP-010 | 하루 합계에는 같은 매장 · 상품의 그날 예약만 더한다 | `reservations/views.py:reservation_new` · `reservations/models.py:Reservation` · `reservations/models.py:DailyCapacity` · `templates/reservations/new.html` | T-PICKUP-010-FUNC-001 → test_c3_total_counts_only_same_store_product_and_day (한도 12, 12-02 11:00에 3개 예약 — 다른 매장의 같은 일시 10개 → 예약 완료; 다른 상품의 같은 일시 10개 → 예약 완료; 다음 날 11:00 10개 → 예약 완료; 다음 날 08:00 10개 → 예약 완료; 전날 19:30 10개 → 예약 완료) | C3 |
