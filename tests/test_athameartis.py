"""黑蚀：精炼参数、爆发暴伤、白昼之刃自身/队友攻击力（含魔导·秘仪）、后台触发、按帧周期刷新与到期。"""
import json
from pathlib import Path

import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, HitContext, PartyMember, Rotation, Swap,
                          Wait, apply_action_result, calculate_action, load_character, load_weapon, simulate_battle)
from gi_simulator.catalog.references import resolve_character_id
from gi_simulator.engine.member_stats import resolve_member_snapshot
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.equipment.weapons.athame_artis.mechanics import expire_athame_artis
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.skills.durin import actions as durin
from scripts.compare_gcsim import ours

ROOT = Path(__file__).parents[1]
DURIN = resolve_character_id('durin')
SUCROSE = resolve_character_id('sucrose')
XINGQIU = resolve_character_id('xingqiu')
SOURCE = 'weapon:athameartis'


def request(refinement=1, *, active=0, caster=0, teammate='xingqiu', hit=True):
    return ActionRequest(
        action=durin.cast_burst_white_dot(),
        active_index=active,
        caster_index=caster,
        hit_contexts=[HitContext(hit=hit, critical=True)],
        party=[
            PartyMember(character=load_character('durin'), weapon=load_weapon('athameartis', refinement=refinement)),
            PartyMember(character=load_character(teammate)),
        ],
    )


def step(r, action, *, caster=0, hit=True):
    r = r.model_copy(deep=True, update={
        'action': action,
        'caster_index': caster,
        'hit_contexts': [HitContext(hit=hit, critical=True)],
    })
    result = calculate_action(r)
    return apply_action_result(r, result), result


def blade_active(r):
    return r.equipment_states.get(DURIN, EquipmentState()).effect(SOURCE).active


def self_attack(r):
    buffs = resolve_member_snapshot(r, 0).buffs
    return sum(b.attack_percent for b in buffs if b.name == '黑蚀·白昼之刃')


def party_attack(r, index):
    buffs = resolve_member_snapshot(r, index).buffs
    return sum(b.attack_percent for b in buffs if b.name == '黑蚀·白昼之刃·队友')


def test_registration_and_mechanisms():
    registration = equipment_registration(SOURCE)
    assert registration.identity == 11518
    for refinement in range(1, 6):
        load_weapon('athameartis', refinement=refinement)
    for mechanism in resolve(registration.mechanisms_loader):
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement', range(1, 6))
def test_refinements_and_burst_crit_damage(refinement):
    burst_cd = (12 + 4 * refinement) / 100
    self_atk = (15 + 5 * refinement) / 100
    party_atk = (12 + 4 * refinement) / 100

    # 元素爆发暴击伤害只作用于元素爆发，且仅在本次命中生效
    base_cd = resolve_member_snapshot(request(refinement), 0).stats['crit_damage']
    r_skill, res_skill = step(request(refinement), durin.cast_skill_white())
    assert res_skill.damages[0].effective_crit_damage == pytest.approx(base_cd)
    assert not blade_active(r_skill)

    r_burst, res_burst = step(request(refinement), durin.cast_burst_white_dot())
    assert res_burst.damages[0].effective_crit_damage == pytest.approx(base_cd + burst_cd)
    assert blade_active(r_burst)
    assert self_attack(r_burst) == pytest.approx(self_atk)
    # 装备者在场时，不给自己施加队伍攻击力加成
    assert party_attack(r_burst, 0) == 0

    # 显式到期清除自身状态
    expired = expire_athame_artis(r_burst, 'durin')
    assert not blade_active(expired)
    assert self_attack(expired) == 0

    # 后台爆发命中（装备者在后台、队友在场）触发自身与队友加成
    r_off, _ = step(request(refinement, active=1), durin.cast_burst_white_dot())
    assert blade_active(r_off)
    assert self_attack(r_off) == pytest.approx(self_atk)
    assert party_attack(r_off, 1) == pytest.approx(party_atk)
    assert r_off.party[1].buffs[0].duration == 3


def test_non_triggers_and_secret_rite():
    # 普攻与未命中爆发不触发
    r_na, _ = step(request(active=1), durin.normal_attack_1())
    assert not blade_active(r_na) and party_attack(r_na, 1) == 0

    r_miss, _ = step(request(active=1), durin.cast_burst_white_dot(), hit=False)
    assert not blade_active(r_miss) and party_attack(r_miss, 1) == 0

    # 魔导·秘仪（杜林 + 砂糖，2 名魔女会成员）：白昼之刃效果 ×1.75
    r_rite, _ = step(request(refinement=1, active=1, teammate='sucrose'), durin.cast_burst_white_dot())
    assert self_attack(r_rite) == pytest.approx(0.20 * 1.75)
    assert party_attack(r_rite, 1) == pytest.approx(0.16 * 1.75)


