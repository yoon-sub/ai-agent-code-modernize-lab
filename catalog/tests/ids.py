"""기능 ID · 테스트 ID 검사의 공통 로직 (CLAUDE.md 「이름 규칙」의 「기능 ID · 테스트 ID」).

매핑(notes/FEATURE_MAP.md)과 테스트 바로 위 주석을 읽어 세 가지를 본다.
1. 형식 — 기능 ID F-{DOMAIN}-{NNN}, 테스트 ID T-{DOMAIN}-{NNN}-{TYPE}-{NNN}, 테스트 ID의 앞부분이 그 행의 기능 ID와 같은가
2. 중복 — 같은 기능 ID · 테스트 ID가 두 번 나오지 않는가
3. 어긋남 — 매핑의 「테스트 ID → 이름」마다 그 이름의 테스트가 있고 바로 위 주석에 같은 기능 ID · 테스트 ID가 있는가,
   거꾸로 주석에 테스트 ID가 있는 테스트가 매핑에 같은 이름으로 있는가

테스트 칸이 빈 행(아직 테스트를 만들기 전인 기능)은 3을 건너뛴다.
"""

import re

from django.conf import settings

MAP_FILE = settings.BASE_DIR / "notes" / "FEATURE_MAP.md"
TEST_DIRS = [settings.BASE_DIR / "catalog" / "tests", settings.BASE_DIR / "reservations" / "tests"]

DOMAINS = ("CATALOG", "PRICING", "PICKUP", "COMMON")
TYPES = ("FUNC", "REG", "INT", "PERF")
FEATURE_ID = re.compile(rf"^F-({'|'.join(DOMAINS)})-(\d{{3}})$")
TEST_ID = re.compile(rf"^T-({'|'.join(DOMAINS)})-(\d{{3}})-({'|'.join(TYPES)})-(\d{{3}})$")
TEST_PAIR = re.compile(r"(T-[A-Z]+-\d+-[A-Z]+-\d+)\s*→\s*(test_\w+)")
ANY_TEST_ID = re.compile(r"\bT-[A-Z]+-\d+-[A-Z]+-\d+\b")
ANY_FEATURE_ID = re.compile(r"\bF-[A-Z]+-\d+\b")


def map_rows():
    """매핑 표의 행 → [{"feature": 기능 ID, "tests": [(테스트 ID, 이름)], "line": 줄 번호}]"""
    rows = []
    for number, line in enumerate(MAP_FILE.read_text(encoding="utf-8").splitlines(), 1):
        if not line.startswith("| F-"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        rows.append({"feature": cells[0], "tests": TEST_PAIR.findall(cells[3]) if len(cells) > 3 else [], "line": number})
    return rows


def test_comments():
    """테스트 함수 이름 → 바로 위 주석 줄(여러 파일에 같은 이름이 있으면 모두)."""
    found = {}
    for folder in TEST_DIRS:
        for file in sorted(folder.glob("test_*.py")):
            lines = file.read_text(encoding="utf-8").splitlines()
            for index, line in enumerate(lines):
                m = re.match(r"\s*def (test_\w+)\(", line)
                if m:
                    above = lines[index - 1].strip() if index else ""
                    found.setdefault(m.group(1), []).append((f"{file.name}:{index + 1}", above if above.startswith("#") else ""))
    return found


def in_domains(identifier, domains):
    return any(identifier.startswith(f"{prefix}-{domain}-") for domain in domains for prefix in ("F", "T"))


def format_problems(domains):
    problems = []
    for row in map_rows():
        if not in_domains(row["feature"], domains):
            continue
        fm = FEATURE_ID.match(row["feature"])
        if not fm:
            problems.append(f"FEATURE_MAP.md:{row['line']} 기능 ID 형식이 아니다: {row['feature']}")
            continue
        for test_id, _ in row["tests"]:
            tm = TEST_ID.match(test_id)
            if not tm:
                problems.append(f"FEATURE_MAP.md:{row['line']} 테스트 ID 형식이 아니다: {test_id}")
            elif tm.group(1, 2) != fm.group(1, 2):
                problems.append(f"FEATURE_MAP.md:{row['line']} 테스트 ID {test_id}가 행의 기능 {row['feature']}과 맞지 않는다")
    return problems


def duplicate_problems(domains):
    problems, features, tests = [], {}, {}
    for row in map_rows():
        features.setdefault(row["feature"], []).append(row["line"])
        for test_id, _ in row["tests"]:
            tests.setdefault(test_id, []).append(row["line"])
    for kind, seen in (("기능 ID", features), ("테스트 ID", tests)):
        for identifier, lines in seen.items():
            if len(lines) > 1 and in_domains(identifier, domains):
                problems.append(f"{kind} {identifier}가 매핑 {len(lines)}곳(줄 {lines})에 있다")
    for name, places in test_comments().items():
        ids = [i for _, comment in places for i in ANY_TEST_ID.findall(comment) if in_domains(i, domains)]
        for identifier in set(ids):
            owners = [n for n, ps in test_comments().items() for _, c in ps if identifier in ANY_TEST_ID.findall(c)]
            if len(owners) > 1:
                problems.append(f"테스트 ID {identifier}가 테스트 {sorted(set(owners))} 주석에 함께 있다")
    return sorted(set(problems))


def link_problems(domains):
    problems, comments, mapped = [], test_comments(), {}
    for row in map_rows():
        if not in_domains(row["feature"], domains):
            continue
        for test_id, name in row["tests"]:
            mapped[test_id] = name
            places = comments.get(name)
            if not places:
                problems.append(f"매핑의 {test_id} → {name}: 그 이름의 테스트가 없다")
                continue
            for where, comment in places:
                if test_id not in ANY_TEST_ID.findall(comment) or row["feature"] not in ANY_FEATURE_ID.findall(comment):
                    problems.append(f"{where} {name} 위 주석에 {row['feature']} · {test_id}가 없다 (주석: {comment or '없음'})")
    for name, places in comments.items():
        for where, comment in places:
            for test_id in ANY_TEST_ID.findall(comment):
                if in_domains(test_id, domains) and mapped.get(test_id) != name:
                    problems.append(f"{where} {name} 주석의 {test_id}가 매핑에 이 이름으로 없다")
    return problems
