"""Проверка, что systems/* не импортируют друг друга и core."""
import ast
import pathlib

ALLOWED = {"dice", "typing", "random", "dataclasses"}
SYSTEMS = pathlib.Path("game/systems")

def test_no_cross_imports():
    for py in SYSTEMS.glob("*.py"):
        if py.name in ("dice.py", "__init__.py"): continue
        tree = ast.parse(py.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                if node.module:
                    module_name = node.module.split(".")[-1]
                    assert module_name in ALLOWED or module_name == py.stem, f"{py.name} импортирует запрещённый модуль: {node.module}"
