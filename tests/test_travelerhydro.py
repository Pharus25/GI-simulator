"""旅行者（水）机制验收测试：数据校验、显式动作、按帧时序、空/荧差异、源水之滴、护盾与全命座。"""
import pytest

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    PartyMember,
    Rotation,
    Wait,
    artifacts_from_stats,
    calculate_action,
    load_character,
    simulate_battle,
)
from gi_simulator.engine.health import initialize_health
from gi_simulator.engine.stats import resolve_stats
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.models.health import HealthState
from gi_simulator.skills.traveler_hydro.actions import (
    cast_burst,
    cast_skill,
    cast_skill_hold,
    charged_attack_hit_2,
)
from gi_simulator.skills.traveler_hydro.definition import (
    A4_BONUS_CAP,
    A4_DRAIN_BONUS_RATIO,
    C4_SHIELD_KEY,
    CHARACTER_ID,
    DEFINITION,
)
from gi_simulator.skills.traveler_hydro.models import TravelerHydroState
from gi_simulator.skills.traveler_hydro.validation import validate_data


def _traveler(*, ascension=6, constellation=0):
    level = 20 if ascension == 0 else 70 if ascension == 4 else 90
    return load_character('travelerhydro', level=level, ascension=ascension)


def _member(*, ascension=6, constellation=0, variant='lumine', artifacts=None):
    return PartyMember(
        character=_traveler(ascension=ascension),
        constellation=constellation,
        variant=variant,
        artifacts=artifacts,
    )


def test_validate_data_and_parameters():
    validate_data(None)
    assert DEFINITION.named_parameter('suffusion_hp_cost', 10) == pytest.approx(0.04)
    assert DEFINITION.named_parameter('suffusion_bonus_hp', 10) == pytest.approx(0.01152)
    assert DEFINITION.named_parameter('thorn_interval', 10) == pytest.approx(9.0)
    assert DEFINITION.named_parameter('burst_energy', 10) == pytest.approx(80.0)


def test_request_immutability_and_aether_charged_multiplier():
    lumine_hit2 = charged_attack_hit_2(level=10, variant='lumine')
    aether_hit2 = charged_attack_hit_2(level=10, variant='aether')
    assert lumine_hit2.multiplier == pytest.approx(1.428)
    assert aether_hit2.multiplier == pytest.approx(1.428 * (0.6072 / 0.7224))

    req = initialize_health(ActionRequest(party=[_member(constellation=4)], action=cast_skill_hold(hold_ticks=5)))
    snapshot = req.model_copy(deep=True)
    res = calculate_action(req)
    assert req == snapshot
    # 5 枚露滴 + 1 喷发激流 + 1 灵息之刺
    assert len(res.damages) == 7
    assert any(t.mechanism_id == 'character:travelerhydro.c4' and t.status == 'triggered' for t in res.trace)


def test_explicit_suffusion_a4_and_burst_constellations():
    # 显式长按 5 枚露滴（第 0、4 枚触发充盈，共扣 2 * 4% HP），A4 加到本次喷发激流
    req_low = initialize_health(ActionRequest(party=[_member(ascension=4)], action=cast_skill_hold(hold_ticks=5)),
                                ratios={CHARACTER_ID: 0.49})
    res_low = calculate_action(req_low)
    assert res_low.character_states[CHARACTER_ID].a4_bonus == 0.0

    req_high = initialize_health(ActionRequest(party=[_member(ascension=4)], action=cast_skill_hold(hold_ticks=5)))
    stats = resolve_stats(req_high.party[0].character, {})
    expected_drain_each = stats['hp'] * 0.04
    expected_a4 = min(A4_BONUS_CAP, 2 * expected_drain_each * A4_DRAIN_BONUS_RATIO)
    res_high = calculate_action(req_high)
    # 第 0 枚与第 4 枚露滴比第 1 枚露滴多出 suffusion_bonus_hp * max_hp
    assert res_high.damages[0].expected > res_high.damages[1].expected
    assert res_high.damages[4].expected > res_high.damages[1].expected
    # 喷发激流（index 5）享受本次 A4 增伤，且结束后 a4_bonus 已清零
    assert res_high.damages[5].expected > res_low.damages[5].expected
    assert expected_a4 > 0
    assert res_high.character_states[CHARACTER_ID].a4_bonus == 0.0

    # 爆发：0 命 8 段，2 命 14 段
    res_b0 = calculate_action(ActionRequest(party=[_member(constellation=0)], action=cast_burst()))
    res_b2 = calculate_action(ActionRequest(party=[_member(constellation=2)], action=cast_burst()))
    assert len(res_b0.damages) == 8
    assert len(res_b2.damages) == 14


