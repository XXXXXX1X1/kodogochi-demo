"""Проверка библиотеки симулятора: поломки роняют CI, починки возвращают файлы и зелёный цвет.

Запуск из корня репозитория: .venv/bin/python sim/check_scenarios.py
Работает на временных копиях в .sim-tmp/, рабочее дерево не трогает. Для каждого сценария:
  поломка -> красно; с wrong_fix -> всё ещё красно; настоящая починка -> зелено и файлы побайтово исходные.
Мелкие правки из chores.json и PR из prs.json должны оставлять сборку зелёной.
"""

import json
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TMP = ROOT / ".sim-tmp"
IGNORE = shutil.ignore_patterns(
    ".git", ".venv", ".venv-*", ".sim-tmp", "__pycache__", ".pytest_cache",
    ".ruff_cache", ".mypy_cache", ".hypothesis",
)  # fmt: skip
KINDS = {"test", "cross", "lint", "types", "build", "dependency", "config"}
PERSONAS = {"Аня Смирнова", "Петя Волков", "Вика Лебедева"}
MIN_SCENARIOS, MIN_WRONG_FIX, MIN_PR = 25, 6, 8
Edit = dict[str, str]


def run(cmd: list[str], workdir: Path) -> bool:
    return subprocess.run(cmd, cwd=workdir, capture_output=True).returncode == 0


def run_checks(workdir: Path) -> str:
    """Те же шаги, что в CI. Возвращает через плюс всё, что покраснело; пустая строка - зелёное."""
    python = sys.executable
    failed = []
    if (workdir / "requirements-dev.txt").read_bytes() != (ROOT / "requirements-dev.txt").read_bytes():
        # dry-run достаточно: так CI и падает на несуществующей версии, окружение не нужно
        if not run([python, "-m", "pip", "install", "--dry-run", "-q", "-r", "requirements-dev.txt"], workdir):
            return "install"
    if not run([python, "-m", "ruff", "check", "."], workdir):
        failed.append("ruff")
    if not run([python, "-m", "mypy", "--cache-dir", ".mypy_cache"], workdir):
        failed.append("mypy")
    if not run([python, "-m", "pytest", "-q", "-p", "no:cacheprovider"], workdir):
        failed.append("pytest")
    return "+".join(failed)


def apply_edits(workdir: Path, edits: list[Edit]) -> None:
    for edit in edits:
        path = workdir / edit["path"]
        text = path.read_text(encoding="utf-8")
        assert text.count(edit["find"]) == 1, (
            f"{edit['path']}: подстрока должна встречаться ровно 1 раз: {edit['find']!r}"
        )
        path.write_text(text.replace(edit["find"], edit["replace"]), encoding="utf-8")


def inverse(edits: list[Edit]) -> list[Edit]:
    return [{**e, "find": e["replace"], "replace": e["find"]} for e in reversed(edits)]


def check_structure(scenarios: list[dict]) -> None:
    ids = [s["id"] for s in scenarios]
    assert len(ids) == len(set(ids)), "id сценариев должны быть уникальны"
    assert len(scenarios) >= MIN_SCENARIOS, f"сценариев меньше {MIN_SCENARIOS}"
    assert sum("wrong_fix" in s for s in scenarios) >= MIN_WRONG_FIX, f"wrong_fix меньше {MIN_WRONG_FIX}"
    assert sum(bool(s.get("pr")) for s in scenarios) >= MIN_PR, f"pr меньше {MIN_PR}"
    for s in scenarios:
        assert s["kind"] in KINDS, f"{s['id']}: неизвестный kind {s['kind']}"
        assert {s["author_break"], s["author_fix"]} <= PERSONAS, f"{s['id']}: неизвестный автор"
        assert s["author_break"] != s["author_fix"], f"{s['id']}: чинит тот же, кто сломал"
        assert s["edits"], f"{s['id']}: нет правок"
        wrong = s.get("wrong_fix")
        if wrong:
            trio = {s["author_break"], s["author_fix"], wrong["author"]}
            assert len(trio) == 3, f"{s['id']}: wrong_fix должен писать третий персонаж"
            assert wrong["edits"] and len({e["path"] for e in wrong["edits"]}) == 1, (
                f"{s['id']}: wrong_fix должен менять один файл"
            )
        for e in s["edits"] + (wrong["edits"] if wrong else []):
            assert e["find"] and e["replace"] and e["find"] != e["replace"], f"{s['id']}: пустая или лишняя правка"


