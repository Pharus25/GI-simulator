"""基尼奇：固定数据、夜魂加持与夜魂值、环绕射击、迴猎贯鳞炮、死角区、圣龙阿乔、突破天赋、命座与按帧战斗。"""
import json
import shutil
from pathlib import Path
from types import SimpleNamespace

import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, calculate_action, load_character, simulate_battle)
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import NightsoulBurstEvent
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.skills.kinich import actions as kinich
from gi_simulator.skills.kinich import mechanics
from gi_simulator.skills.kinich.battle import enters_blind_spot, resolve_action
from gi_simulator.skills.kinich.definition import DEFINITION, MECHANISMS
from gi_simulator.skills.kinich.models import KinichState
from gi_simulator.skills.kinich.validation import validate_data

ID = 10000101
BENNETT = 10000032
FIXTURES = Path(__file__).with_name('fixtures') / 'kinich'
TALENTS = json.loads((FIXTURES / 'stats/talents.json').read_text())['kinich']
TEAM = ('kinich', 'bennett', 'xilonen', 'nahida')


def param(combat, name, level=10):
    return TALENTS[combat][name][level - 1]


def party(cons=0):
    return [PartyMember(character=load_character(k), constellation=cons if k == 'kinich' else 0) for k in TEAM]


def request(cons=0, **state):
    r = ActionRequest(action=kinich.cast_skill(), party=party(cons))
    r.character_states[ID] = KinichState(**state)
    return r


def step(r, action, caster=0):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': caster, 'active_index': caster, 'hit': True})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def state(r):
    return r.character_states[ID]


def buffs(damage):
    return {u.name: u.values for u in damage.buff_usages}


def reaction_event(value):
    return SimpleNamespace(result=SimpleNamespace(breakdown=SimpleNamespace(reaction=Reaction(value))))


# ---- 数据 ------------------------------------------------------------------------------------

def test_fixture_validation_and_registration():
    validate_data(FIXTURES)
    registration = character_registration('kinich')
    assert registration.energy_max == 70 and registration.constellation_id == 10101
    assert registration.skill_casts == ('cannon', 'cannon_hold')
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])
    assert DEFINITION.talent_upgrades == {'combat2': 3, 'combat3': 5}


@pytest.mark.parametrize('key', [k for k, c in DEFINITION.components.items() if c.fixed_multiplier is None])
def test_components_from_pinned_fixture(key):
    combat, name, _, _ = DEFINITION.components[key].rule
    assert kinich.damage(key, level=10).multiplier == pytest.approx(param(combat, name))


def test_nightsoul_flags_and_c6_multiplier():
    assert all(kinich.damage(k).nightsoul for k in ('loop_shot', 'cannon', 'c6_bounce', 'burst', 'dragon_breath'))
    assert not kinich.damage('normal_attack_1').nightsoul
    assert kinich.damage('c6_bounce').multiplier == pytest.approx(7)
    assert kinich.damage('c6_bounce').damage_type == 'skill'


def test_validation_rejects_changed_assumptions(tmp_path):
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    path = tmp_path / 'ChineseSimplified/talents/kinich.json'
    data = json.loads(path.read_text())
    data['passive2']['description'] = data['passive2']['description'].replace('320%', '300%')
    path.write_text(json.dumps(data, ensure_ascii=False))
    with pytest.raises(ValueError, match='passive2'):
        validate_data(tmp_path)


# ---- 显式动作 --------------------------------------------------------------------------------

def test_skill_enters_blessing_and_loop_shots_gain_points():
    r, result = step(request(), kinich.cast_skill())
    assert not result.damages and state(r).blessing and state(r).nightsoul == 0 and state(r).c2_available
    r, shot = step(r, kinich.cast_loop_shot(1))
    assert len(shot.damages) == 2
    assert shot.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat2', 'param1'))
    assert state(r).nightsoul == 3 and state(r).desolation  # 突破一：噩地
    with pytest.raises(ValueError, match='Loop Shot'):
        step(request(), kinich.cast_loop_shot(1))


def test_cannon_requires_full_points_consumes_and_uses_hunter_stacks():
    with pytest.raises(ValueError, match='20 Nightsoul'):
        step(request(blessing=True, nightsoul=17), kinich.cast_cannon())
    r = request(blessing=True, nightsoul=20, hunter=2, c2_available=True)
    attack = resolve_member_stats(r, 0)['attack']
    r, result = step(r, kinich.cast_skill())  # 加持中满点时战技即迴猎贯鳞炮
    (hit,) = result.damages
    assert hit.breakdown.skill_multiplier == pytest.approx(param('combat2', 'param2'))
    assert hit.breakdown.additive_base_damage == pytest.approx(3.2 * 2 * attack)
    s = state(r)
    assert s.nightsoul == 0 and s.hunter == 0 and s.cannon_flat == pytest.approx(6.4 * attack) and not s.c2_boost
    raw = request(blessing=True, nightsoul=20).model_copy(update={'action': kinich.cast_cannon()})
    effects = mechanics.build_effects(raw)
    assert [(e.kind, e.amount) for e in effects.emitted_events] == [('nightsoul_consume', 20)]


