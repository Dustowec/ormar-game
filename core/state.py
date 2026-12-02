"""Управление состоянием мира и save/load."""
from __future__ import annotations
import json
from pathlib import Path

class GameState:
    def __init__(self, data: dict) -> None: self.data = data
    @classmethod
    def new(cls, template_path: Path) -> "GameState": return cls(json.loads(template_path.read_text(encoding="utf-8")))
    @property
    def player(self) -> dict: return self.data["player"]
    @property
    def location_id(self) -> int: return self.data["current_location"]
    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.data, ensure_ascii=False, indent=2), encoding="utf-8")
    @classmethod
    def load(cls, path: Path) -> "GameState":
        data = json.loads(path.read_text(encoding="utf-8"))
        # JSON перевозит int-ключи dicts в строки; возвращаем ключам узлов карты
        # int, чтобы edges "from"/"to" снова находили узлы (фикс KeyError в карте)
        nodes = (data.get("world_map") or {}).get("nodes")
        if isinstance(nodes, dict):
            data["world_map"]["nodes"] = {
                (int(k) if str(k).isdigit() else k): v for k, v in nodes.items()
            }
        return cls(data)
