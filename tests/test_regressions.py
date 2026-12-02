"""Регрессионные тесты правок дирижёра (main.py) и save/load.

Покрывают: смертельную токсичность зелий, честный HP после боя
(победа с мёртвым героем — поражение), расход провизии по числу
дней в пути, восстановление int-ключей карты после загрузки сейва,
устойчивость show_map к строковым ключам, id/tags бойца из new_game.json.
"""
import json
import random
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import main
import ui
from core.loader import load_all
from core.state import GameState


class FakeRegistry:
    """Минимальный реестр для дирижёра: get / by_id / of_type."""

    def __init__(self, entities):
        self.by_id = {e["id"]: e for e in entities}
        self._all = list(entities)

    def get(self, eid):
        return self.by_id[eid]

    def of_type(self, etype):
        return {e["id"]: e for e in self._all if e.get("_type") == etype}


def make_state():
    return GameState({
        "player": {
            "id": 1, "name": "Бурт", "level": 1, "xp": 0,
            "stats": {"STR": 8, "AGI": 6, "CON": 7, "WITS": 6},
            "hp": 10, "hp_max": 10, "mp": 20, "mp_max": 20,
            "inventory": {}, "equipment": {}, "spells": [],
            "gold_copper": 0, "provisions": 6,
            "tags": ["has_blood", "grounded"],
        },
        "current_location": 7001,
        "world_map": {"nodes": {}, "edges": []},
        "time": {"day": 1, "season": "summer", "phase": "day"},
        "flags": {},
        "revealed": {},
        "rules": {
            "provisions_per_day": 1, "fists_damage": [1, 3],
            "hit_base": 0.65, "hit_agi": 0.03, "hit_min": 0.05, "hit_max": 0.95,
            "min_damage": 1, "defend_multiplier": 2,
            "perceive_base": 0.0, "perceive_wits_bonus": 0.05,
        },
    })


# ---------------- фикс 1: смертельная токсичность ----------------

def test_cmd_use_lethal_potion_kills(monkeypatch):
    registry = load_all(main.ROOT / "data")  # настоящий 3005: toxicity 15
    state = make_state()
    state.player["hp"] = 5
    state.player["hp_max"] = 5
    state.player["inventory"] = {"3005": 1}
    sentinel = GameState({"player": {"fresh": True}})
    monkeypatch.setattr(main, "_game_over", lambda s, r, reason="": sentinel)
    result = main.cmd_use(state, registry, 3005)
    assert state.player["hp"] == 0
    assert "3005" not in state.player["inventory"]  # склянка выпита до смерти
    assert result is sentinel


def test_cmd_use_weak_toxin_does_not_kill():
    registry = load_all(main.ROOT / "data")  # настоящий 3004: toxicity 1
    state = make_state()
    state.player["hp"] = 10
    state.player["hp_max"] = 10
    state.player["inventory"] = {"3004": 1}
    result = main.cmd_use(state, registry, 3004)
    assert result is None
    assert state.player["hp"] == 9  # 10 + 12 (кап 10) - 1


def test_cmd_use_terrible_potion_kills_at_full_hp(monkeypatch):
    # диздок §6.1: «зелье исцеления ужасного качества — смертельный яд»
    registry = load_all(main.ROOT / "data")  # настоящий 3006: toxicity 150
    state = make_state()
    state.player["hp"] = 100
    state.player["hp_max"] = 100
    state.player["inventory"] = {"3006": 1}
    sentinel = GameState({"player": {"fresh": True}})
    monkeypatch.setattr(main, "_game_over", lambda s, r, reason="": sentinel)
    result = main.cmd_use(state, registry, 3006)
    assert state.player["hp"] == 0
    assert result is sentinel


def test_game_over_exit_and_restart(monkeypatch):
    state = make_state()
    registry = FakeRegistry([])
    # «в» — выход из игры
    monkeypatch.setattr(ui, "ask", lambda *a, **k: "в")
    with pytest.raises(SystemExit):
        main._game_over(state, registry)
    # «н» — новая игра из шаблона
    monkeypatch.setattr(ui, "ask", lambda *a, **k: "н")
    fresh = main._game_over(state, registry)
    assert isinstance(fresh, GameState)
    assert fresh.player["name"] == "Бурт"
    assert fresh.player["hp"] == 100
    assert fresh.player["tags"] == ["has_blood", "grounded"]


# ---------------- фикс 2: честный HP после боя ----------------

def test_sync_player_keeps_zero_hp():
    state = make_state()
    main._sync_player(state, {"hp": -5, "mp": 3})
    assert state.player["hp"] == 0
    assert state.player["mp"] == 3


def test_victory_with_dead_player_is_defeat(monkeypatch):
    """Враг упал в тот же раунд, что и Бурт, — победа не засчитывается."""
    state = make_state()
    registry = FakeRegistry([
        {"id": 7001, "name": "Пещера", "environment_tags": []},
        {"id": 5001, "name": "Крыса", "hp": 1, "damage": [1, 1], "stats": {"AGI": 5},
         "visible": "Крыса."},
    ])

    def fake_run_round(party, enemies, actions, context):
        party, enemies = [dict(p) for p in party], [dict(e) for e in enemies]
        party[0]["hp"] = 0
        enemies[0]["hp"] = 0
        return {"log": [], "party": party, "enemies": enemies,
                "finished": True, "victory": True, "fled": False}

    monkeypatch.setattr(main.combat, "run_round", fake_run_round)
    monkeypatch.setattr(ui, "ask", lambda *a, **k: "атака 5001")
    outcome = main.combat_loop(state, registry, [registry.get(5001)], random.Random(0))
    assert outcome["result"] == "defeat"
    assert state.player["hp"] == 0


