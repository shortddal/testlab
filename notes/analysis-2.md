# 문제 2 회원가 — 원인 분석

코드는 고치지 않았다. 분석만 했다.

## 요청이 지나가는 길

| 화면 | 주소 → 뷰 | 회원가를 계산하는 곳 | 할인율을 가져오는 곳 |
|---|---|---|---|
| 상품 목록 | `catalog/urls.py:9` → `views.product_list` | `product_list.html:22` → `templatetags/member.py:16-18` | 설정 |
| 상품 상세 | `catalog/urls.py:10` → `shop_views.product_detail` | `shop_views.py:17-19` | 설정 |
| 장바구니 | `catalog/urls.py:12` → `shop_views.cart_view` | `shop_views.py:70` | 코드에 적은 0.9 |
| 주문 | `catalog/urls.py:15` → `shop_views.order_create` | `shop_views.py:92` | 코드에 적은 0.9 |
| 주문 완료 | `catalog/urls.py:16` → `shop_views.order_complete` | 계산 없음(저장된 값, `order_complete.html:12-19`) | 없음 |
| 헤더 배너 | `base.html:57` → `partials/header_extra.html:11` | 없음 | 화면 글자 10% |

금액 표시 `won`(`templatetags/bakery_format.py:9-12`)은 정수에 쉼표를 찍기만 한다.

## 원인 — 장바구니만 끝자리를 반올림한다

| 곳 | 계산 (정가 4,350원, 골드 10%) | 값 | 잰 값 |
|---|---|---|---|
| 상세 `shop_views.py:18-19` | 4350 × 90 // 100 = 3915 → 3915 − 5 | 3,910원 | 3,910원 |
| 목록 `member.py:17-18` | 위와 같음 | 3,910원 | 3,910원 |
| 장바구니 `shop_views.py:70` | 4350 × 0.9 = 3915.0 → 10원 단위 `ROUND_HALF_UP` | 3,920원, ×2 = 7,840원 | 3,920원 / 7,840원 |
| 주문 `shop_views.py:92` | int(3915.0) // 10 × 10 | 3,910원, ×2 = 7,820원 | 7,820원 |

잰 값이 모두 맞는다. 3,910원과 3,920원의 차이는 `shop_views.py:70`의 반올림에서 나온다(업무 규칙 P2는 버림).
정가 × 0.9의 끝자리가 5 이상인 상품에서만 어긋난다(예: 4,350원, 4,450원). 2,990원(2,691 → 2,690)은 두 방식이 같다.

뿌리는 계산이 네 곳에 따로 있는 것이다. 주문이 맞는 값을 내는 것은 0.9가 지금 설정 10%와 우연히 같아서다.

## 원인 후보 거르기

| 후보 | 예상 | 판정 |
|---|---|---|
| 장바구니의 10원 단위 반올림(`shop_views.py:70`) | 3,920원 / 7,840원 | 원인. 잰 값과 같다 |
| 상세 · 목록의 계산이 틀림 | 규칙값 3,910원과 달라야 함 | 아님. 규칙값과 같다 |
| 표시 필터 `won`의 반올림 | 상세도 함께 달라져야 함 | 아님. 반올림하지 않는다 |
| 장바구니에 예전 단가가 저장됨 | 담은 때의 값이 남아야 함 | 아님. 세션에는 수량만 저장(`shop_views.py:47-49`)하고 단가는 매번 계산 |
| 설정값이 다름 | 다른 할인율의 금액 | 아님. 설정은 10(`bakery/settings.py:69`) |
| 소수 계산 오차 | 3915보다 작으면 3,910원이 나와야 함 | 아님. 잰 값이 3,920원이다 |

## 고치는 방법 두 가지

| | 방법 A: 새 `catalog/pricing.py`에 계산을 모음 | 방법 B: 기존 `templatetags/member.py`의 `member_price`를 함께 씀 |
|---|---|---|
| 내용 | `discount_rate` · `member_price`를 새 모듈로 옮기고 뷰와 필터가 부른다 | 같은 파일에 `discount_rate` 필터를 더한다. 뷰는 `member_price`를 가져다 쓰고 배너는 `{% load member %}` 뒤 `discount_rate`를 쓴다 |
| 바꾸는 파일 | 4개(새 파일 1 포함): `pricing.py` · `shop_views.py` · `member.py` · `header_extra.html` | 3개: `shop_views.py` · `member.py` · `header_extra.html` |
| 효과 | 다섯 화면이 설정을 따름, 설정 참조 1곳, 하드코딩 0곳 | 같음 |
| 위험 | 파일 옮기기로 바뀌는 곳이 늘어남 | 뷰가 템플릿 태그 모듈을 가져다 쓰는 자리가 어색함. `member.py`가 잘못되면 목록 · 장바구니 · 주문 · 배너가 함께 영향 |
| 규칙 · 제약 | 지킴 | 지킴 |