def check_scenario(s: dict) -> str | None:
    """None, если сценарий в порядке, иначе описание проблемы."""
    copy = TMP / s["id"]
    shutil.copytree(ROOT, copy, ignore=IGNORE)
    paths = {e["path"] for e in s["edits"] + s.get("wrong_fix", {}).get("edits", [])}
    originals = {p: (copy / p).read_bytes() for p in paths}
    try:
        apply_edits(copy, s["edits"])
        broken = run_checks(copy)
        if not broken:
            return "поломка не роняет CI"
        applied = s["edits"]
        if "wrong_fix" in s:
            apply_edits(copy, s["wrong_fix"]["edits"])
            still = run_checks(copy)
            if not still:
                return "после wrong_fix сборка позеленела"
            applied = applied + s["wrong_fix"]["edits"]
        apply_edits(copy, inverse(applied))
        if any((copy / p).read_bytes() != data for p, data in originals.items()):
            return "после починки файлы отличаются от исходных"
        if fixed := run_checks(copy):
            return f"после починки красно: {fixed}"
    except AssertionError as err:
        return str(err)
    finally:
        shutil.rmtree(copy, ignore_errors=True)
    wrong_note = ", wrong_fix красный" if "wrong_fix" in s else ""
    print(f"OK   {s['id']:<34} [{s['kind']}] ломает: {broken}{wrong_note}")
    return None


def check_append(name: str, item: dict) -> str | None:
    copy = TMP / name
    shutil.copytree(ROOT, copy, ignore=IGNORE)
    try:
        path = copy / item["path"]
        path.write_text(path.read_text(encoding="utf-8") + item["append"], encoding="utf-8")
        if failed := run_checks(copy):
            return f"красно: {failed}"
    finally:
        shutil.rmtree(copy, ignore_errors=True)
    return None


def main() -> int:
    sim = ROOT / "sim"
    scenarios = json.loads((sim / "scenarios.json").read_text(encoding="utf-8"))
    chores = json.loads((sim / "chores.json").read_text(encoding="utf-8"))
    prs = json.loads((sim / "prs.json").read_text(encoding="utf-8"))
    check_structure(scenarios)

    shutil.rmtree(TMP, ignore_errors=True)
    TMP.mkdir()
    problems = 0
    try:
        if state := run_checks(ROOT):
            print(f"FAIL исходное состояние красное: {state}")
            return 1
        print("OK   исходное состояние зелёное")
        jobs = [(s["id"], check_scenario, s) for s in scenarios]
        jobs += [(f"chore-{i}", check_append, c) for i, c in enumerate(chores)]
        jobs += [(f"pr-{i}", check_append, p) for i, p in enumerate(prs)]
        with ThreadPoolExecutor(max_workers=4) as pool:
            futures = [(name, pool.submit(fn, *((name, arg) if fn is check_append else (arg,))))
                       for name, fn, arg in jobs]
            for name, future in futures:
                if error := future.result():
                    problems += 1
                    print(f"FAIL {name}: {error}")
                elif name.startswith(("chore-", "pr-")):
                    print(f"OK   {name} остаётся зелёным")
    finally:
        shutil.rmtree(TMP, ignore_errors=True)
    print(f"Сценариев: {len(scenarios)}, мелких правок: {len(chores)}, PR: {len(prs)}, проблем: {problems}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
