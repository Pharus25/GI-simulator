"""坎蒂丝：显式动作规则与按帧战斗验收测试。"""
import pytest
from enka.enums.gi import Element

from gi_simulator import (
    ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait, apply_action_result,
    calculate_action, load_character, simulate_battle,
)
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.buffs import Buff
from gi_simulator.skills.candace import CHARACTER_ID, DEFINITION, cast_burst, cast_overflow, cast_skill, expire_candace

WAVE = "圣仪·灰鸰衒潮 · 水波冲击伤害"
OVERFLOW = "衍溢的汐潮 · 衍潮冲击"


def member(key, cons=0, buffs=()):
    return PartyMember(character=load_character(key, level=90, ascension=6), constellation=cons, buffs=list(buffs))


def battle(party, steps, energy=("candace",), **kwargs):
    return simulate_battle(BattleRequest(
        party=party, rotations=[Rotation(steps=steps)], log_mode="full", seed=1,
        equipment_states={key: {"energy": 60} for key in energy}, **kwargs))


def act(key, **params):
    return ActionCommand(action=SkillAction(character_key="candace", character_id=CHARACTER_ID, key=key, params=params))


def damages(result, skill=None, actor=None):
    return [log for log in result.logs if log.kind == "damage" and (skill is None or log.details["skill"] == skill)
            and (actor is None or log.actor == actor)]


def test_registration_and_upstream_data():
    registration = character_registration("candace")
    assert registration.energy_max == 60
    resolve(registration.validate_data)(None)


def test_explicit_c2_hp_and_perfect():
    request = ActionRequest(party=[member("candace", 2)], caster_index=0, active_index=0, action=cast_skill(hold=True))
    result = calculate_action(request)
    assert len(result.damages) == 1
    # 二命：命中后生命值上限 +20%，影响下一次战技
    follow = calculate_action(apply_action_result(request, result))
    assert any(usage.name == "贯月的耀锋" for usage in follow.damages[0].buff_usages)
    assert len(calculate_action(request.model_copy(update={"action": cast_skill(hold=True, perfect=True)})).damages) == 1
    with pytest.raises(ValueError):
        cast_skill(perfect=True)


def test_explicit_crown_infuses_melee_active_character_only():
    """赤冕祝祷：近战角色普攻附水并增伤；法器角色不附魔但元素普攻同样增伤。"""
    hydro = Buff(name="测试水伤", elemental_damage_bonus={Element.HYDRO: 10})
    party = [member("candace"), member("xiangling", buffs=[hydro]), member("sucrose", buffs=[hydro])]
    burst = ActionRequest(party=party, caster_index=0, active_index=0, action=cast_burst())
    after = apply_action_result(burst, calculate_action(burst))

    def normal(key, index, request):
        identity = request.party[index].character.id
        damage = calculate_action(request.model_copy(update={
            "caster_index": index, "active_index": index,
            "action": SkillAction(character_key=key, character_id=identity, key="normal_attack_1")})).damages[0]
        return {usage.name for usage in damage.buff_usages}

    bonuses = {"赤冕祝祷", "漫沙陨穹"}
    assert bonuses | {"测试水伤"} <= normal("xiangling", 1, after)
    catalyst = normal("sucrose", 2, after)
    assert bonuses <= catalyst and "测试水伤" not in catalyst
    assert not (bonuses | {"测试水伤"}) & normal("xiangling", 1, expire_candace(after))


def test_explicit_overflow_requires_c6():
    for cons in (5, 6):
        request = ActionRequest(party=[member("candace", cons)], caster_index=0, active_index=0, action=cast_overflow())
        if cons < 6:
            with pytest.raises(ValueError):
                calculate_action(request)
        else:
            assert len(calculate_action(request).damages) == 1


