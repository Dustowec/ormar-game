"""Тесты диалогов: фильтрация вариантов и расчёт последствий выбора."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from systems import dialogues

NPC = {"id": 6004, "name": "Кайла", "role": "herbalist", "location_id": 7102,
       "dialogues": {"greeting": "...", "options": [
           {"id": "hire", "text": "Выкупить из кабалы (105 медных)",
            "requires": {"not_flags": ["kayla_hired"], "gold_copper": 105},
            "reply": "ок",
            "effects": {"gold_copper": -105, "set_flags": {"kayla_hired": True},
                        "add_items": {"12001": 2}, "xp": 10}},
           {"id": "turnin", "text": "Сдать хвост (15 медных, комиссия 20%)",
            "requires": {"flags": ["contract_rats"], "items": {"11001": 1}},
            "reply": "ок",
            "effects": {"remove_items": {"11001": 1}, "gold_copper": 15, "fee": 0.2, "xp": 5}},
       ]},
       "visible": "..."}


def player(gold=0, inv=None):
    return {"gold_copper": gold, "inventory": inv or {}}


def test_options_filtered_by_gold():
    ids = [o["id"] for o in dialogues.available_options(NPC, player(gold=10), {})]
    assert ids == []  # ни найма (мало денег), ни сдачи (нет контракта)


def test_options_require_flags_and_items():
    ids = [o["id"] for o in dialogues.available_options(NPC, player(gold=200), {})]
    assert ids == ["hire"]
    ids = [o["id"] for o in dialogues.available_options(
        NPC, player(gold=200, inv={"11001": 1}), {"contract_rats": True})]
    assert ids == ["hire", "turnin"]


def test_hired_npc_hides_hire_option():
    ids = [o["id"] for o in dialogues.available_options(
        NPC, player(gold=500, inv={"11001": 1}), {"contract_rats": True, "kayla_hired": True})]
    assert ids == ["turnin"]


def test_apply_choice_hire_without_mutation():
    p = player(gold=200)
    res = dialogues.apply_choice(NPC, "hire", p, {})
    assert res["ok"] is True
    changes = res["changes"]
    assert changes["gold_copper"] == -105
    assert changes["set_flags"] == {"kayla_hired": True}
    assert changes["add_items"] == {"12001": 2}
    assert p["gold_copper"] == 200  # игрок не изменён — изменения применяет main


def test_apply_choice_deducts_guild_fee():
    res = dialogues.apply_choice(
        NPC, "turnin", player(gold=0, inv={"11001": 1}), {"contract_rats": True})
    assert res["ok"] is True
    assert res["changes"]["gold_copper"] == 12
    assert res["changes"]["fee_paid"] == 3


def test_apply_choice_unknown_option():
    assert dialogues.apply_choice(NPC, "nope", player(), {})["ok"] is False


def test_apply_choice_fails_when_requirements_broken():
    # контракта нет — сдача недоступна
    assert dialogues.apply_choice(
        NPC, "turnin", player(gold=0, inv={"11001": 1}), {})["ok"] is False
