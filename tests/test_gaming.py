"""嘉明（gaming）的数据校验、显式动作与按帧战斗测试。"""
import copy
import json
import math

import pytest

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    PartyMember,
    Rotation,
    SimulationRequest,
    Swap,
    Wait,
    apply_action_result,
    artifacts_from_stats,
    calculate_action,
    calculate_damage,
    load_character,
    load_weapon,
    simulate_battle,
)
from gi_simulator.data.paths import genshindb_directory
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.health import HealthState
from gi_simulator.skills.gaming import (
    CHARACTER_ID,
    DEFINITION,
    GamingState,
    cast_burst,
    cast_charmed_cloudstrider,
    cast_skill,
    charmed_cloudstrider,
    high_plunge,
    low_plunge,
    normal_attack_1,
    suanni_smash,
)
from gi_simulator.skills.gaming.actions import parse_man_chai_delay
from gi_simulator.skills.gaming.mechanics import build_effects
from gi_simulator.skills.gaming.validation import validate_data


def _gaming(
    cons: int = 0, ascension: int = 6, level: int = 90, weapon: str | None = None, sets: dict | None = None
) -> PartyMember:
    return PartyMember(
        character=load_character('gaming', level=level, ascension=ascension),
        constellation=cons,
        weapon=load_weapon(weapon) if weapon else None,
        artifacts=artifacts_from_stats(
            main_stats=dict(sands='attack_percent', goblet='pyro_damage_bonus', circlet='crit_damage'),
            substats={'crit_rate': 95.0},
            sets=sets or {},
        ),
    )


def test_registration_and_upstream_data():
    registration = character_registration('gaming')
    resolve(registration.validate_data)(None)


def test_data_validation_detects_changed_params(tmp_path):
    src = genshindb_directory()
    for rel in (
        'ChineseSimplified/talents/gaming.json',
        'ChineseSimplified/constellations/gaming.json',
        'stats/talents.json',
    ):
        dst = tmp_path / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text((src / rel).read_text(encoding='utf-8'), encoding='utf-8')

    talents_path = tmp_path / 'stats/talents.json'
    data = json.loads(talents_path.read_text(encoding='utf-8'))
    mutated = copy.deepcopy(data)
    mutated['gaming']['combat2']['param3'] = [12] * 15
    talents_path.write_text(json.dumps(mutated), encoding='utf-8')

    with pytest.raises(ValueError, match='skill_cooldown'):
        validate_data(tmp_path)


def test_single_hit_multipliers_and_damage_types():
    member = _gaming(cons=0, ascension=0, level=20)
    req = ActionRequest(party=[member], caster_index=0, active_index=0, action=cast_skill())
    stats = resolve_member_stats(req, 0)
    def_mult = (20 + 100) / ((20 + 100) + (110 + 100))

    # 普攻一段（10 级 165.7619%，物理）
    n1 = normal_attack_1(level=10)
    assert n1.damage_type == 'normal'
    assert n1.element.name == 'NONE'
    res_n1 = calculate_damage(
        SimulationRequest(character=member.character, artifacts=member.artifacts, weapon=member.weapon, skill=n1)
    )
    expected_n1 = stats['attack'] * 1.657619 * def_mult * 0.9 * (1 + stats['crit_rate'] * stats['crit_damage'])
    assert math.isclose(res_n1.expected, expected_n1, rel_tol=1e-6)

    # 踏云献瑞（10 级 414.72%，火元素下落攻击）
    cc = charmed_cloudstrider(level=10)
    assert cc.damage_type == 'plunge'
    assert cc.element.name == 'PYRO'
    res_cc = calculate_damage(
        SimulationRequest(character=member.character, artifacts=member.artifacts, weapon=member.weapon, skill=cc)
    )
    pyro_bonus = 0.466  # 五星满级火元素伤害加成空之杯
    expected_cc = (
        stats['attack']
        * 4.1472
        * (1 + pyro_bonus)
        * def_mult
        * 0.9
        * (1 + stats['crit_rate'] * stats['crit_damage'])
    )
    assert math.isclose(res_cc.expected, expected_cc, rel_tol=1e-6)

    # 猊兽·文仔砸击（10 级 666.72%，火元素爆发）
    q = suanni_smash(level=10)
    assert q.damage_type == 'burst'
    assert q.element.name == 'PYRO'
    res_q = calculate_damage(
        SimulationRequest(character=member.character, artifacts=member.artifacts, weapon=member.weapon, skill=q)
    )
    expected_q = (
        stats['attack']
        * 6.6672
        * (1 + pyro_bonus)
        * def_mult
        * 0.9
        * (1 + stats['crit_rate'] * stats['crit_damage'])
    )
    assert math.isclose(res_q.expected, expected_q, rel_tol=1e-6)


