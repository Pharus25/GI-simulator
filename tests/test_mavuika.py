"""玛薇卡：固定数据、诸火武装与夜魂加持、战意、燔天之时与死生之炉、突破与按帧战斗。"""
import json
import shutil
from pathlib import Path

import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, calculate_action, load_character, simulate_battle)
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.events import NightsoulBurstEvent, NightsoulConsumeEvent
from gi_simulator.skills import collect_character_buffs
from gi_simulator.skills.mavuika import actions as mv
from gi_simulator.skills.mavuika import mechanics
from gi_simulator.skills.mavuika.definition import DEFINITION, MECHANISMS
from gi_simulator.skills.mavuika.models import MavuikaState
from gi_simulator.skills.mavuika.validation import validate_data

ID = 10000106
FIXTURES = Path(__file__).with_name('fixtures') / 'mavuika'
TALENTS = json.loads((FIXTURES / 'stats/talents.json').read_text())['mavuika']


def param(combat, name, level=10):
    return TALENTS[combat][name][level - 1]


def request(spirit=200):
    r = ActionRequest(action=mv.cast_skill(), party=[
        PartyMember(character=load_character('mavuika')), PartyMember(character=load_character('xingqiu'))])
    r.character_states[ID] = MavuikaState(spirit=spirit)
    return r


def step(r, action, **kwargs):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': 0, 'active_index': 0, 'hit': True, **kwargs})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def state(r):
    return r.character_states[ID]


def test_fixture_validation_and_registration():
    validate_data(FIXTURES)
    registration = character_registration('mavuika')
    assert registration.energy_max == 0 and registration.constellation_id == 10601
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('key', list(DEFINITION.components))
def test_components_from_pinned_fixture(key):
    combat, name, _, _ = DEFINITION.components[key].rule
    assert mv.damage(key, level=10).multiplier == pytest.approx(param(combat, name))


def test_validation_rejects_changed_assumptions(tmp_path):
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    path = tmp_path / 'ChineseSimplified/talents/mavuika.json'
    data = json.loads(path.read_text())
    data['passive1']['description'] = data['passive1']['description'].replace('30%', '20%')
    path.write_text(json.dumps(data, ensure_ascii=False))
    with pytest.raises(ValueError, match='passive1'):
        validate_data(tmp_path)


def test_skill_forms_and_bike_attacks():
    r, _ = step(request(), mv.cast_skill())
    assert state(r).blessing and state(r).form == 'ring' and state(r).nightsoul == 80
    r, ring = step(r, mv.cast_ring())
    assert ring.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat2', 'param2'))
    assert state(r).nightsoul == 77
    r, _ = step(request(), mv.cast_skill_hold())
    assert state(r).form == 'bike'
    r, hit = step(r, mv.cast_bike(1))
    assert hit.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat2', 'param4'))
    assert state(r).nightsoul == 79
    r, _ = step(r, mv.cast_skill())  # 驰轮车中点按只刷新驰轮车
    assert state(r).form == 'bike'
    with pytest.raises(ValueError, match='bike_attack'):
        step(r, mv.cast_normal(1))


def test_spirit_from_consumption_and_normal_hits():
    r = request(spirit=0)
    effects = ActionEffects()
    mechanics.on_event(r, NightsoulConsumeEvent(source_id=10000025, amount=12.5), effects)
    assert state(r).spirit == 12.5
    r, _ = step(r, mv.cast_normal(1))
    assert state(r).spirit == 14 and not state(r).spirit_ready
    with pytest.raises(ValueError, match='Fighting Spirit'):
        step(r, mv.cast_burst())


