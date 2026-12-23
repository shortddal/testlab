"""문제 3의 기능 · 테스트 ID 검사. 로직: catalog/tests/ids.py."""

from django.test import SimpleTestCase

from catalog.tests.ids import find_errors


class RealMapTest(SimpleTestCase):
    def test_problem_3_ids_match(self):
        self.assertEqual(find_errors(3), [])