def test_battle_periodic_refresh_and_expiry_no_rite():
    # 无魔导·秘仪：杜林 + 行秋
    out = simulate_battle(BattleRequest(
        party=[
            PartyMember(character=load_character('durin'), weapon=load_weapon('athameartis')),
            PartyMember(character=load_character('xingqiu')),
        ],
        rotations=[Rotation(steps=[
            ActionCommand(action='burst'),
            Wait(frames=30),
            Swap(actor='xingqiu'),
            Wait(frames=1600),
        ])],
        log_mode='full',
    ))
    assert out.completed, out.error

    state_events = [e for e in out.logs if e.kind == 'state' and e.details.get('key') == 'athameartis.blade']
    expiries = [e for e in out.logs if e.kind == 'state_expire' and e.details.get('key') == 'athameartis.blade']
    assert len(state_events) > 1 and len(expiries) == 1
    first_hit_frame = state_events[0].frame
    last_hit_frame = state_events[-1].frame
    # 自身加成在最后一次爆发命中后 180 帧到期
    assert expiries[0].frame == last_hit_frame + 180
    assert not out.final_state['equipment'][str(DURIN)]['effects'][SOURCE]['active']

    # 装备者在场时当帧不给自己队伍加成；切到行秋后，每个 60 帧周期点给行秋施加 3 秒（180 帧）队伍加成
    buff_logs = [e for e in out.logs if e.kind == 'buff' and e.details.get('effect') == 'athameartis.party_attack']
    assert all(e.frame > first_hit_frame for e in buff_logs)
    refreshes = [e for e in buff_logs if e.details.get('operation') == 'refresh']
    buff_expiries = [e for e in buff_logs if e.details.get('operation') == 'expire']
    assert refreshes and all((e.frame - first_hit_frame) % 60 == 0 for e in refreshes)
    assert all(e.details.get('duration') == 3 for e in refreshes)
    assert buff_expiries[-1].frame == refreshes[-1].frame + 180


def test_battle_durin_team_with_secret_rite_and_swap_persistence(tmp_path):
    # 使用 examples/gcsim/durin_team.json（杜林 + 砂糖，有魔导·秘仪），把杜林武器换为黑蚀
    spec = json.loads((ROOT / 'examples/gcsim/durin_team.json').read_text())
    spec['party'][0]['weapon'] = ['athameartis', 1]
    out = ours(spec, tmp_path)
    assert out.completed, out.error

    # 有魔导·秘仪时：队伍加成为 16% * 1.75 = 28%，按帧战斗持续 120 帧（2 秒）
    buff_logs = [e for e in out.logs if e.kind == 'buff' and e.details.get('effect') == 'athameartis.party_attack']
    refreshes = [e for e in buff_logs if e.details.get('operation') == 'refresh']
    assert refreshes
    assert all(e.details.get('duration') == 2 for e in refreshes)

    # 砂糖吃到白昼之刃·队友 28% 攻击力加成，杜林自己吃到白昼之刃 35% 攻击力加成
    sucrose_party_atk = [
        u['values']['attack_percent']
        for e in out.logs
        if e.kind == 'damage' and e.actor == SUCROSE
        for u in e.details.get('buff_usages', [])
        if u['name'] == '黑蚀·白昼之刃·队友'
    ]
    assert sucrose_party_atk and all(v == pytest.approx(0.16 * 1.75) for v in sucrose_party_atk)

    durin_self_atk = [
        u['values']['attack_percent']
        for e in out.logs
        if e.kind == 'damage' and e.actor == DURIN
        for u in e.details.get('buff_usages', [])
        if u['name'] == '黑蚀·白昼之刃'
    ]
    assert durin_self_atk and all(v == pytest.approx(0.20 * 1.75) for v in durin_self_atk)

    # 杜林自身伤害不享受「黑蚀·白昼之刃·队友」
    durin_party_atk = [
        u
        for e in out.logs
        if e.kind == 'damage' and e.actor == DURIN
        for u in e.details.get('buff_usages', [])
        if u['name'] == '黑蚀·白昼之刃·队友'
    ]
    assert durin_party_atk == []