def test_burst_crucible_sunfell_and_a4():
    r, burst = step(request(spirit=200), mv.cast_burst())
    s = state(r)
    assert s.crucible and s.spirit == 0 and s.burst_spirit == 200 and s.form == 'bike' and s.blessing
    atk = resolve_member_stats(r, 0)['attack']
    assert burst.damages[0].breakdown.additive_base_damage == pytest.approx(200 * param('combat3', 'param3') * atk,
                                                                          rel=1e-3)
    r, hit = step(r, mv.cast_bike(1))
    assert hit.damages[0].breakdown.additive_base_damage == pytest.approx(200 * param('combat3', 'param4') * atk,
                                                                        rel=1e-3)
    assert s.nightsoul == state(r).nightsoul  # 死生之炉期间不消耗
    a4 = [b for b in collect_character_buffs(r, 0) if b.name == '「基扬戈兹」']
    assert a4[0].damage_bonus == pytest.approx(.4)


def test_a1_on_nightsoul_burst():
    r = request()
    mechanics.on_event(r, NightsoulBurstEvent(source_id=10000025), ActionEffects())
    assert [b.attack_percent for b in collect_character_buffs(r, 0) if b.name == '炎花献礼'] == [pytest.approx(.3)]


def test_state_roundtrip():
    s = MavuikaState(blessing=True, nightsoul=55.5, form='bike', spirit=123.4, crucible=True, burst_spirit=180,
                     a4_steps=7, a1=True)
    assert MavuikaState.model_validate_json(s.model_dump_json()) == s


# ---- 按帧战斗 ----------------------------------------------------------------------------

def battle(steps):
    return simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('mavuika')), PartyMember(character=load_character('xingqiu'))],
        rotations=[Rotation(steps=steps)], log_mode='full', seed=1))


def test_battle_ring_ticks_and_drain():
    out = battle([ActionCommand(action='skill'), Swap(actor='xingqiu'), Wait(frames=700)])
    assert out.completed, out.error
    rings = [e.frame for e in out.logs if e.kind == 'damage' and '焚曜之环' in e.details['skill']]
    assert rings[:2] == [120, 240]
    # 80 点：每秒消耗 5 点并每 2 秒再消耗 3 点，约 12 秒内耗尽；此时已结束 700 帧内未耗尽。
    assert out.final_state['characters'][str(ID)]['blessing']


def test_battle_burst_bike_attacks_and_a4_decay():
    out = battle([ActionCommand(action='skill_hold'), ActionCommand(action='burst'),
                  *[ActionCommand(action='normal') for _ in range(5)], Wait(frames=1300)])
    assert out.completed, out.error
    starts = [e.details['action'] for e in out.logs if e.kind == 'action_start' and e.actor == ID]
    assert starts[2:7] == [f'bike_attack_{n}' for n in range(1, 6)]
    final = out.final_state['characters'][str(ID)]
    assert final['a4_steps'] == 0 and not final['crucible']


# ---- 驰轮车重击 --------------------------------------------------------------------------

def test_flamestrider_spin_geometry_and_segments():
    from gi_simulator.skills.mavuika import flamestrider as fs
    assert fs.COLLISION == (14, 1)
    ca, seg = fs.segment(None, 43, {}, 15, 500)
    assert seg.hits == [(62, 'cyclic')] and seg.auto_final == 63 and seg.release['normal'] == 136
    assert seg.release['charged'] == seg.release['dash'] == 62
    ca, seg = fs.segment(ca, 62, {}, 0, 500)
    assert seg.hits == [(104, 'cyclic')]
    ca, seg = fs.segment(ca, 104, {}, 0, 500)
    ca, seg = fs.segment(ca, 146, {'final': 1}, 0, 500)
    assert seg.hits == [(191, 'final')] and seg.release['normal'] == 220
    # 夜魂值不足时强制终结，并在预计帧耗尽。
    _, seg = fs.segment(None, 0, {}, 0, 20)
    assert seg.hits[0] == (34, 'cyclic') and seg.hits[-1][1] == 'final'
    assert seg.nightsoul_exit == 20 and seg.auto_final is None
    assert fs.windup_skip(('skill', 'skill_hold', 0), 43) == 15
    assert fs.windup_skip(('skill', 'skill_hold', 0), 30) == 13
    assert fs.windup_skip(('burst', 'burst', 0), 50, buffered=0) == 0
    assert fs.windup_skip(None, 50) == 0


