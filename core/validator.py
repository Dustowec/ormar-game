"""Валидатор JSON по схемам и проверка уникальности ID."""
from __future__ import annotations
import json
from pathlib import Path
from typing import Any
from .schemas import SCHEMAS, FOLDER_SPEC

def _type_ok(value: Any, expected: Any) -> bool:
    if isinstance(expected, list) and len(expected) == 2:
        return isinstance(value, list) and len(value) == 2 and all(isinstance(v, expected[0]) for v in value)
    if isinstance(expected, type):
        if isinstance(value, bool) and expected is not bool: return False
        return isinstance(value, expected)
    return True

def validate_entity(entity_type: str, data: dict) -> list[str]:
    errors: list[str] = []
    schema = SCHEMAS.get(entity_type)
    if not schema: return [f"нет схемы для типа '{entity_type}'"]
    for key, expected in schema.items():
        optional = key.endswith("?")
        real_key = key.rstrip("?")
        if real_key not in data:
            if not optional: errors.append(f"отсутствует обязательное поле '{real_key}'")
            continue
        if not _type_ok(data[real_key], expected):
            errors.append(f"поле '{real_key}': ожидался {expected}, получено {type(data[real_key]).__name__}")
    extra = set(data) - {k.rstrip("?") for k in schema}
    if extra: errors.append(f"лишние поля: {sorted(extra)}")
    return errors

def validate_all(data_dir: Path) -> tuple[int, list[str]]:
    seen_ids: dict[int, Path] = {}
    errors: list[str] = []
    count = 0
    for folder, (etype, lo, hi) in FOLDER_SPEC.items():
        sub = data_dir / folder
        if not sub.exists(): continue
        for path in sorted(sub.glob("*.json")):
            count += 1
            try: data = json.loads(path.read_text(encoding="utf-8"))
            except json.JSONDecodeError as e:
                errors.append(f"{path}: невалидный JSON ({e})")
                continue
            for err in validate_entity(etype, data): errors.append(f"{path.name}: {err}")
            eid = data.get("id")
            if not isinstance(eid, int):
                errors.append(f"{path.name}: id должен быть int")
                continue
            if not (lo <= eid <= hi): errors.append(f"{path.name}: id={eid} вне диапазона {lo}..{hi}")
            if eid in seen_ids: errors.append(f"дубль id={eid}: {path.name} и {seen_ids[eid].name}")
            else: seen_ids[eid] = path
    return count, errors

if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent / "data"
    total, errs = validate_all(root)
    if errs:
        print(f"[ERROR] Найдено {len(errs)} ошибок:")
        for e in errs: print(" ", e)
        raise SystemExit(1)
    print(f"[OK] OK, {total} сущностей валидны")
