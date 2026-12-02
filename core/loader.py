"""Загрузка всех JSON в реестр по ID."""
from __future__ import annotations
import json
from pathlib import Path
from .schemas import FOLDER_SPEC

class Registry:
    def __init__(self) -> None:
        self.by_id: dict[int, dict] = {}
        self.by_type: dict[str, dict[int, dict]] = {}
    def add(self, entity_type: str, entity: dict) -> None:
        eid = entity["id"]
        if eid in self.by_id: raise ValueError(f"дубль id={eid}")
        self.by_id[eid] = entity
        self.by_type.setdefault(entity_type, {})[eid] = entity
    def get(self, entity_id: int) -> dict: return self.by_id[entity_id]
    def of_type(self, entity_type: str) -> dict[int, dict]: return self.by_type.get(entity_type, {})

def load_all(data_dir: Path) -> Registry:
    reg = Registry()
    for folder, (etype, _, _) in FOLDER_SPEC.items():
        sub = data_dir / folder
        if not sub.exists(): continue
        for path in sorted(sub.glob("*.json")):
            reg.add(etype, json.loads(path.read_text(encoding="utf-8")))
    return reg