def test_bike_charged_damage_components():
    r, _ = step(request(), mv.cast_skill_hold())
    r, hit = step(r, mv.cast_bike_charged())
    assert hit.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat2', 'param10'))
    r, hit = step(r, mv.cast_bike_charged(final=True))
    assert hit.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat2', 'param11'))
    r, _ = step(request(spirit=200), mv.cast_burst())
    atk = resolve_member_stats(r, 0)['attack']
    r, hit = step(r, mv.cast_bike_charged())
    assert hit.damages[0].breakdown.additive_base_damage == pytest.approx(200 * param('combat3', 'param5') * atk,
                                                                        rel=1e-3)
    with pytest.raises(ValueError, match='Flamestrider'):
        step(request(), mv.cast_bike_charged())


def damage_frames(out):
    return [(e.frame, e.details['skill'].split(' · ')[1]) for e in out.logs if e.kind == 'damage' and e.actor == ID]


def test_battle_bike_charge_auto_final_and_continue():
    out = battle([ActionCommand(action='skill_hold'), ActionCommand(action='charged_attack'),
                  ActionCommand(action='normal'), Wait(frames=100)])
    assert out.completed, out.error
    # gcsim：转一次后松开，第 63 帧开始终结、第 108 帧命中；普攻在第 136 帧开始。
    assert damage_frames(out)[1:] == [(62, '驰轮车重击循环伤害'), (108, '驰轮车重击终结伤害'), (155, '驰轮车普通攻击一段伤害')]
    out = battle([ActionCommand(action='skill_hold'), *[ActionCommand(action='charged_attack') for _ in range(3)],
                  ActionCommand(action='charged_attack[final=1]'), ActionCommand(action='normal'), Wait(frames=100)])
    assert out.completed, out.error
    assert [f for f, _ in damage_frames(out)[1:]] == [62, 104, 146, 191, 239]
    assert damage_frames(out)[4][1] == '驰轮车重击终结伤害'


def test_battle_bike_charge_cancel_and_swap_to_ring():
    out = battle([ActionCommand(action='skill_hold'), ActionCommand(action='charged_attack'),
                  ActionCommand(action='charged_attack[hold=45]'), ActionCommand(action='charged_attack[hold=30]'),
                  Swap(actor='xingqiu'), Wait(frames=150), Swap(actor='mavuika'), ActionCommand(action='charged_attack'),
                  Wait(frames=60)])
    assert out.completed, out.error
    hits = damage_frames(out)
    # 切人中断重击（不打终结）；退场时驰轮车切回焚曜之环，回场后的重击为普通重击。
    assert hits[1:3] == [(62, '驰轮车重击循环伤害'), (104, '驰轮车重击循环伤害')]
    assert '驰轮车重击终结伤害' not in [k for _, k in hits]
    assert '焚曜之环伤害' in [k for _, k in hits] and hits[-1][1] == '重击伤害'
    with pytest.raises(ValueError, match='does not accept parameters'):
        out = battle([ActionCommand(action='skill_hold'), ActionCommand(action='charged_attack[frames=10]')])
        raise ValueError(out.error)


def test_battle_bike_charge_exhausts_nightsoul():
    out = battle([ActionCommand(action='skill_hold'), *[ActionCommand(action='normal') for _ in range(10)],
                  *[ActionCommand(action='charged_attack') for _ in range(4)], Wait(frames=200)])
    assert out.completed, out.error
    kinds = [k for _, k in damage_frames(out)]
    # 夜魂值将尽时强制终结并结束夜魂加持，之后的重击为普通重击。
    assert kinds.count('驰轮车重击终结伤害') == 1 and kinds[-1] == '重击伤害'
    assert not out.final_state['characters'][str(ID)]['blessing']