def test_c1_c2_c4_on_cannon_and_burst():
    r, result = step(request(cons=6, blessing=True, nightsoul=20, c2_available=True), kinich.cast_cannon(hold=True))
    used = buffs(result.damages[0])
    assert used['七鹦之喙'] == {'crit_damage': pytest.approx(1)}
    assert used['星虎之掌·首次迴猎贯鳞炮'] == {'damage_bonus': pytest.approx(1)}
    assert result.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat2', 'param2', 13))  # 三命
    assert [e.effect_id for e in result.applied_effects] == ['kinich.c2']
    assert [e.amount for e in result.energy_events if e.reason == '蜂鸟之羽'] == [5]
    # 六命弹跳沿用二命增强与一命暴伤；第二次炮击没有二命增伤。
    _, bounce = step(r, kinich.cast_c6_bounce())
    assert '星虎之掌·首次迴猎贯鳞炮' in buffs(bounce.damages[0]) and '七鹦之喙' in buffs(bounce.damages[0])
    state(r).nightsoul = 20
    _, second = step(r, kinich.cast_cannon())
    assert '星虎之掌·首次迴猎贯鳞炮' not in buffs(second.damages[0])
    _, burst = step(request(cons=4), kinich.cast_burst())
    assert buffs(burst.damages[0])['蜂鸟之羽'] == {'damage_bonus': pytest.approx(.7)}
    assert burst.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat3', 'param1'))


def test_burst_extends_blessing():
    _, outside = step(request(), kinich.cast_burst())
    assert not outside.state_events
    _, inside = step(request(blessing=True), kinich.cast_burst())
    assert [(e.key, e.operation, e.duration) for e in inside.state_events] == [('kinich.blessing', 'extend', 1.7)]


def test_a1_desolation_burning_and_a4_stacks():
    r = request(blessing=True, desolation=True)
    effects = mechanics.ActionEffects()
    mechanics.on_reaction_damage(r, reaction_event('burning'), effects)
    mechanics.on_reaction_damage(r, reaction_event('burgeon'), effects)
    assert state(r).nightsoul == 7 and not state(r).a1_ready  # 0.8 秒一次
    mechanics.on_reaction_damage(mechanics.expire_kinich(r, 'a1'), reaction_event('overloaded'), effects)
    r2 = request(blessing=True)
    mechanics.on_reaction_damage(r2, reaction_event('burning'), effects)
    assert state(r2).nightsoul == 0  # 没有噩地
    for _ in range(3):
        mechanics.on_event(r, NightsoulBurstEvent(source_id=BENNETT), effects)
    assert state(r).hunter == 2


def test_expiry_and_roundtrip():
    r = request(blessing=True, nightsoul=12, desolation=True, a1_ready=False, hunter=2, c4_ready=False)
    for key in mechanics.EXPIRY_KEYS:
        r = mechanics.expire_kinich(r, key)
    assert state(r) == KinichState()
    with pytest.raises(ValueError, match='Unknown'):
        mechanics.expire_kinich(r, 'missing')
    s = KinichState(blessing=True, nightsoul=19.5, hunter=1, cannon_flat=12.5)
    assert KinichState.model_validate_json(s.model_dump_json()) == s


# ---- 角度模型与动作映射 ------------------------------------------------------------------------

def test_blind_spot_geometry_matches_gcsim():
    # gcsim blind_spot_test：位置 0、死角区 270，向 -1 方向转动进入上边界 305°。
    assert enters_blind_spot(0, 270) == pytest.approx(305)
    assert enters_blind_spot(50, 270, direction=1) is None
    assert enters_blind_spot(0, 90) is None  # 死角区在另一侧
    assert enters_blind_spot(150, 90) == pytest.approx(125)
    assert enters_blind_spot(0, None) is None


def test_resolve_action_in_and_out_of_blessing():
    out, inside = KinichState(), KinichState(blessing=True, nightsoul=20)
    assert [resolve_action(out, f'normal_attack_{n}') for n in (1, 4, 6)] == ['normal_attack_1'] * 2 + ['normal_attack_3']
    assert [resolve_action(inside, f'normal_attack_{n}') for n in (1, 2, 3)] == ['loop_shot_1', 'loop_shot_2', 'loop_shot_1']
    assert resolve_action(inside, 'skill_hold') == 'cannon_hold' and resolve_action(out, 'skill') == 'skill'
    with pytest.raises(ValueError, match='Scalespiker'):
        resolve_action(KinichState(blessing=True, nightsoul=19), 'skill')
    with pytest.raises(ValueError, match='charged_attack'):
        resolve_action(inside, 'charged_attack')


# ---- 按帧战斗 --------------------------------------------------------------------------------

def battle(steps, cons=0, seed=5, **kwargs):
    return simulate_battle(BattleRequest(party=party(cons), damage_mode='expected', seed=seed,
                                         rotations=[Rotation(steps=steps)], **kwargs))


def starts(result, action, actor=ID):
    return [log.frame for log in result.logs if log.kind == 'action_start' and log.actor == actor
            and log.details.get('action') == action]


