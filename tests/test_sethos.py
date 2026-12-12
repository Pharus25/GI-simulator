"""赛索斯：显式动作规则、突破一蓄力缩短与按帧战斗验收测试。"""
import pytest

from gi_simulator import (
    ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait, apply_action_result,
    calculate_action, load_character, simulate_battle,
)
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.actions import SkillAction
from gi_simulator.skills.sethos import CHARACTER_ID, SethosState, cast_aimed, cast_burst, expire_sethos

SHADOW = "王家苇箭术 · 贯影箭伤害"


def member(key, cons=0, ascension=6):
    return PartyMember(character=load_character(key, level=90, ascension=ascension), constellation=cons)


def request(action, cons=0, ascension=6, **kwargs):
    return ActionRequest(party=[member("sethos", cons, ascension)], caster_index=0, active_index=0, action=action, **kwargs)


def battle(steps, party=None, energy=60, **kwargs):
    return simulate_battle(BattleRequest(
        party=party or [member("sethos"), member("nahida")], rotations=[Rotation(steps=steps)], log_mode="full", seed=1,
        equipment_states={"sethos": {"energy": energy}}, **kwargs))


def cast(action, count=1):
    return [ActionCommand(action=action)] * count


def hits(result, name=None):
    return [log for log in result.logs if log.kind == "damage" and log.actor == CHARACTER_ID
            and (name is None or log.details["skill"] == name)]


def energy_logs(result, reason):
    return [(log.frame, log.details["after"] - log.details["before"]) for log in result.logs
            if log.kind == "energy" and log.actor == CHARACTER_ID and log.details["reason"] == reason]


def test_registration_and_upstream_data():
    registration = character_registration("sethos")
    assert registration.energy_max == 60
    resolve(registration.validate_data)(None)


def test_explicit_hot_sand_removed_after_four_hits_and_restored():
    current, flats = request(cast_aimed()), []
    for _ in range(5):
        result = calculate_action(current)
        flats.append({usage.name for usage in result.damages[0].buff_usages})
        current = apply_action_result(current, result)
    assert ["热砂炫影" in names for names in flats] == [True] * 4 + [False]
    state = current.character_states[CHARACTER_ID]
    assert SethosState.model_validate_json(state.model_dump_json()) == state
    restored = calculate_action(expire_sethos(current, "a4_ready"))
    assert "热砂炫影" in {usage.name for usage in restored.damages[0].buff_usages}


def test_explicit_dusk_bolt_and_no_aiming_in_burst():
    normal = SkillAction(character_key="sethos", character_id=CHARACTER_ID, key="normal_attack_1")
    plain = calculate_action(request(normal))
    started = request(cast_burst())
    started = apply_action_result(started, calculate_action(started))
    dusk = calculate_action(started.model_copy(update={"action": normal}))
    assert dusk.damages[0].expected > 2 * plain.damages[0].expected
    with pytest.raises(ValueError, match="无法进行瞄准射击"):
        calculate_action(started.model_copy(update={"action": cast_aimed()}))


def test_explicit_c6_refund_requires_energy():
    for energy, expected in ((15, 15), (0, 0)):
        result = calculate_action(request(cast_aimed(), 6, equipment_states={CHARACTER_ID: EquipmentState(energy=energy)}))
        events = {event.kind: event.amount for event in result.energy_events}
        assert events.get("direct_energy", 0) == events.get("energy_drain", 0) == expected


@pytest.mark.parametrize("action, full, energy, frames, spent", [
    ("charged_attack", 368, 0, 0, 0), ("charged_attack", 368, 10, 170, 10), ("charged_attack", 368, 60, 341, 20),
    ("charged_attack_1", 74, 60, 58, 10), ("aimed_shot", 16, 60, 0, 0),
])
def test_battle_a1_shortens_aiming(action, full, energy, frames, spent):
    """每点能量缩短 0.285 秒，最多计入 20 点，出手帧不早于第 16 帧；出手时消耗能量。"""
    result = battle(cast(action) + [Wait(frames=60)], energy=energy)
    assert [log.frame for log in hits(result)] == [full - frames + 10]
    assert energy_logs(result, "黑鸢的密喻") == ([(full - frames, -spent)] if spent else [])


def test_battle_skill_refund_once_per_cast_including_hyperbloom():
    quicken = battle([Swap(actor="nahida"), ActionCommand(action="skill"), Swap(actor="sethos")] + cast("skill")
                     + [Wait(frames=60)], energy=0)
    assert [amount for _, amount in energy_logs(quicken, "古仪·鸣砂掣雷")] == [12]
    party = [member("sethos"), member("nahida"), member("xingqiu")]
    bloom = [Swap(actor="nahida"), ActionCommand(action="skill"), Swap(actor="xingqiu"), ActionCommand(action="skill"),
             Swap(actor="sethos"), Wait(frames=30)]
    result = battle(bloom + cast("skill") + [Wait(frames=60)], party, energy=0)
    assert any(log.details.get("reaction") == "hyperbloom" for log in result.logs if log.kind == "reaction")
    assert [amount for _, amount in energy_logs(result, "古仪·鸣砂掣雷")] == [12]
    alone = battle(cast("skill") + [Wait(frames=60)], energy=0)
    assert not energy_logs(alone, "古仪·鸣砂掣雷")


def test_battle_burst_converts_normals_until_swap_or_expiry():
    def kinds(result):
        return [log.details["element"] for log in hits(result) if log.details["skill"].startswith("王家苇箭术")]

    result = battle(cast("burst") + cast("normal", 2) + [Swap(actor="nahida"), Wait(frames=70), Swap(actor="sethos")]
                    + cast("normal") + [Wait(frames=30)])
    assert kinds(result)[:3] == ["electro"] * 3 and kinds(result)[3] != "electro"
    # 寂想瞑影持续到第 480 帧（含），按箭矢出手帧（第 10 帧）判断。
    for wait, electro in ((420, True), (421, False)):
        result = battle(cast("burst") + [Wait(frames=wait)] + cast("normal") + [Wait(frames=30)])
        assert (kinds(result) == ["electro"]) is electro


def test_battle_c6_refund_interval():
    result = battle(cast("charged_attack", 3) + [Wait(frames=60)], [member("sethos", 6), member("nahida")])
    assert [amount for _, amount in energy_logs(result, "巡日塔门书")] == [20]


def test_battle_c2_applies_to_the_shot_that_consumes_energy():
    """贯影箭出手时先消耗能量获得二命层数、再锁定面板；同一条件不叠层。"""
    def shots(cons):
        result = battle(cast("charged_attack", 2) + [Wait(frames=60)], [member("sethos", cons), member("nahida")])
        return [log.details["expected"] for log in hits(result, SHADOW)]

    (base, _), boosted = shots(1), shots(2)
    assert boosted == pytest.approx([base * 1.15] * 2)