# ---- 驰轮车冲刺 --------------------------------------------------------------------------

def test_bike_dash_damage_and_cost():
    r, _ = step(request(spirit=0), mv.cast_skill_hold())
    r, hit = step(r, mv.cast_bike_dash())
    assert hit.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat2', 'param9'))
    assert state(r).nightsoul == 70 and state(r).spirit == 10  # 消耗的夜魂值转为战意
    r, hit = step(r, mv.cast_bike_dash(collision=False))
    assert hit.damages == [] and state(r).nightsoul == 60
    with pytest.raises(ValueError, match='Flamestrider'):
        step(request(), mv.cast_bike_dash())


def test_flamestrider_dash_frames_and_lockout():
    from gi_simulator.skills.mavuika import flamestrider as fs
    assert fs.dash({}) == (6, {'charged': 20, 'normal': 18, 'skill': 20, 'burst': 20, 'swap': 6, 'jump': 6})
    assert fs.dash({'travel': 30})[0] == 24 and fs.dash({'collision': 0})[0] is None
    assert fs.dash({'charge_cancel': 1})[1]['charged'] == 6
    ca = fs.ChargeState(start=43, skipped=15)
    assert [fs.lockout(ca, f) for f in (106, 107, 115, 116, 152)] == [False, True, True, False, True]
    ca.ended = 120
    assert not fs.lockout(ca, 152)


def test_battle_bike_dash_and_charge_cancel():
    out = battle([ActionCommand(action='skill_hold'), ActionCommand(action='charged_attack'),
                  ActionCommand(action='charged_attack[hold=45]'), ActionCommand(action='charged_attack[hold=30]'),
                  ActionCommand(action='dash'), ActionCommand(action='normal'), Wait(frames=60)])
    assert out.completed, out.error
    # gcsim：续转至第 137 帧冲刺（不打终结）、第 143 帧命中，冲刺后 18 帧接驰轮车普攻。
    assert damage_frames(out)[3:] == [(143, '驰轮车冲刺伤害'), (174, '驰轮车普通攻击一段伤害')]
    # 冲刺取消重击：接重击的衔接改为命中帧；处于锁定角度（第 107 帧）时按普通冲刺处理。
    cancel = battle([ActionCommand(action='skill_hold'), ActionCommand(action='charged_attack'),
                     ActionCommand(action='charged_attack[hold=40]'), ActionCommand(action='dash[charge_cancel=1]'),
                     ActionCommand(action='charged_attack'), Wait(frames=100)])
    locked = battle([ActionCommand(action='skill_hold'), ActionCommand(action='charged_attack'),
                     ActionCommand(action='charged_attack[hold=45]'), ActionCommand(action='dash[charge_cancel=1]'),
                     ActionCommand(action='charged_attack'), Wait(frames=100)])
    assert cancel.completed and locked.completed
    assert [f for f, _ in damage_frames(cancel)[1:4]] == [62, 108, 127]
    assert [f for f, _ in damage_frames(locked)[2:5]] == [104, 113, 146]
    bad = battle([ActionCommand(action='skill_hold'), ActionCommand(action='dash[charge_cancel=1]'),
                  ActionCommand(action='normal')])
    assert not bad.completed and 'charge-cancelled dash' in bad.error


def test_battle_normal_chain_after_nightsoul_ends():
    def chain(steps):
        out = battle(steps)
        assert out.completed, out.error
        return [e.details['action'] for e in out.logs if e.kind == 'action_start' and e.actor == ID]
    # 驰轮车第四段时夜魂加持结束：接普通第四段，之后按四段循环（gcsim exitNightsoul）。
    keys = chain([ActionCommand(action='skill_hold'), ActionCommand(action='normal'), ActionCommand(action='normal'),
                  ActionCommand(action='dash'), *[ActionCommand(action='normal') for _ in range(20)]])
    tail = keys[keys.index('normal_attack_4'):]
    assert keys[keys.index('normal_attack_4') - 1] == 'bike_attack_4'
    assert tail[:6] == ['normal_attack_4', 'normal_attack_1', 'normal_attack_2', 'normal_attack_3',
                        'normal_attack_4', 'normal_attack_1']
    # 重击中结束时普攻重新从第一段开始。
    keys = chain([ActionCommand(action='skill_hold'), *[ActionCommand(action='normal') for _ in range(9)],
                  *[ActionCommand(action='charged_attack') for _ in range(3)], ActionCommand(action='normal')])
    assert keys[-1] == 'normal_attack_1'


