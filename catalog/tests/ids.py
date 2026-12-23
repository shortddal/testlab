"""기능 · 테스트 ID 검사의 공통 로직. notes/FEATURE_MAP.md와 테스트 파일이 어긋나면 알려 준다.

규칙: CLAUDE.md 「이름 규칙」. 테스트 파일은 test_2_ids.py(문제 1 · 2) · test_3_ids.py(문제 3).

보는 것: 주석의 ID · 기능 이름 · 번호 ↔ 매핑의 행 ↔ 함수 이름, 「경우」 줄이 있고 매핑의 괄호와 같은지.
"""

import ast
import re
from pathlib import Path

APP = Path(__file__).resolve().parents[2]
MAP_FILE = APP / "notes" / "FEATURE_MAP.md"
EXTRA_FILES = {1: ["catalog/tests/test_smoke.py"]}  # 이름 규칙 밖이지만 문제 1의 매핑에 적는 테스트
NO_NUMBER = "공통"  # 검증 기준에 번호가 없는 테스트의 「번호」

DOMAIN = "(CATALOG|PRICING|PICKUP|COMMON)"
FEATURE_ID = re.compile(rf"F-{DOMAIN}-\d{{3}}")
TEST_ID = re.compile(rf"T-{DOMAIN}-\d{{3}}-(FUNC|REG|INT|PERF)-\d{{3}}")
SECTION = re.compile(r"## 문제 (\d+)\b")
MAP_TEST = re.compile(r"(\S+)\s*→\s*(test\w*)\s*\((.+→.+)\)")
FEATURE_LINE = re.compile(rf"#\s*기능:\s*(.+?)\s*\(([A-Z]+\d*|{NO_NUMBER})\)\s*·\s*(F-\S+)\s*·\s*(T-\S+)\s*$")
CASE_LINE = re.compile(r"#\s*경우:\s*(.+→.+)")
NAME_NUMBER = re.compile(r"test_(ok|prio|[a-z]+\d+)_")  # 숫자 없는 번호는 문제 3의 OK · PRIO뿐이다


def read_map(text):
    """({문제 번호: [행]}, [(문제 번호, 오류)])."""
    sections, errors, problem, table_line = {}, [], None, 0
    for number, line in enumerate(text.splitlines(), 1):
        line = line.strip()
        if line.startswith("## "):
            match = SECTION.match(line)
            problem, table_line = int(match.group(1)) if match else None, 0
            if problem:
                sections[problem] = []
            continue
        if not problem or not line.startswith("|"):
            continue
        table_line += 1
        if table_line <= 2:  # 머리 줄과 구분 줄
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if len(cells) != 5:
            errors.append((problem, f"매핑 {number}번째 줄: 칸이 5개여야 하는데 {len(cells)}개다"))
            continue
        fid, name, _, tests_cell, num = cells
        tests = []
        for piece in filter(None, (p.strip() for p in tests_cell.split("<br>"))):
            match = MAP_TEST.fullmatch(piece)
            if match:
                tests.append(match.groups())
            else:
                errors.append((problem, f"매핑 {number}번째 줄: 테스트 칸은 「ID → 함수 이름 (경우 → 정답)」 꼴이어야 한다: {piece}"))
        empty = not tests_cell
        sections[problem].append({"fid": fid, "name": name, "tests": tests, "num": num, "empty": empty})
    return sections, errors


def read_tests(sources):
    """([(함수 이름, 라벨, 「기능」 줄, 「경우」 줄)]). sources = {모듈 이름: 소스 글}. 없는 줄은 빈 글자."""
    found = []
    for module, source in sources.items():
        lines = source.splitlines()
        for cls in (node for node in ast.parse(source).body if isinstance(node, ast.ClassDef)):
            for func in cls.body:
                if not isinstance(func, ast.FunctionDef) or not func.name.startswith("test"):
                    continue
                index = min([func.lineno, *(d.lineno for d in func.decorator_list)]) - 2
                above = []
                while index >= 0 and lines[index].strip().startswith("#"):  # 바로 위에 이어진 주석들
                    above.append(lines[index].strip())
                    index -= 1
                feature = next((x for x in above if re.match(r"#\s*기능:", x)), "")
                case = next((x for x in above if re.match(r"#\s*경우:", x)), "")
                found.append((func.name, f"{module}.{cls.name}.{func.name}", feature, case))
    return found