def damage_frames(result, action):
    return [log.frame for log in result.logs if log.kind == 'damage' and log.actor == ID
            and log.details['action'] == action]


def test_battle_blessing_points_expiry_and_cooldown():
    result = battle([ActionCommand(action='skill'), Wait(frames=700)])
    assert result.completed, result.error
    expire = [log.frame for log in result.logs if log.kind == 'state_expire' and log.details['key'] == 'kinich.blessing']
    assert expire == [9 + 610]
    assert result.final_state['cooldowns'][f'{ID}.skill'] == 9 + 1080
    spots = [log for log in result.logs if log.kind == 'kinich_blind_spot']
    assert [log.frame for log in spots] == [30] and spots[0].details['angle'] in (90, 270)
    assert result.final_state['characters'][str(ID)]['nightsoul'] == 0  # 结束时清空


@pytest.mark.parametrize('seed', [1, 2, 3, 4])
def test_battle_loop_shots_blind_spot_and_cannon(seed):
    steps = [ActionCommand(action='skill'), *[ActionCommand(action='normal') for _ in range(4)],
             ActionCommand(action='skill'), Wait(frames=200)]
    result = battle(steps, cons=6, seed=seed)
    assert result.completed, result.error
    loops = starts(result, 'loop_shot_1') + starts(result, 'loop_shot_2')
    assert sorted(loops) == [29, 69, 109, 149]
    (cannon,) = starts(result, 'cannon')
    assert cannon == 149 + 33  # 环绕射击二段 → 战技 33 帧
    assert damage_frames(result, 'cannon') == [cannon + 48]
    assert damage_frames(result, 'c6_bounce') == [cannon + 48 + 50]
    spawns = [(log.frame, log.details['count']) for log in result.logs if log.kind == 'particles_spawn' and log.actor == ID]
    assert spawns == [(cannon + 48, 5)]  # 每次夜魂加持一次（弹跳不再产球）
    frozen = [log.frame for log in result.logs if log.kind == 'stat_snapshot' and log.actor == ID]
    assert frozen == [cannon + 36]


def test_battle_blind_spot_side_controls_extra_points():
    # 两侧死角区：-1 方向转动时，270° 的死角区在第一次环绕射击进入，90° 的在第四次（150° → 80°）进入。
    for seed in range(8):
        result = battle([ActionCommand(action='skill'), *[ActionCommand(action='normal') for _ in range(4)],
                         Wait(frames=1)], seed=seed)
        assert result.completed, result.error
        angle = next(log.details['angle'] for log in result.logs if log.kind == 'kinich_blind_spot')
        points = result.final_state['characters'][str(ID)]['nightsoul']
        # 时间推移 5 点（第 39/69/99/129/159 帧）+ 环绕射击 4×3 点 + 死角区 4 点 = 21，封顶 20。
        assert angle in (90, 270) and points == 20


def test_battle_swap_ends_blessing_and_burst_extends():
    result = battle([ActionCommand(action='skill'), ActionCommand(action='burst'), Swap(actor=BENNETT), Wait(frames=60)])
    assert result.completed, result.error
    assert not result.final_state['characters'][str(ID)]['blessing']
    extend = [log for log in result.logs if log.kind == 'state' and log.details.get('key') == 'kinich.blessing'
              and log.details.get('operation') == 'extend']
    assert len(extend) == 1


def test_battle_dragon_breath_count():
    result = battle([ActionCommand(action='burst'), Wait(frames=1100)])
    assert result.completed, result.error
    breaths = starts(result, 'dragon_breath')
    assert len(breaths) == 6 and breaths[0] == 253
    assert all(b - a in (145, 150) for a, b in zip(breaths, breaths[1:]))
    assert damage_frames(result, 'burst') == [161]


def test_battle_plunge_outside_blessing_uses_default_frames():
    # gcsim 未实现基尼奇的下落攻击：夜魂加持外按普通下落结算，帧数据为暂定默认值；加持中不可下落。
    from gi_simulator import BattleRequest, PartyMember, Rotation, Wait, load_character, simulate_battle
    def run(steps):
        return simulate_battle(BattleRequest(party=[PartyMember(character=load_character('kinich'))],
                                             rotations=[Rotation(steps=steps)], log_mode='full'))
    out = run([ActionCommand(action='high_plunge[collision=1]'), Wait(frames=60)])
    assert out.completed, out.error
    hits = [(e.frame, e.details['action']) for e in out.logs if e.kind == 'damage']
    assert hits == [(24, 'high_plunge'), (30, 'high_plunge')]
    # 旧写法：plunge_collision 紧跟下落时合并为同一次下落。
    legacy = run([ActionCommand(action='plunge_collision'), ActionCommand(action='high_plunge'), Wait(frames=60)])
    assert [(e.frame, e.details['action']) for e in legacy.logs if e.kind == 'damage'] == hits
    assert any('kinich.high_plunge: provisional timing' in a for a in out.assumptions)
    out = run([ActionCommand(action='skill'), ActionCommand(action='low_plunge')])
    assert not out.completed and 'Nightsoul' in out.error
