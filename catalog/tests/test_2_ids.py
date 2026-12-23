"""문제 1 · 2의 기능 · 테스트 ID 검사와, 검사 로직 자체의 확인. 로직: catalog/tests/ids.py."""

from django.test import SimpleTestCase

from catalog.tests.ids import find_errors

HEAD = "## 문제 2 회원가\n\n| 기능 ID | 기능 | 코드 | 테스트 | 번호 |\n|---|---|---|---|---|\n"
HEAD_1 = HEAD.replace("문제 2 회원가", "문제 1 상품 목록")
CASE = "정가 4,350원 → 「3,910원」"
FEATURE = "# 기능: 가격이 보인다 (P1) · F-PRICING-001 · T-PRICING-001-FUNC-001"


def row(fid="F-PRICING-001", tid="T-PRICING-001-FUNC-001", name="가격이 보인다", func="test_p1_price", num="P1", case=CASE):
    tests = f"{tid} → {func} ({case})" if tid else ""
    return f"| {fid} | {name} | `a.py` | {tests} | {num} |\n"


def source(feature=FEATURE, case=f"# 경우: {CASE}", func="test_p1_price"):
    comments = "".join(f"    {line}\n" for line in (feature, case) if line)
    text = f"class PriceTest:\n{comments}    @decorator\n    def {func}(self):\n        pass\n"
    return {"catalog.tests.test_2_features": text}


class RealMapTest(SimpleTestCase):
    def test_problem_1_ids_match(self):
        self.assertEqual(find_errors(1), [])

    def test_problem_2_ids_match(self):
        self.assertEqual(find_errors(2), [])


class CheckerTest(SimpleTestCase):
    def assert_error(self, part, rows, sources=None):
        errors = find_errors(2, HEAD + rows, source() if sources is None else sources)
        self.assertTrue(any(part in error for error in errors), errors)

    def test_matching_map_and_comments_pass(self):
        self.assertEqual(find_errors(2, HEAD + row(), source()), [])

    def test_problem_1_is_checked_the_same_way(self):
        self.assertEqual(find_errors(1, HEAD_1 + row(), source()), [])
        for sources in (source(feature="# 가격이 보인다"), source(case="")):
            self.assertNotEqual(find_errors(1, HEAD_1 + row(), sources), [])

    def test_test_without_number_passes_as_common(self):
        feature = "# 기능: 화면이 열린다 (공통) · F-COMMON-001 · T-COMMON-001-FUNC-001"
        rows = row(fid="F-COMMON-001", tid="T-COMMON-001-FUNC-001", name="화면이 열린다", func="test_pages_open", num="공통")
        self.assertEqual(find_errors(1, HEAD_1 + rows, source(feature=feature, func="test_pages_open")), [])

    def test_number_without_digits_passes(self):
        for num, func in (("OK", "test_ok_saved"), ("PRIO", "test_prio_first")):
            with self.subTest(num=num):
                sources = source(feature=FEATURE.replace("(P1)", f"({num})"), func=func)
                self.assertEqual(find_errors(2, HEAD + row(num=num, func=func), sources), [])

    def test_wrong_id_format(self):
        self.assert_error("기능 ID 형식", row(fid="F-PRICE-1"))
        self.assert_error("테스트 ID 형식", row(tid="T-PRICING-001-UNIT-001"))
        self.assert_error("앞부분이", row(tid="T-PRICING-002-FUNC-001"))

    def test_duplicate_ids_and_names(self):
        self.assert_error("ID가 겹친다", row() + row())
        twice = source()["catalog.tests.test_2_features"]
        self.assert_error("함수 이름이 겹친다", row(), {"a": twice, "b": twice})

    def test_table_shape(self):
        self.assert_error("칸이 5개", "| F-PRICING-001 | 가격 |\n")
        self.assert_error("꼴이어야", row().replace(f" ({CASE})", ""))

    def test_function_name_mismatch(self):
        self.assert_error("실제 테스트에 없다", row(func="test_p1_other"))
        self.assert_error("함수 이름의 번호", row(), source(func="test_p2_price"))

    def test_comment_mismatch(self):
        self.assert_error("기능 이름이", row(name="다른 이름"))
        self.assert_error("매핑의 번호", row(num="P2"))
        self.assert_error("줄이 없다", row(), source(feature="# 가격이 보인다"))
        self.assert_error("매핑에 없다", row(), source(feature=FEATURE.replace("F-PRICING-001", "F-PRICING-009")))
        self.assert_error("그 행에 없다", row(), source(feature=FEATURE.replace("FUNC-001", "FUNC-002")))
        self.assert_error("주석 ID와 다르다", row(), source(feature=FEATURE.replace("FUNC-001", "FUNC-002")))

    def test_case_line(self):
        self.assert_error("「# 경우", row(), source(case=""))
        self.assert_error("「# 경우", row(), source(case="# 경우: 화살표 없음"))
        self.assert_error("괄호와 다르다", row(), source(case="# 경우: 정가 5,000원 → 「4,500원」"))

    def test_empty_test_cell_is_skipped(self):
        for sources in (source(), source(feature="# 가격이 보인다", case=""), {}):
            self.assertEqual(find_errors(2, HEAD + row(tid=""), sources), [])