def test_battle_skill_hold_0_ticks_and_dewdrop_icd_and_snapshot():
    # hold_ticks=0 为短按长按、无露滴，仅释放喷发激流（第 13 帧）与灵息之刺（第 57 帧）
    res0 = simulate_battle(BattleRequest(
        party=[_member()],
        damage_mode='expected',
        rotations=[Rotation(name='h0', steps=[
            ActionCommand(actor=CHARACTER_ID, action='skill_hold[hold_ticks=0]'),
            Wait(frames=30),
        ])],
    ))
    hits0 = [(e.frame, e.details['skill']) for e in res0.logs if e.kind == 'damage']
    assert hits0 == [(13, '水纹剑 · 喷发激流伤害'), (57, '水纹剑 · 灵息之刺伤害')]

        # 默认 22 跳、travel=6：第 54+6=60 帧快照，61 帧起每 15 帧命中，ICD 90 帧 1,0×7（第 0, 8, 16 枚附着）
    res22 = simulate_battle(BattleRequest(
        party=[_member()],
        damage_mode='expected',
        log_mode='full',
        rotations=[Rotation(name='h22', steps=[
            ActionCommand(actor=CHARACTER_ID, action='skill_hold'),
            Wait(frames=30),
        ])],
    ))
    dewdrops = [e for e in res22.logs if e.kind == 'damage' and e.details.get('skill') == '水纹剑 · 露滴伤害']
    assert len(dewdrops) == 22
    assert [d.frame for d in dewdrops[:3]] == [61, 76, 91]
    assert [d.details['cast_frame'] for d in dewdrops[:3]] == [60, 75, 90]
    # 灵息之刺为 0 单位，第 103 + 15*21 = 418 帧命中
    thorns = [e for e in res22.logs if e.kind == 'damage' and e.details.get('skill') == '水纹剑 · 灵息之刺伤害']
    assert len(thorns) == 1 and thorns[0].frame == 418


def test_thorn_9s_icd_boundary():
    # 冷却 10 秒，但用 wait 模拟；或用祭礼剑重置冷却测试 9 秒（540 帧）边界：
    # 首次点按在第 0 帧触发 9 秒限频（541 帧重置），第 540 帧前再次点按不触发灵息之刺，第 541 帧后触发
    # 使用祭礼剑（精5）重置冷却
    from gi_simulator import load_weapon
    member = PartyMember(character=_traveler(), weapon=load_weapon('sacrificialsword', refinement=5))
    # 首次点按在第 0 帧，540 帧再点按（540 帧仍在 540 帧门控内），不触发第二次灵息之刺
    res_in = simulate_battle(BattleRequest(
        party=[member],
        rotations=[Rotation(name='b1', steps=[
            ActionCommand(actor=CHARACTER_ID, action='skill'),
            Wait(frames=496),  # skill duration=44 -> 到 540 帧
            ActionCommand(actor=CHARACTER_ID, action='skill'),
            Wait(frames=40),
        ])],
    ))
    thorns_in = [e for e in res_in.logs if e.kind == 'damage' and e.details.get('skill') == '水纹剑 · 灵息之刺伤害']
    assert len(thorns_in) == 1

    # 等到第 541 帧再点按，触发第二次灵息之刺
    res_out = simulate_battle(BattleRequest(
        party=[member],
        rotations=[Rotation(name='b2', steps=[
            ActionCommand(actor=CHARACTER_ID, action='skill'),
            Wait(frames=497),  # 到 541 帧
            ActionCommand(actor=CHARACTER_ID, action='skill'),
            Wait(frames=40),
        ])],
    ))
    thorns_out = [e for e in res_out.logs if e.kind == 'damage' and e.details.get('skill') == '水纹剑 · 灵息之刺伤害']
    assert len(thorns_out) == 2


def test_suffusion_triggers_marechaussee_and_a4_cap():
    arts = artifacts_from_stats(
        main_stats={'sands': 'hp_percent', 'goblet': 'hydro_damage_bonus', 'circlet': 'crit_damage'},
        substats={},
        sets={'marechausseehunter': 4},
    )
    res = simulate_battle(BattleRequest(
        party=[_member(ascension=4, artifacts=arts)],
        damage_mode='expected',
        log_mode='full',
        rotations=[Rotation(name='mh', steps=[ActionCommand(actor=CHARACTER_ID, action='skill_hold')])],
    ))
    # 充盈扣血 6 次，逐影猎人满 3 层（+36% 暴击率）
    buff_names = {
        u['name']
        for e in res.logs if e.kind == 'damage'
        for u in e.details.get('buff_usages', [])
    }
    assert '逐影猎人·3层' in buff_names
    assert res.final_state['health'][str(CHARACTER_ID)]['current'] < res.final_state['health'][str(CHARACTER_ID)]['maximum']