def test_skill_plunge_conversion_drain_and_a4_threshold():
    member = _gaming(cons=0, ascension=6)
    req = ActionRequest(
        party=[member],
        caster_index=0,
        active_index=0,
        action=cast_skill(),
        health_states={CHARACTER_ID: HealthState(current=10000.0, maximum=10000.0)},
    )
    # 施放战技进入升空状态
    res_e = calculate_action(req)
    assert res_e.damages == []
    req = apply_action_result(req, res_e)
    assert req.character_states[CHARACTER_ID].skill_airborne is True

    # 紧接下落攻击转化为踏云献瑞，触发突破四高血量 +20% 增伤，并消耗 15% 最大生命值
    res_p = calculate_action(req.model_copy(update={'action': DEFINITION.action('high_plunge', 10, 'base')}))
    req = apply_action_result(req, res_p)
    assert req.character_states[CHARACTER_ID].skill_airborne is False
    max_hp = req.health_states[CHARACTER_ID].maximum
    assert math.isclose(req.health_states[CHARACTER_ID].current, max_hp * 0.85, rel_tol=1e-6)

    # 对比低于 50% 生命值时：不再获得突破四 20% 增伤，转为 +20% 受治疗加成
    low_req = ActionRequest(
        party=[member],
        caster_index=0,
        active_index=0,
        action=cast_charmed_cloudstrider(),
        health_states={CHARACTER_ID: HealthState(current=max_hp * 0.4, maximum=max_hp)},
    )
    res_low = calculate_action(low_req)
    low_stats = resolve_member_stats(low_req, 0)
    assert math.isclose(low_stats['incoming_healing_bonus'], 0.20, rel_tol=1e-6)
    assert res_p.damages[0].expected > res_low.damages[0].expected

    # 踏云献瑞扣血至多降至 10%
    floor_req = ActionRequest(
        party=[member],
        caster_index=0,
        active_index=0,
        action=cast_charmed_cloudstrider(),
        health_states={CHARACTER_ID: HealthState(current=max_hp * 0.18, maximum=max_hp)},
    )
    res_floor = calculate_action(floor_req)
    floor_after = apply_action_result(floor_req, res_floor)
    assert math.isclose(floor_after.health_states[CHARACTER_ID].current, max_hp * 0.10, rel_tol=1e-6)


def test_constellations_and_param_validation():
    # 参数校验
    assert parse_man_chai_delay(None, default=92) == 92
    assert parse_man_chai_delay({'man_chai_delay': 0}, default=100) == 100
    assert parse_man_chai_delay({'man_chai_delay': 80}, default=92) == 80
    with pytest.raises(ValueError, match='man_chai_delay'):
        parse_man_chai_delay({'man_chai_delay': -1}, default=92)
    with pytest.raises(ValueError, match='man_chai_delay'):
        parse_man_chai_delay({'man_chai_delay': True}, default=92)

    # 六命：C3 战技 +3 级、C5 爆发 +3 级、C6 踏云献瑞 +20% 暴击 / +40% 暴伤、C4 回能 2 点
    c6_member = _gaming(cons=6, ascension=6)
    req = ActionRequest(
        party=[c6_member],
        caster_index=0,
        active_index=0,
        action=cast_charmed_cloudstrider(),
        health_states={CHARACTER_ID: HealthState(current=10000.0, maximum=10000.0)},
    )
    res = calculate_action(req)
    assert res.damages[0].breakdown.effective_talent_level == 13
    assert any(e.kind == 'direct_energy' and e.amount == 2.0 for e in res.energy_events)

    # C0 对比：基础 10 级且无 C4 回能
    c0_member = _gaming(cons=0, ascension=6)
    req_c0 = ActionRequest(
        party=[c0_member],
        caster_index=0,
        active_index=0,
        action=cast_charmed_cloudstrider(),
        health_states={CHARACTER_ID: HealthState(current=10000.0, maximum=10000.0)},
    )
    res_c0 = calculate_action(req_c0)
    assert res_c0.damages[0].breakdown.effective_talent_level == 10
    assert not any(e.kind == 'direct_energy' for e in res_c0.energy_events)
    assert res.damages[0].expected > res_c0.damages[0].expected


def test_battle_man_chai_cooldown_reset_c2_and_switch_exit():
    member = _gaming(cons=6, ascension=6, weapon='wolfsgravestone')
    xianyun = PartyMember(character=load_character('xianyun', level=90, ascension=6), constellation=0)

    # 爆发后第 61 帧唤出文仔，90 帧后返回刷新战技冷却，并触发一命/二命溢出加攻
    battle = simulate_battle(
        BattleRequest(
            party=[member, xianyun],
            rotations=[
                Rotation(
                    steps=[
                        ActionCommand(actor='gaming', action='burst[man_chai_delay=90]'),
                        ActionCommand(actor='gaming', action='normal'),
                        ActionCommand(actor='gaming', action='normal'),
                        ActionCommand(actor='gaming', action='normal'),
                        ActionCommand(actor='gaming', action='skill'),
                        ActionCommand(actor='gaming', action='high_plunge[man_chai_delay=80]'),
                        Swap(actor='xianyun'),
                        Wait(frames=60),
                    ]
                )
            ],
        )
    )
    assert battle.error is None
    assert any(l.kind == 'cooldown' and l.details.get('reset') is True for l in battle.logs)
    assert any(l.kind == 'state_expire' and l.details.get('key') == 'gaming.burst' and l.details.get('reason') == 'switch' for l in battle.logs)
    # 确认二命「步踏梅花」与六命「百兽俱驯」出现在命中 Buff 中
    plunge_logs = [l for l in battle.logs if l.kind == 'damage' and '踏云献瑞' in l.details.get('skill', '')]
    assert len(plunge_logs) == 1
    buff_names = {b['name'] for b in plunge_logs[0].details.get('buff_usages', [])}
    assert {'步踏梅花', '祥烟瑞气', '百兽俱驯'}.issubset(buff_names)


def test_charmed_cloudstrider_rejects_plunge_collision():
    member = _gaming(cons=0, ascension=6)
    req = ActionRequest(
        party=[member],
        caster_index=0,
        active_index=0,
        action=DEFINITION.action('plunge_collision', 10, 'base'),
        character_states={CHARACTER_ID: GamingState(skill_airborne=True)},
    )
    with pytest.raises(ValueError, match='no plunge collision'):
        build_effects(req)