def test_battle_flamestrider_jump_and_plunge():
    # gcsim：驰轮车行走中跳跃 42 帧、第 16 帧接低空下落；夜魂加持中的下落为驰轮车坠地冲击（火元素、夜魂，
    # 低空第 37 帧、高空第 41 帧命中，不消耗夜魂值）。
    out = battle([ActionCommand(action='skill_hold'), ActionCommand(action='walk_10'), ActionCommand(action='jump'),
                  ActionCommand(action='low_plunge'), Wait(frames=100)])
    assert out.completed, out.error
    starts = [(e.frame, e.details['action']) for e in out.logs if e.kind == 'action_start' and e.actor == ID
              and not e.details.get('background')]
    walk, jump, plunge = starts[1:4]
    assert jump[1] == 'jump' and plunge == (jump[0] + 16, 'bike_low_plunge')
    hit, = [e for e in out.logs if e.kind == 'damage' and e.details['skill'].endswith('驰轮车坠地冲击伤害')]
    assert hit.frame == plunge[0] + 37 and hit.details['element'] == 'pyro'
    out = battle([ActionCommand(action='skill_hold'), ActionCommand(action='high_plunge'), Wait(frames=100)])
    assert out.completed, out.error
    plunge, = [e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'] == 'bike_high_plunge']
    assert [e.frame for e in out.logs if e.kind == 'damage' and e.details['skill'].endswith('驰轮车坠地冲击伤害')] == [plunge + 41]
    # 夜魂加持外仍是普通下落。
    out = battle([ActionCommand(action='high_plunge'), Wait(frames=100)])
    assert out.completed, out.error
    assert [e.details['action'] for e in out.logs if e.kind == 'action_start' and e.actor == ID] == ['high_plunge']


def test_skill_recast_switches_forms():
    r, _ = step(request(), mv.cast_skill())
    r, result = step(r, mv.cast_skill_recast())
    assert state(r).form == 'bike' and state(r).nightsoul == 80 and not result.damages
    r, _ = step(r, mv.cast_skill_recast())
    assert state(r).form == 'ring'
    with pytest.raises(ValueError, match="Nightsoul's Blessing"):
        step(request(), mv.cast_skill_recast())


def test_battle_skill_recast_frames_and_cooldowns():
    # gcsim skill[recast=1]：点按后再次施放切到驰轮车，13 帧接普攻（驰轮车普攻）。
    A = lambda key: ActionCommand(action=key)
    out = battle([A('skill'), A('skill_recast'), A('normal'), Wait(frames=200)])
    assert out.completed, out.error
    starts = [(e.frame, e.details['action']) for e in out.logs if e.kind == 'action_start' and e.actor == ID
              and not e.details.get('background')]
    assert starts[1:3] == [(19, 'skill_recast'), (32, 'bike_attack_1')]
    assert not [e for e in out.logs if e.kind == 'damage' and '焚曜之环' in e.details['skill']]
    # 长按后再次施放冷却从第 24 帧起 60 帧；切回焚曜之环接普攻 27 帧，焚曜之环从切换时重新计时。
    out = battle([A('skill_hold'), A('skill_recast')])
    assert not out.completed and 'skill_recast cooldown: ready at frame 84' in out.error
    out = battle([A('skill_hold'), Wait(frames=41), A('skill_recast'), A('normal'), Wait(frames=300)])
    assert out.completed, out.error
    starts = [(e.frame, e.details['action']) for e in out.logs if e.kind == 'action_start' and e.actor == ID
              and not e.details.get('background')]
    recast = next(frame for frame, key in starts if key == 'skill_recast')
    assert recast == 84 and (recast + 27, 'normal_attack_1') in starts
    rings = [e.frame for e in out.logs if e.kind == 'damage' and '焚曜之环' in e.details['skill']]
    assert rings[:2] == [recast + 120, recast + 240]
    # 驰轮车中点按刷新（死生之炉期间不消耗夜魂值，等到战技冷却结束）后 60 帧内不能再次施放。
    out = battle([A('skill_hold'), A('burst'), Wait(frames=740), A('skill'), A('skill_recast')])
    refresh = next(e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'] == 'skill'
                   and e.frame > 0)
    assert not out.completed and f'skill_recast cooldown: ready at frame {refresh + 60}' in out.error
    # 夜魂加持外不能再次施放。
    out = battle([A('skill_recast')])
    assert not out.completed and "Nightsoul's Blessing" in out.error
    # 战技可用时（爆发进入夜魂加持）不能再次施放，与 gcsim 一样报错。
    out = battle([A('burst'), A('skill_recast')])
    assert not out.completed and 'Elemental Skill on cooldown' in out.error


def test_battle_last_ring_hit_resolves_before_blessing_ends():
    # gcsim：焚曜之环先结算攻击、再消耗 3 点夜魂值，同帧的持续消耗排在后面；最后一次攻击仍处于夜魂加持中。
    out = battle([ActionCommand(action='skill'), ActionCommand(action='skill_recast'), Wait(frames=53),
                  Swap(actor='xingqiu'), Wait(frames=1500)])
    assert out.completed, out.error
    rings = [i for i, e in enumerate(out.logs) if e.kind == 'damage' and '焚曜之环' in e.details['skill']]
    clear, = [i for i, e in enumerate(out.logs) if e.kind == 'state' and e.details.get('key') == 'mavuika.blessing'
              and e.details.get('operation') == 'clear']
    # gcsim 同场景（第 96 帧切人，第 108 帧换人完成）：最后一次攻击在第 708 帧，加持在第 714 帧结束。
    # 换人完成的那一帧，gcsim 先切回焚曜之环再执行同帧的夜魂值消耗，按焚曜之环的速率消耗。
    assert (out.logs[rings[-1]].frame, out.logs[clear].frame) == (708, 714)


def test_battle_burst_nightsoul_and_crucible_timing():
    # gcsim：施放后夜魂值照常消耗，第 87 帧获得 10 点（已耗尽时重新进入加持），第 105 帧进入死生之炉后停止消耗。
    out = battle([ActionCommand(action='skill_hold'), Wait(frames=410), ActionCommand(action='burst'),
                  Wait(frames=200)])
    assert out.completed, out.error
    burst = next(e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'] == 'burst')
    blessing = [(e.frame, e.details['operation']) for e in out.logs if e.kind == 'state'
                and e.details.get('key') == 'mavuika.blessing']
    assert blessing[1:] == [(burst + 81, 'clear'), (burst + 87, 'activate')]
    drains = [e.frame for e in out.logs if e.kind == 'action_resolved' and e.details.get('action') == '夜魂值消耗']
    assert burst + 99 in drains and not [f for f in drains if f > burst + 105]
    crucible, = [e.frame for e in out.logs if e.kind == 'mechanism'
                 and e.details['trace'].get('message') == '进入死生之炉']
    assert crucible == burst + 105
    # 第 93、99 帧各消耗 0.9；第 105 帧死生之炉先于同帧的消耗生效（gcsim 施放时排入的任务在前）。
    assert out.final_state['characters'][str(ID)]['nightsoul'] == pytest.approx(10 - 0.9 * 2)