def test_sources(problem):
    files = [APP / app / "tests" / f"test_{problem}_{kind}.py"
             for app in ("catalog", "reservations") for kind in ("features", "problem")]
    files += [APP / name for name in EXTRA_FILES.get(problem, [])]
    return {".".join(file.relative_to(APP).with_suffix("").parts): file.read_text(encoding="utf-8")
            for file in files if file.exists()}


def format_errors(rows):
    errors = []
    for row in rows:
        fid = row["fid"]
        if not FEATURE_ID.fullmatch(fid):
            errors.append(f"기능 ID 형식이 틀렸다: {fid}")
        for tid, _, _ in row["tests"]:
            if not TEST_ID.fullmatch(tid):
                errors.append(f"테스트 ID 형식이 틀렸다: {tid}")
            elif tid.split("-")[1:3] != fid.split("-")[1:3]:
                errors.append(f"테스트 ID {tid}의 앞부분이 그 행의 기능 {fid}과 다르다")
    return errors


def duplicate_errors(sections, problem):
    """매핑 전체에서 겹치는 ID. 이 문제의 절에 걸린 것만 알린다."""
    seen = {}
    for number, rows in sections.items():
        for row in rows:
            for key in [row["fid"], *(tid for tid, _, _ in row["tests"])]:
                seen.setdefault(key, []).append(number)
    return [f"ID가 겹친다: {key}" for key, numbers in seen.items() if len(numbers) > 1 and problem in numbers]


def comment_errors(rows, tests):
    """테스트의 주석 두 줄, 함수 이름, 매핑의 행이 서로 같은지."""
    errors = []
    by_fid = {row["fid"]: row for row in rows}
    by_num = {row["num"]: row for row in rows}
    names = [name for name, _, _, _ in tests]
    errors += [f"함수 이름이 겹친다: {name}" for name in sorted(set(names)) if names.count(name) > 1]

    ids = {}  # 함수 이름 → 주석의 (기능 ID, 테스트 ID)
    for name, label, feature, case in tests:
        found = NAME_NUMBER.match(name)
        number = found.group(1).upper() if found else NO_NUMBER
        match = FEATURE_LINE.match(feature)
        if not match:
            row = by_num.get(number)
            if not (row and row["empty"]):
                errors.append(f"{label}: 「# 기능: 기능 이름 (번호) · 기능 ID · 테스트 ID」 줄이 없다")
            continue
        title, num, fid, tid = match.groups()
        row = by_fid.get(fid)
        if row is None:
            errors.append(f"{label}: 주석의 기능 ID {fid}가 매핑에 없다")
            continue
        if row["empty"]:
            continue
        ids[name] = (fid, tid)
        if title != row["name"]:
            errors.append(f"{label}: 주석의 기능 이름이 매핑과 다르다(매핑: {row['name']})")
        if num != row["num"]:
            errors.append(f"{label}: 주석의 번호 {num}이 매핑의 번호 {row['num']}과 다르다")
        if num != number:
            errors.append(f"{label}: 주석의 번호 {num}이 함수 이름의 번호 {number}과 다르다")
        entry = next((t for t in row["tests"] if t[:2] == (tid, name)), None)
        if entry is None:
            errors.append(f"{label}: 주석의 {fid} · {tid}가 매핑의 그 행에 없다")
        case_match = CASE_LINE.match(case)
        if not case_match:
            errors.append(f"{label}: 「# 경우: 입력 → 정답」 줄이 없다")
        elif entry and case_match.group(1).strip() != entry[2].strip():
            errors.append(f"{label}: 「경우」 줄이 매핑의 괄호와 다르다(매핑: {entry[2]})")

    for row in rows:
        for tid, name, _ in row["tests"]:
            if name not in names:
                errors.append(f"매핑의 함수 이름이 실제 테스트에 없다: {name}")
            elif name in ids and ids[name] != (row["fid"], tid):
                errors.append(f"매핑의 {row['fid']} · {tid} → {name}이 그 테스트의 주석 ID와 다르다")
    return errors


def find_errors(problem, map_text=None, sources=None):
    """문제 하나의 어긋난 곳을 사람이 읽을 문장 목록으로 돌려준다. 빈 목록이면 통과."""
    text = MAP_FILE.read_text(encoding="utf-8") if map_text is None else map_text
    sections, table_errors = read_map(text)
    if problem not in sections:
        return [f"매핑에 「## 문제 {problem}」 절이 없다"]
    rows = sections[problem]
    tests = read_tests(test_sources(problem) if sources is None else sources)

    errors = [message for number, message in table_errors if number == problem]
    errors += format_errors(rows)
    errors += duplicate_errors(sections, problem)
    errors += comment_errors(rows, tests)
    return errors
