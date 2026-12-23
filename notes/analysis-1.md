# 문제 1 상품 목록 — 원인 분석

코드는 고치지 않았다. 분석만 했다.

## 요청이 지나가는 길

1. 주소: `catalog/urls.py:9` — `/products/` → `views.product_list`
2. 뷰: `catalog/views.py:27-40` — 판매 중 상품을 종류 순서 · 이름 순으로 가져온다. `select_related` · `prefetch_related`가 없다.
3. 템플릿: `templates/catalog/product_list.html:17-28` — 상품 한 줄마다 아래 속성을 읽는다.
4. 모델: `catalog/models.py:52-72` — 속성이 부를 때마다 쿼리를 새로 보낸다.

## 원인 — 상품 1개마다 쿼리 5개 (N+1)

| 쿼리 | 부르는 곳 | 모델 · 이유 | 상품 1개당 |
|---|---|---|---|
| 종류 | `product_list.html:20` `product.category.name` | FK를 미리 가져오지 않음 (`views.py:29`) | 1 |
| 주요 재료 | `product_list.html:23` `product.ingredient_names` | `models.py:54` `order_by` | 1 |
| 재고 합 | `product_list.html:24` `product.stock_total` | `models.py:62` `aggregate` | 1 |
| 별점 (class 판단) | `product_list.html:27` 첫 번째 `product.rating_summary` | `models.py:68` `aggregate` | 1 |
| 별점 (글자 출력) | `product_list.html:27` 두 번째 `product.rating_summary` | 같은 속성을 다시 계산 (저장해 두지 않음) | 1 |

화면당 고정 쿼리: 상품 목록(`views.py:29`, `product_list.html:5`) 1 + 종류 칸(`views.py:37`) 1 + 종류를 골랐을 때 종류 찾기(`views.py:33`) 1.

### 계산값과 잰 값

| 화면 | 계산 | 잰 값 |
|---|---|---|
| 케이크 | 5 × 20 + 3 = 103 | 103 |
| 식빵·하드빵 | 5 × 120 + 3 = 603 | 603 |
| 전체 | 5 × 600 + 2 = 3,002 | 3,002 |

세 화면 모두 일치한다.

디버그 바(`?category=cake&sql=1`)의 패턴별 개수도 같다: 리뷰 40 · 종류 20 · 재료 20 · 재고 20 · 고정 3 = 103.

## 고치는 방법 두 가지

| | 방법 A: 뷰에서 미리 가져오고 모델 속성은 그 결과로 계산 | 방법 B: 뷰에서 DB가 계산하게 함(`annotate`) |
|---|---|---|
| 내용 | `views.py`: `select_related("category")` + `prefetch_related`(재료, 재고와 매장, 리뷰). `models.py`: 세 속성이 `.all()` 결과를 파이썬에서 정렬 · 거르기 · 더하기 | `views.py`: 재고 합 · 별점 합 · 리뷰 수를 서브쿼리로 붙이고, 재료는 `Prefetch`. 템플릿은 새 이름을 읽음 |
| 바꾸는 파일 | 2개: `views.py` · `models.py` | 3개 이상: `views.py` · `product_list.html` · `models.py`(R3 · R5 형식을 함께 쓰려면) |
| 화면당 쿼리 | 6개 안팎 (상품 수와 무관) | 4개 안팎 (상품 수와 무관) |
| 위험 | 리뷰 · 재고 행을 모두 메모리로 읽는다 | `annotate` 이름이 속성 이름과 겹치면 안 됨. 재고와 리뷰를 한 번에 join하면 합이 곱해짐. 상세 화면과 형식이 두 곳으로 갈라짐 |

**추천: 방법 A.** 바꾸는 파일이 적고, 템플릿을 그대로 두어 화면 형식이 바뀔 여지가 작다. R3 · R4 · R5 규칙이 모델 한 곳에 남는다.

고칠 때 지킬 것:
- R5: `Decimal` + `ROUND_HALF_UP` 계산을 그대로 둔다. `round()`를 쓰지 않는다.
- R4: 영업 중 매장만 더한다. 매장도 함께 미리 가져오지 않으면 재고마다 쿼리가 다시 생긴다.
- R3: 이름순 정렬을 유지한다.
- 제약 1 · 2: 페이지 나누기 · 화면 저장(cache)은 쓰지 않는다.

### 남는 한계 (추측)

쿼리 수는 상품 수와 무관해진다. 그러나 600줄을 읽고 그리는 시간은 여전히 상품 수에 따라 늘어난다. 지금 시간 중 쿼리가 차지하는 비율은 따로 재지 않았다. 개선 폭은 고친 뒤 `check.py 1 --label after`로 확인한다.

## 영향 범위

- `rating_summary`(`models.py:66`)는 상품 상세(`product_detail.html:21`)도 쓴다. 상세 화면의 리뷰 제목 옆 별점이 함께 영향을 받는다.
- `ingredient_names` · `stock_total`은 목록 템플릿에서만 쓴다. 상세의 재료 · 재고는 `shop_views.py:24-25`가 따로 가져온다.
- 뷰의 조회를 바꾸므로 목록 화면 전체(종류 필터, 건수, 링크, 골드 회원가 칸)를 확인해야 한다.
- `category_nav()`(`views.py:9`)는 바꾸지 않으므로 홈 화면은 영향이 없다.

## 건드리지 않을 파일

`templates/catalog/product_list.html` · `templates/catalog/product_detail.html` · `catalog/shop_views.py` · `catalog/context_processors.py` · `catalog/templatetags/` · `templates/base.html` · `templates/partials/` · `reservations/` · `bakery/` · `catalog/seeding.py` · `harness/` · `docs/`