# ---------------- фикс 3: провизия по дням пути ----------------

def travel_state():
    state = make_state()
    state.data["world_map"] = {
        "nodes": {7001: {"id": 7001, "name": "Пещера"},
                  7002: {"id": 7002, "name": "Поляна"}},
        "edges": [{"from": 7001, "to": 7002, "km": 75.0}],  # 75 км / 30 = 2.5 дня
    }
    return state


def test_cmd_go_spends_provisions_by_days():
    state = travel_state()
    registry = FakeRegistry([{"id": 7002, "name": "Лесная поляна", "encounters": []}])
    assert main.cmd_go(state, registry, random.Random(0), 7002) is None
    assert state.location_id == 7002
    assert state.player["provisions"] == 3  # 6 - ceil(2.5) = 3
    assert state.data["time"]["day"] == 4  # 1 + 3 дня пути


def test_cmd_go_blocks_without_provisions():
    state = travel_state()
    state.player["provisions"] = 2  # нужно 3
    registry = FakeRegistry([{"id": 7002, "name": "Лесная поляна", "encounters": []}])
    assert main.cmd_go(state, registry, random.Random(0), 7002) is None
    assert state.location_id == 7001  # остались на месте
    assert state.player["provisions"] == 2
    assert state.data["time"]["day"] == 1


# ---------------- фикс 4: ключи карты после загрузки ----------------

def test_load_restores_int_keys_of_map(tmp_path):
    state = travel_state()
    save_path = tmp_path / "slot.json"
    state.save(save_path)
    raw = json.loads(save_path.read_text(encoding="utf-8"))
    assert all(isinstance(k, str) for k in raw["world_map"]["nodes"])  # JSON всё сломал
    loaded = GameState.load(save_path)
    assert set(loaded.data["world_map"]["nodes"]) == {7001, 7002}
    assert all(isinstance(k, int) for k in loaded.data["world_map"]["nodes"])


def test_show_map_survives_string_keys(capsys):
    world_map = {
        "nodes": {"7001": {"name": "Пещера"}, "7002": {"name": "Поляна"}},
        "edges": [{"from": 7001, "to": 7002, "km": 7.5}],
    }
    ui.show_map(world_map)  # раньше: KeyError
    out = capsys.readouterr().out
    assert "Пещера" in out and "Поляна" in out


# ---------------- фикс 3/5: id и tags бойца из данных ----------------

def test_make_party_reads_id_and_tags_from_player():
    state = make_state()
    state.player["id"] = 7
    state.player["tags"] = ["has_blood", "veteran"]
    party = main._make_party(state, FakeRegistry([]))
    assert party[0]["id"] == 7
    assert party[0]["tags"] == ["has_blood", "veteran"]


# ---------------- фикс 5b: скрытые подсказки ----------------

def test_look_reveals_hidden_hint_once(monkeypatch, capsys):
    state = make_state()
    state.data["rules"]["perceive_base"] = 1.0  # замечает всегда
    loc = {"id": 7001, "name": "Пещера", "visible": "Сыро и темно.",
           "connections": [], "environment_tags": [],
           "hidden": {"hint": "Мох серебрится у воды."}}
    registry = FakeRegistry([loc])
    main.cmd_look(state, registry, random.Random(0))
    assert "Мох серебрится у воды." in capsys.readouterr().out
    main.cmd_look(state, registry, random.Random(0))
    assert "Мох серебрится у воды." not in capsys.readouterr().out  # дважды не повторяем


def test_combat_start_reveals_enemy_hint(monkeypatch, capsys):
    state = make_state()
    state.data["rules"]["perceive_base"] = 1.0
    enemy_tpl = {"id": 5001, "name": "Каменная крыса", "hp": 18, "damage": [3, 6],
                 "stats": {"AGI": 5}, "visible": "Крыса.",
                 "hidden": {"xp": 10, "hint": "Бей в мягкое брюхо."}}
    registry = FakeRegistry([
        {"id": 7001, "name": "Пещера", "environment_tags": []},
        enemy_tpl,
    ])

    def fake_run_round(party, enemies, actions, context):
        party, enemies = [dict(p) for p in party], [dict(e) for e in enemies]
        enemies[0]["hp"] = 0
        return {"log": ["Победа!"], "party": party, "enemies": enemies,
                "finished": True, "victory": True, "fled": False}

    monkeypatch.setattr(main.combat, "run_round", fake_run_round)
    monkeypatch.setattr(ui, "ask", lambda *a, **k: "атака 5001")
    outcome = main.combat_loop(state, registry, [enemy_tpl], random.Random(0))
    assert outcome["result"] == "victory"
    assert "Бей в мягкое брюхо." in capsys.readouterr().out
