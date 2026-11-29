"""Проверка сценариев поломок: каждый должен ронять ruff или pytest, а откат - чинить.

Запуск из корня репозитория: .venv/bin/python sim/check_scenarios.py
Работает на временных копиях в .sim-tmp/, рабочее дерево не трогает.
"""

import json
import shutil
import subprocess
import sys
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TMP = ROOT / ".sim-tmp"
IGNORE = shutil.ignore_patterns(
    ".git", ".venv", ".venv-*", ".sim-tmp", "__pycache__", ".pytest_cache",
    ".ruff_cache", ".hypothesis",
)  # fmt: skip
KINDS = {"test", "lint", "build", "dependency", "config", "flaky"}
PERSONAS = {"Аня Смирнова", "Петя Волков", "Вика Лебедева"}


def run_checks(workdir: Path, python: str) -> tuple[bool, str]:
    """Те же команды, что в CI. Возвращает (зелёный ли, что упало)."""
    failed = []
    ruff = subprocess.run([python, "-m", "ruff", "check", "."], cwd=workdir, capture_output=True, text=True)
    if ruff.returncode != 0:
        failed.append("ruff")
    pytest = subprocess.run(
        [python, "-m", "pytest", "-q", "-ra", "--tb=short", "-p", "no:cacheprovider"],
        cwd=workdir, capture_output=True, text=True,
    )  # fmt: skip
    if pytest.returncode != 0:
        failed.append("pytest")
    return not failed, "+".join(failed)


def apply_edits(workdir: Path, edits: list[dict], reverse: bool) -> None:
    for edit in edits:
        old, new = (edit["replace"], edit["find"]) if reverse else (edit["find"], edit["replace"])
        path = workdir / edit["path"]
        text = path.read_text(encoding="utf-8")
        assert text.count(old) == 1, f"{edit['path']}: подстрока должна встречаться ровно 1 раз: {old!r}"
        path.write_text(text.replace(old, new), encoding="utf-8")


def python_for(workdir: Path, base_python: str) -> str:
    """Если сценарий меняет зависимости, ставим их в свежее окружение, как это делает CI."""
    if (workdir / "requirements-dev.txt").read_text() == (ROOT / "requirements-dev.txt").read_text():
        return base_python
    env = TMP / "venv-deps"
    shutil.rmtree(env, ignore_errors=True)
    venv.create(env, with_pip=True)
    python = str(env / "bin" / "python")
    subprocess.run(
        [python, "-m", "pip", "install", "-q", "-r", "requirements-dev.txt"],
        cwd=workdir, check=True, capture_output=True,
    )  # fmt: skip
    return python


def main() -> int:
    scenarios = json.loads((ROOT / "sim" / "scenarios.json").read_text(encoding="utf-8"))
    ids = [s["id"] for s in scenarios]
    assert len(ids) == len(set(ids)), "id сценариев должны быть уникальны"
    for s in scenarios:
        assert s["kind"] in KINDS, f"{s['id']}: неизвестный kind {s['kind']}"
        assert {s["author_break"], s["author_fix"]} <= PERSONAS, f"{s['id']}: неизвестный автор"
        assert s["author_break"] != s["author_fix"], f"{s['id']}: чинит тот же, кто сломал"
        assert s["edits"], f"{s['id']}: нет правок"

    shutil.rmtree(TMP, ignore_errors=True)
    TMP.mkdir()
    base_python = sys.executable
    problems = 0
    try:
        green, failed = run_checks(ROOT, base_python)
        print(f"{'OK  ' if green else 'FAIL'} исходное состояние: {'зелёное' if green else failed}")
        if not green:
            return 1
        for s in scenarios:
            copy = TMP / s["id"]
            shutil.copytree(ROOT, copy, ignore=IGNORE)
            originals = {e["path"]: (copy / e["path"]).read_text(encoding="utf-8") for e in s["edits"]}
            try:
                apply_edits(copy, s["edits"], reverse=False)
                broken_green, failed = run_checks(copy, python_for(copy, base_python))
                apply_edits(copy, s["edits"], reverse=True)
                restored = all((copy / p).read_text(encoding="utf-8") == t for p, t in originals.items())
                fixed_green, _ = run_checks(copy, base_python)
            except AssertionError as err:
                print(f"FAIL {s['id']}: {err}")
                problems += 1
                continue
            ok = (not broken_green) and restored and fixed_green
            problems += not ok
            print(f"{'OK  ' if ok else 'FAIL'} {s['id']:<26} [{s['kind']}] ломает: {failed or 'ничего'}; откат зелёный: {fixed_green}")
    finally:
        shutil.rmtree(TMP, ignore_errors=True)
    print(f"Сценариев: {len(scenarios)}, проблем: {problems}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
