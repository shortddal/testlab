# 문제 2 회원가 — 코드 리뷰 (review-diff, 기준 baseline-2)

**확인 결과**

| 확인 | 결과 (통과 · 실패 · 확인 못함) | 근거 (파일:줄 또는 명령 출력) |
|---|---|---|
| 약속한 범위를 지켰나 | 통과 | `[범위] 통과 — baseline-2 뒤 수정 파일 3개 중 3개 바뀜 · 범위 밖 0개 · 테스트와 검증 도구 그대로` (`check.py 2 --label after`, 깨져 나온 구분 기호만 `—` · `·`로 옮김).<br>`git status`에서 바뀐 파일은 4개다. 수정 파일 3개와 `notes/FEATURE_MAP.md`이며, 매핑은 CLAUDE.md 「공통 규칙」의 매핑 유지에 해당한다. |
| 기능이 그대로인가 | 통과 | `[영향 범위] 바꿀 코드 7곳 → 영향을 받는 기능 8개 · 그중 테스트가 없는 기능 0개`<br>`[회귀 테스트] 5개 중 5개 통과` (P1 · P2 · P3 · P4 · C2 각 1개)<br>`[그 밖의 테스트] test_2_ids.py — 13개 중 13개 통과` |
| 완료 조건 1: 골드 금액이 모든 화면에서 P1~P4대로 같다 | 통과 | `[재현 테스트] 3개 중 3개 통과`. C1은 `장바구니 단가 3,910원 · 상세 회원가 3,910원`이다.<br>C1 테스트는 4,350 · 5,000 · 2,990원의 상세 · 장바구니 · 주문을 확인하고, P2는 목록까지, P4는 배너를 확인한다.<br>`catalog/shop_views.py:17`, `:64`, `:86`이 모두 `member_price`를 쓴다. |
| 완료 조건 2: 설정 한 곳만 바꾸면 다섯 화면이 따라간다 | 통과 | G1 `설정 반영 화면 5/5` (테스트에서 15%로 덮어씀)<br>G2 `설정 참조 1곳 · 하드코딩 0곳`<br>설정 참조는 `catalog/templatetags/member.py:17` 한 곳이다. |
| 공통 규칙 · 제약 사항 1~4 | 통과 | 테스트 값에 맞춘 분기나 상수가 없다 (`member.py:21-24`).<br>배너의 숫자는 설정에서 읽는다 (`templates/partials/header_extra.html:11`).<br>`bakery/settings.py`는 바뀌지 않았고, 금액 형식과 배너의 화면 구성도 그대로다. |

**지적**

| 구분 (필수 수정 · 참고) | 파일:줄 | 문제 | 고칠 방법 |
|---|---|---|---|
| 필수 수정 | — | 없음 | — |
| 참고 | `templates/partials/header_extra.html:11` | 이 파일은 매핑에서 「공용」이라 모든 화면에 영향을 준다. 이번 리뷰는 문제 2 검사만 돌렸으므로 다른 문제의 테스트 통과는 확인하지 못했다. | 마무리 전에 CLAUDE.md 「선별 실행」대로 `check.py all`을 돌린다. |

## 두 번째 리뷰 (code-review 절차 · `baseline-2...fixed-2`, 커밋 9b6a36b)

### Standards

| 구분(필수 수정 · 참고) | 파일:줄 | 문제 | 고칠 방법 |
|---|---|---|---|
| 필수 수정 | `notes/FEATURE_MAP.md` 「문제 2 회원가」 절의 F-PRICING-003 · F-PRICING-005 행 | CLAUDE.md 「매핑 유지」("바꾼 파일은 매핑에 고쳐 적는다")를 어긴다. `catalog/shop_views.py`의 장바구니(64행)와 주문(86행)이 이제 `member_price`를 부르는데 두 행의 「코드」 칸에 `catalog/templatetags/member.py`가 없다. `member_price`의 끝자리 처리를 바꾸면 선별 실행이 `test_c1_…`(C1)과 `test_p3_…`(P3)를 고르지 않는다. 두 테스트는 골드 금액을 확인한다. | 두 행에 `catalog/templatetags/member.py:member_price`를 더한다. F-PRICING-001 행도 골드 대조값과 상세 화면이 이 함수를 지나므로 함께 적는다. |
| 참고 | `notes/FEATURE_MAP.md` 「공용 코드」 절, F-PRICING-009 행 | 머리글(`header_extra.html:11`)이 `member.py`를 load해서 골드 등급이면 모든 화면이 `discount_rate`를 실행하는데, 「공용」 표시가 없고 F-PRICING-009(C2, 화면 열림) 행에도 없다. 끝에 돌리는 `check.py all`에서는 잡힌다. | `member.py`를 「공용 코드」에 올린다. 위 필수 수정도 선별 실행 면에서는 함께 해결된다. |
| 참고 | `catalog/shop_views.py:63-66`, `:85-88` | Duplicated Code(판단 사항). `if tier == "gold": member_price(...) else: product.price`가 장바구니와 주문에 똑같이 있다. 분기를 없애면 일반 4,355원이 4,350원이 되어 P1이 깨지므로 남긴 것 자체는 맞다. | 원하면 `unit_price(price, tier)` 같은 함수 하나로 모은다. |

### Spec

지적 없음.

- P1~P3: 상세(`shop_views.py:17`) · 장바구니(`:64`) · 주문(`:86`) · 목록(`product_list.html:22`)이 같은 `member_price`를 쓴다. 일반 등급은 장바구니와 주문에서 정가를 쓰고, 상세와 목록은 회원가를 보이지 않는다.
- P4와 완료 조건 「설정 한 곳」: 배너가 `discount_rate`를 거쳐 설정을 읽는다. 설정 참조는 `member.py:17` 한 곳이다.
- 제약 1~4: `bakery/settings.py`는 바뀌지 않았고(값 10), 금액 형식과 화면 구성도 그대로다. 뷰와 템플릿에 할인율 숫자가 없다.
- 요청에 없는 동작 추가는 없다. 테스트 · 검증 기준 · 검증 도구는 diff에 없다.
- 이 리뷰는 테스트와 `check.py`를 돌리지 않았다(git 조회와 코드 읽기).

**결론:** Standards 3건(필수 1 · 참고 2), 가장 큰 것은 매핑의 F-PRICING-003 · 005 행에 `member.py`가 빠진 것. Spec 0건.
