"""Инвариант №4 ТЗ: системы — «чёрные ящики».

systems/* не импортируют друг друга, state и loader. Разрешены только
dice.py и stdlib-модули, упомянутые в ТЗ (typing, dataclasses, random, re).
"""
import ast
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

ALLOWED = {"__future__", "dice", "typing", "dataclasses", "random", "re"}


def test_systems_isolation():
    systems_dir = Path(__file__).resolve().parent.parent / "systems"
    files = sorted(systems_dir.glob("*.py"))
    assert files, "папка systems не найдена"
    for path in files:
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    root = alias.name.split(".")[0]
                    assert root in ALLOWED, f"{path.name}: запрещённый импорт {alias.name}"
            elif isinstance(node, ast.ImportFrom):
                if node.level:  # относительный импорт: from . import dice / from .dice import x
                    modules = [alias.name for alias in node.names] if node.module is None else [node.module]
                else:
                    modules = [node.module or ""]
                for module in modules:
                    root = module.split(".")[0]
                    assert root in ALLOWED, f"{path.name}: запрещённый импорт from {module or node.module!r}"