def test_battle_skill_hits_and_cooldowns():
    """点按 / 长按第 16 / 91 帧命中；突破一受击提前 55 帧；4 命长按冷却缩短为 6 秒。"""
    for step, hit, cons, ready in ((act("skill"), 16, 0, 14 + 360), (act("skill_hold"), 91, 0, 89 + 540),
                                   (act("skill_hold", perfect=1), 36, 0, 34 + 540), (act("skill_hold"), 91, 4, 89 + 360)):
        result = battle([member("candace", cons)], [step, Wait(frames=60)])
        assert result.completed and damages(result)[0].frame == hit
        assert [log.details["ready_frame"] for log in result.logs if log.kind == "cooldown"] == [ready]
        # 护盾只保护坎蒂丝，到挥出攻击为止；点按没有护盾
        shields = [log.details for log in result.logs if log.kind == "shield"]
        assert [(shield["protects"], shield["expires"]) for shield in shields] == ([] if hit == 16 else [("target", hit)])


def test_battle_waves_at_most_three_per_burst_and_infusion_follows_active():
    party = [member("candace"), member("xiangling")]
    steps = [ActionCommand(action="burst")]
    for _ in range(3):
        steps += [Swap(actor="xiangling"), ActionCommand(action="normal"), Wait(frames=60),
                  Swap(actor="candace"), ActionCommand(action="normal"), Wait(frames=60)]
    result = battle(party, steps)
    assert result.completed
    swaps = [log.frame for log in result.logs if log.kind == "swap" or log.kind == "party_switch"]
    waves = [log.frame for log in damages(result, WAVE)]
    assert len(waves) == 3
    if swaps:
        assert waves == [frame + 1 for frame in swaps[:3]]
    normals = [log for log in damages(result) if log.details["skill"] != WAVE and log.frame > 60]
    assert normals and all(log.details["element"] == "hydro" for log in normals if log.frame < 33 + 540)


def test_battle_crown_duration_c1_and_expiry():
    """赤冕祝祷从第 33 帧起持续 9 秒，1 命 12 秒；结束后普攻回到物理。"""
    for cons, duration in ((0, 540), (1, 720)):
        result = battle([member("candace", cons)], [ActionCommand(action="burst")] + [ActionCommand(action="normal")] * 45)
        hits = [log for log in damages(result) if log.frame > 60]
        buffed = [log.frame for log in hits if log.details["element"] == "hydro"]
        plain = [log.frame for log in hits if log.details["element"] != "hydro"]
        # 最后一次附魔刷新在祝祷结束前，残留至多 60 帧
        assert 33 + duration - 60 < max(buffed) < min(plain) <= 33 + duration + 120


def test_battle_c6_overflow_only_from_other_active_members():
    steps = [ActionCommand(action="burst"), ActionCommand(action="normal"), ActionCommand(action="normal"),
             Swap(actor="xiangling")] + [ActionCommand(action="normal")] * 10 + [Wait(frames=30)]
    party = [member("candace", 6), member("xiangling")]
    result = battle(party, steps)
    overflow = [log.frame for log in result.logs if log.kind == "damage" and log.details["skill"].startswith(OVERFLOW)]
    first = min(log.frame for log in damages(result, actor=party[1].character.id))
    assert overflow and overflow[0] == first + 1
    assert all(b - a >= 139 for a, b in zip(overflow, overflow[1:])) and len(overflow) >= 2
    none = battle([member("candace", 5), member("xiangling")], steps)
    assert not [log for log in none.logs if log.kind == "damage" and log.details["skill"].startswith(OVERFLOW)]


def test_battle_damage_uses_cast_hp():
    """战技基础伤害用出手时的生命值上限：二命加成不影响触发它的那一击，影响下一次。"""
    steps = [act("skill"), Wait(frames=400), act("skill"), Wait(frames=30)]
    c2 = damages(battle([member("candace", 2)], steps, damage_mode="expected"))
    c0 = damages(battle([member("candace", 0)], steps, damage_mode="expected"))
    assert c2[0].details["expected"] == pytest.approx(c0[0].details["expected"])
    assert c2[1].details["expected"] > c0[1].details["expected"] * 1.1
