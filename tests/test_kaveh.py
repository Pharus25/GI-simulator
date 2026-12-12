"""卡维：显式动作规则、草原核迸发与按帧战斗验收测试。"""
import pytest
from enka.enums.gi import Element

from gi_simulator import (
    ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait, apply_action_result,
    calculate_action, load_character, simulate_battle,
)
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.buffs import Buff
from gi_simulator.models.health import HealthState
from gi_simulator.skills.kaveh import CHARACTER_ID, KavehState, cast_burst, cast_light, expire_kaveh

A1_HEAL = "营造者的担当 · 治疗"
LIGHT = "天园的理想 · 天园之光"


def member(key, cons=0, buffs=()):
    return PartyMember(character=load_character(key, level=90, ascension=6), constellation=cons, buffs=list(buffs))


def battle(party, steps, **kwargs):
    return simulate_battle(BattleRequest(
        party=party, rotations=[Rotation(steps=steps)], log_mode="full", seed=1,
        equipment_states={"kaveh": {"energy": 80}}, **kwargs))


def cast(action, count=1):
    return [ActionCommand(action=action)] * count


def cores(result, operation):
    return [log.frame for log in result.logs if log.details.get("construct") == "dendro_core"
            and log.details["operation"] == operation]


def test_registration_and_upstream_data():
    registration = character_registration("kaveh")
    assert registration.energy_max == 80
    resolve(registration.validate_data)(None)


def test_explicit_burst_infusion_a4_stacks_and_expiry():
    request = ActionRequest(party=[member("kaveh", buffs=[Buff(name="测试草伤", elemental_damage_bonus={Element.DENDRO: 10})])],
                            caster_index=0, active_index=0, action=cast_burst())
    request = apply_action_result(request, calculate_action(request))

    def normal(current):
        current = current.model_copy(update={"action": SkillAction(character_key="kaveh", character_id=CHARACTER_ID,
                                                                   key="normal_attack_1")})
        result = calculate_action(current)
        return apply_action_result(current, result), {usage.name for usage in result.damages[0].buff_usages}

    for _ in range(5):
        request, usages = normal(request)
        assert "测试草伤" in usages
    state = request.character_states[CHARACTER_ID]
    assert state.burst_active and state.mastery_stacks == 4
    assert KavehState.model_validate_json(state.model_dump_json()) == state
    _, usages = normal(expire_kaveh(request))
    assert "测试草伤" not in usages


def test_explicit_light_requires_c6():
    request = ActionRequest(party=[member("kaveh", 5)], caster_index=0, active_index=0, action=cast_light())
    with pytest.raises(ValueError):
        calculate_action(request)
    result = calculate_action(request.model_copy(update={"party": [member("kaveh", 6)]}))
    assert result.damages[0].breakdown.skill_multiplier == pytest.approx(0.618)


def bloom_party(cons=0):
    return [member("kaveh", cons), member("nahida"), member("xingqiu", 6)]


BLOOM_STEPS = [Swap(actor="nahida"), ActionCommand(action="skill"), Swap(actor="xingqiu"), ActionCommand(action="skill"),
               Swap(actor="kaveh")]


def test_battle_skill_ruptures_cores_and_a1_heals():
    """战技命中后 3 帧令草原核迸发：下一帧消失，再过 1 帧造成伤害；卡维在场时被波及而恢复生命值。"""
    result = battle(bloom_party(), BLOOM_STEPS + [Wait(frames=10), ActionCommand(action="skill"), Wait(frames=30)],
                    health_states={"kaveh": HealthState(current=5000, maximum=15000)})
    assert result.completed
    start = next(log.frame for log in result.logs if log.kind == "action_start" and log.actor == CHARACTER_ID
                 and log.details["action"] == "skill")
    ruptured = cores(result, "rupture")
    assert ruptured and set(ruptured) == {start + 35 + 3 + 1}
    blooms = [log.frame for log in result.logs if log.kind == "damage" and log.details["skill"] == "bloom"]
    assert start + 35 + 3 + 2 in blooms
    heals = [log.frame for log in result.logs if log.kind == "healing" and log.actor == CHARACTER_ID]
    assert heals == [start + 35 + 3 + 2]  # 同帧多个草原核只触发一次


def test_battle_burst_bonus_and_c4_apply_to_core_damage():
    """爆发增伤作用于全队触发的草原核，四命只作用于卡维触发的草原核。"""
    steps = [Swap(actor="xingqiu"), ActionCommand(action="skill"), Swap(actor="kaveh")] + cast("burst")
    steps += cast("normal", 8) + cast("skill") + [Wait(frames=60), Swap(actor="nahida"), ActionCommand(action="skill"),
                                                  Wait(frames=400)]

    def blooms(cons):
        result = battle(bloom_party(cons), steps)
        return [(log.actor, {usage["name"] for usage in log.details["buff_usages"]}) for log in result.logs
                if log.kind == "damage" and log.details["skill"] == "bloom"]

    c4 = blooms(4)
    assert {owner == CHARACTER_ID for owner, _ in c4} == {True, False}
    assert all(("百柱的酣宴" in names) == (owner == CHARACTER_ID) for owner, names in c4)
    assert "繁绘隅穹" in c4[0][1] and "繁绘隅穹" not in c4[-1][1]  # 退场后解除
    assert all("百柱的酣宴" not in names for _, names in blooms(3))


def test_battle_burst_state_ends_on_swap():
    party = [member("kaveh"), member("nahida")]
    elements = {}
    for swap in (False, True):
        steps = cast("burst") + cast("normal", 2) + ([Swap(actor="nahida"), Wait(frames=70), Swap(actor="kaveh")] if swap
                                                     else [Wait(frames=70)]) + cast("normal") + [Wait(frames=40)]
        result = battle(party, steps)
        elements[swap] = [log.details["element"] for log in result.logs if log.kind == "damage"
                          and log.details["skill"].startswith("旋规设矩")]
    assert elements[False] == ["dendro"] * 3
    assert elements[True][:2] == ["dendro"] * 2 and elements[True][2] != "dendro"


def test_battle_c2_attack_speed_only_during_burst():
    def gap(cons, burst):
        result = battle([member("kaveh", cons)], (cast("burst") if burst else []) + cast("normal", 2))
        starts = [log.frame for log in result.logs if log.kind == "action_start" and "normal" in log.details["action"]]
        return starts[1] - starts[0]

    assert gap(2, False) == gap(1, True) == 35
    assert gap(2, True) == 31  # 35 / 1.15，向上取整


def test_battle_c6_light_interval():
    """天园之光在命中后 18 帧造成伤害，3 秒至多一次，且不属于普攻伤害。"""
    result = battle([member("kaveh", 6)], cast("burst") + cast("normal", 12) + [Wait(frames=60)])
    lights = [log.frame for log in result.logs if log.kind == "damage" and log.details["skill"] == LIGHT]
    first = next(log.frame for log in result.logs if log.kind == "damage" and log.details["skill"] == "旋规设矩 · 一段伤害")
    assert lights[0] == first + 18
    assert len(lights) >= 2 and all(b - a >= 181 for a, b in zip(lights, lights[1:]))
    stacks = [log for log in result.logs if log.kind == "mechanism"
              and log.details["trace"].get("mechanism_id") == "character:kaveh.a4"]
    assert len(stacks) == 4