def test_a1_droplets_shared_expiry_c1_energy_and_c6_heal():
    # A0 不生成源水之滴
    res_a0 = simulate_battle(BattleRequest(
        party=[_member(ascension=0, constellation=6)],
        rotations=[Rotation(name='a0', steps=[ActionCommand(actor=CHARACTER_ID, action='skill_hold[hold_ticks=5]')])],
    ))
    assert res_a0.final_state['characters'][str(CHARACTER_ID)]['droplets'] == 0

    # A1+C1+C6：长按 22 跳最多生成 4 枚，他人冲刺不拾取，旅行者自己冲刺拾取 2 枚（回 7% HP、2*2 能量、队友最低血量回 6%）
    amber = load_character('amber')
    res_c6 = simulate_battle(BattleRequest(
        party=[_member(ascension=6, constellation=6), PartyMember(character=amber)],
        health_states={CHARACTER_ID: HealthState(current=10000, maximum=10000),
                       amber.id: HealthState(current=3000, maximum=10000)},
        equipment_states={CHARACTER_ID: EquipmentState(energy=0.0)},
        rotations=[Rotation(name='c6', steps=[
            ActionCommand(actor=CHARACTER_ID, action='skill_hold'),
            ActionCommand(actor=CHARACTER_ID, action='dash[pickup_droplets=2]'),
        ])],
    ))
    # 剩余 2 枚源水之滴
    assert res_c6.final_state['characters'][str(CHARACTER_ID)]['droplets'] == 2
    # 安柏血量百分比最低（30%），吃到 2 次 6% 其生命上限的治疗（30% -> 42%）
    amber_h = res_c6.final_state['health'][str(amber.id)]
    assert amber_h['current'] / amber_h['maximum'] == pytest.approx(0.42)
    # 一命回能：2 枚 * 2 = 4 点能量（加上喷发激流产球）
    c1_energy = [e for e in res_c6.logs if e.kind == 'energy' and e.details.get('reason') == '微澜的湖水']
    assert len(c1_energy) == 2

    # 共用那维莱特的源水之滴 + 878 帧到期边界
    neuv = load_character('neuvillette')
    res_shared = simulate_battle(BattleRequest(
        party=[_member(ascension=6, constellation=1), PartyMember(character=neuv)],
        character_states={neuv.id: {'droplets': 2}},
        rotations=[Rotation(name='shared', steps=[ActionCommand(actor=CHARACTER_ID, action='dash[pickup_droplets=2]')])],
    ))
    assert res_shared.final_state['characters'][str(neuv.id)]['droplets'] == 0

    # 878 帧到期边界：第 61 帧生成第 1 枚，878 帧后（第 939 帧附近）到期归零
    res_exp = simulate_battle(BattleRequest(
        party=[_member(ascension=6)],
        rotations=[Rotation(name='exp', steps=[
            ActionCommand(actor=CHARACTER_ID, action='skill_hold[hold_ticks=1]'),
            Wait(frames=900),
        ])],
    ))
    assert res_exp.final_state['characters'][str(CHARACTER_ID)]['droplets'] == 0


def test_c4_shield_lifecycle_and_variant_burst():
    # 四命水纹护盾：施放生成，露滴每 2 秒（120 帧）补满，动作结束后 1 帧移除
    res_c4 = simulate_battle(BattleRequest(
        party=[_member(constellation=4)],
        rotations=[Rotation(name='c4', steps=[
            ActionCommand(actor=CHARACTER_ID, action='skill_hold'),
            Wait(frames=10),
        ])],
    ))
    shield_logs = [e for e in res_c4.logs if e.kind in ('shield', 'shield_end')]
    assert shield_logs[0].kind == 'shield' and shield_logs[0].frame == 0
    # 404 帧动画结束，405 帧移除（被 dash 取消时则在 dash 后 1 帧移除）
    end_logs = [e for e in shield_logs if e.kind == 'shield_end']
    assert len(end_logs) == 1 and end_logs[0].frame == 405

    # 空与荧爆发帧差异：空首段 34 帧、耗能 4 帧；荧首段 36 帧、耗能 6 帧
    res_lumine = simulate_battle(BattleRequest(
        party=[_member(variant='lumine')],
        rotations=[Rotation(name='bl', steps=[
            ActionCommand(actor=CHARACTER_ID, action='burst'),
            Wait(frames=200),
        ])],
    ))
    res_aether = simulate_battle(BattleRequest(
        party=[_member(variant='aether')],
        rotations=[Rotation(name='ba', steps=[
            ActionCommand(actor=CHARACTER_ID, action='burst'),
            Wait(frames=200),
        ])],
    ))
    lumine_hits = [e.frame for e in res_lumine.logs if e.kind == 'damage']
    aether_hits = [e.frame for e in res_aether.logs if e.kind == 'damage']
    assert lumine_hits[0] == 36 and aether_hits[0] == 34
    assert len(lumine_hits) == 8 and len(aether_hits) == 8
    lumine_spend = [e.frame for e in res_lumine.logs if e.kind == 'energy' and e.details.get('reason') == 'burst_cost']
    aether_spend = [e.frame for e in res_aether.logs if e.kind == 'energy' and e.details.get('reason') == 'burst_cost']
    assert lumine_spend == [6] and aether_spend == [4]


def test_burst_hits_parameter_limits_bubble_ticks():
    def ticks(action, cons):
        command = ActionCommand(actor='travelerhydro', action=action)
        out = simulate_battle(BattleRequest(
            party=[PartyMember(character=load_character('travelerhydro'), constellation=cons)],
            rotations=[Rotation(steps=[command, Wait(frames=500)])], log_mode='full'))
        assert out.completed, out.error
        return [e.frame for e in out.logs if e.kind == 'damage']
    assert ticks('burst[hits=3]', 0) == [36, 66, 96]
    assert len(ticks('burst', 0)) == 8 and len(ticks('burst[hits=20]', 2)) == 14