**추천: 방법 B.** 바꾸는 파일이 적고 화면에 보이는 형식은 그대로다.

고칠 때 지킬 것
- `product_detail`에서 지역 변수 `member_price`(`shop_views.py:19`)가 가져온 함수 이름을 가린다. context에 바로 `member_price(product.price, tier)`를 넣거나 변수 이름을 바꾼다.
- 장바구니 · 주문의 `if tier == "gold"` 분기를 남긴다. `member_price`는 할인율 0에서도 10원 미만을 버리므로, 일반 등급에 그대로 쓰면 4,355원이 4,350원이 된다(P1 위반).
- 배너는 `member` context processor가 아니라 필터로 할인율을 받는다. 설정을 읽는 곳이 하나로 남는다(G2).
- `header_extra.html`은 include되는 조각이라 그 파일 안에 `{% load member %}`가 있어야 한다.

## 남는 한계

- 이미 저장된 주문의 단가 · 금액은 저장된 값 그대로 보인다(`order_complete`는 다시 계산하지 않는다). 할인율을 바꿔도 지난 주문은 변하지 않는다.
- 문제 1 테스트 `test_c3_gold_member_price_column`(`catalog/tests/test_1_features.py`)은 설정을 덮어쓰지 않고 3,910원을 기대한다. 운영팀이 설정을 15%로 바꾸면 이 테스트는 실패한다(추측: 코드를 읽은 것이며 실행하지 않았다).

## 범위와 영향

- 수정 파일: `catalog/shop_views.py` · `catalog/templatetags/member.py` · `templates/partials/header_extra.html`
- 건드리지 않을 파일: `bakery/settings.py` · `catalog/context_processors.py` · `catalog/models.py` · `catalog/views.py` · `catalog/urls.py` · `catalog/templatetags/bakery_format.py` · `templates/catalog/`의 화면 템플릿
- 함께 영향받는 화면: 상품 목록의 회원가 칸, 상품 상세, 장바구니, 주문 완료, 머리글이 붙는 모든 화면(홈 · 픽업 예약 화면 포함)
- 영향 요약: 파일 3개를 바꾸면 상품 목록 · 상세의 골드 회원가, 장바구니 · 주문의 단가와 합계, 모든 화면 머리글의 할인 배너가 영향을 받는다.

## 할인율을 15%로 바꾸려면 지금 고쳐야 하는 곳

동작과 화면 글자가 바뀌는 곳은 4곳이다.

| # | 파일:줄 | 내용 | 영향 |
|---|---|---|---|
| 1 | `bakery/settings.py:69` | 설정 `"gold": 10` | 목록 · 상세 |
| 2 | `catalog/shop_views.py:70` | `product.price * 0.9` | 장바구니 |
| 3 | `catalog/shop_views.py:92` | `product.price * 0.9` | 주문 |
| 4 | `templates/partials/header_extra.html:11` | 화면 글자 「골드 회원 10% 할인」 | 배너 |

동작과 무관하지만 낡는 주석: `catalog/shop_views.py:69`(별도 줄), `:92`의 줄 끝 주석(3번과 같은 줄).
`catalog/tests/pricing_flow.py:9`의 설명 글에도 10%가 있으나 제공 테스트 도구의 예시라 고치지 않는다.
측정 기록의 「15%로 바꿀 곳: 4곳」과 같다. 고친 뒤에는 1번 한 곳이고, 그 값은 운영팀이 바꾼다(제약 3).

## 체크리스트(notes/keep-2.md)에 없는 영향 기능

keep-2에는 F-PRICING-001(일반 등급 정가)만 있다. 아래를 더해야 한다.
- ★ 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 (P2) — 끝자리를 버리는 정가(4,350 → 3,910)와 버릴 것이 없는 정가(5,000 → 4,500)
- ★ 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3)
- ★ 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 (P4)
- ★ (새 기능) 회원 등급을 고르고 적용할 수 있고, 일반 등급에는 배너와 회원가 칸이 없으며, 머리글이 붙는 화면이 열린다
