"""布伦妮：固定数据、叮铃铃·猎魔之音与咚锵锵·裁魔之惩、寻猎模式、突破天赋、魔导·秘仪、命座及按帧战斗的验收用例。"""
import json
import shutil
from pathlib import Path

import pytest
from enka.enums.gi import Element

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, calculate_action, load_character, simulate_battle)
from gi_simulator.catalog.references import resolve_character_id
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.actions import ActionEffects, Talents
from gi_simulator.models.buffs import Buff
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent
from gi_simulator.skills.prune import actions as pr
from gi_simulator.skills.prune import mechanics
from gi_simulator.skills.prune.battle import resolve_action
from gi_simulator.skills.prune.definition import DEFINITION
from gi_simulator.skills.prune.models import PruneInputs, PruneState
from gi_simulator.skills.prune.validation import validate_data

ID = 10000132
SUCROSE = resolve_character_id('sucrose')
XIANGLING = resolve_character_id('xiangling')
FIXTURES = Path(__file__).with_name('fixtures') / 'prune'
TALENTS = json.loads((FIXTURES / 'stats/talents.json').read_text())['prune']
LEVELS = {0: 20, 1: 40, 4: 70, 6: 90}  # 突破阶段对应的等级
TEAM = ('xiangling', 'sucrose', 'furina')


def prune(ascension=6):
    return load_character('prune', level=LEVELS[ascension], ascension=ascension)


def param(combat, name, level=10):
    return TALENTS[combat][name][level - 1]


# ---- 数据 ---------------------------------------------------------------------------------------

def test_fixture_validation_and_registration():
    validate_data(FIXTURES)
    registration = character_registration('prune')
    assert registration.energy_max == 70 and registration.constellation_id == 13201
    assert registration.skill_casts == ('skill_recast',)  # 重新施放视为施放元素战技（gcsim OnSkill）
    resolve(registration.validate_data)(None)


TALENT_COMPONENTS = [k for k, c in DEFINITION.components.items() if c.fixed_multiplier is None]


@pytest.mark.parametrize('key', TALENT_COMPONENTS)
@pytest.mark.parametrize('level', [1, 10, 15])
def test_components_from_pinned_fixture(key, level):
    combat, name, element, scaling = DEFINITION.components[key].rule
    skill = DEFINITION.damage(key, level)
    assert skill.multiplier == pytest.approx(param(combat, name, level))
    assert skill.element == Element[element.upper()] and skill.scaling_stat.value == 'attack'


@pytest.mark.parametrize('element', ['pyro', 'hydro', 'electro', 'cryo'])
def test_converted_hammer_components(element):
    recast = pr.skill_recast(element)
    assert recast.element == Element[element.upper()] and recast.damage_type == 'skill'
    hammer = DEFINITION.damage(f'hammer_{element}', 1)
    assert hammer.multiplier == pytest.approx(1.5) and hammer.damage_type == 'burst'
    for kind in ('skill', 'burst'):
        ricochet = DEFINITION.damage(f'ricochet_{kind}_{element}', 15)
        assert ricochet.multiplier == pytest.approx(.8) and ricochet.damage_type == kind
        assert ricochet.element == Element[element.upper()]


@pytest.mark.parametrize('kind, part, old, new', [
    ('talents', 'combat2', '接下来6秒内', '接下来8秒内'), ('talents', 'passive1', '攻击力150%', '攻击力180%'),
    ('talents', 'passive2', '超过2000的部分', '超过1800的部分'), ('talents', 'passive2', '至多提升50%', '至多提升60%'),
    ('constellations', 'c1', '2点', '3点'), ('constellations', 'c2', '提升至40%', '提升至50%'),
    ('constellations', 'c4', '80%攻击力', '100%攻击力'), ('constellations', 'c6', '350点', '400点')])
def test_validation_rejects_changed_assumptions(tmp_path, kind, part, old, new):
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    path = tmp_path / f'ChineseSimplified/{kind}/prune.json'
    data = json.loads(path.read_text())
    assert old in data[part]['description']
    data[part]['description'] = data[part]['description'].replace(old, new)
    path.write_text(json.dumps(data, ensure_ascii=False))
    with pytest.raises(ValueError, match=part):
        validate_data(tmp_path)


# ---- 显式接口 -----------------------------------------------------------------------------------

def request(cons=0, ascension=6, state=None, partners=TEAM, buffs=(), **kwargs):
    party = [PartyMember(character=prune(ascension), constellation=cons, buffs=list(buffs)),
             *(PartyMember(character=load_character(p)) for p in partners)]
    return ActionRequest(action=pr.cast_skill(), party=party, character_states={ID: state or PruneState()}, **kwargs)


def cast(r, action, caster=0, active=None, inputs=None):
    update = {'action': action, 'caster_index': caster, 'active_index': caster if active is None else active}
    if inputs is not None:
        update['character_inputs'] = {ID: inputs}
    r = r.model_copy(deep=True, update=update)
    result = calculate_action(r)
    return apply_action_result(r, result), result


def built(r, action, inputs=None):
    """动作产生的伤害分量（含元素）。"""
    update = {'action': action}
    if inputs is not None:
        update['character_inputs'] = {ID: inputs}
    return mechanics.build_effects(r.model_copy(deep=True, update=update)).damages


def keys(result):
    return [(e.key, e.operation, e.duration) for e in result.state_events]


def state_of(r):
    return r.character_states[ID]


def test_skill_opens_recast_with_declared_swirl_element():
    after, result = cast(request(), pr.cast_skill())
    damage, = result.damages
    assert damage.breakdown.skill_multiplier == pytest.approx(param('combat2', 'param1'))
    assert state_of(after).recast is None and not keys(result)  # 未声明扩散：不能重新施放
    after, result = cast(request(), pr.cast_skill(), inputs=PruneInputs(element='hydro'))
    assert state_of(after).recast == 'hydro' and keys(result) == [('prune.recast', 'refresh', 6)]
    assert built(after, pr.cast_skill_recast())[0].element == Element.HYDRO
    after, result = cast(after, pr.cast_skill_recast())
    damage, = result.damages
    assert damage.breakdown.skill_multiplier == pytest.approx(param('combat2', 'param2'))
    assert state_of(after).recast is None and keys(result)[0] == ('prune.recast', 'clear', None)
    with pytest.raises(ValueError, match='recast'):
        cast(after, pr.cast_skill_recast())


def test_resolve_action_turns_skill_into_recast_inside_window():
    assert resolve_action(PruneState(recast='cryo'), 'skill') == 'skill_recast'
    assert resolve_action(PruneState(), 'skill') == 'skill'
    assert resolve_action(PruneState(recast='cryo'), 'burst') == 'burst'


@pytest.mark.parametrize('cons, duration, c2', [(0, 12, 0), (2, 12, 10), (6, 16, 10)])
def test_burst_starts_hunt_and_resets_witch_hunt(cons, duration, c2):
    after, result = cast(request(cons, state=PruneState(c2_attack=35)), pr.cast_burst())
    damage, = result.damages
    assert damage.breakdown.skill_multiplier == pytest.approx(param('combat3', 'param1', 13 if cons >= 3 else 10))
    assert state_of(after).hunt and ('prune.hunt', 'refresh', duration) in keys(result)
    assert state_of(after).c2_attack == (c2 or 35)
    deferred, result = cast(request(cons), pr.cast_burst(), inputs=PruneInputs(defer=True))
    assert not state_of(deferred).hunt and not keys(result)  # 按帧战斗由适配器在 57 帧后开启


def test_hammer_and_ricochet_need_declared_element():
    with pytest.raises(ValueError, match='element'):
        cast(request(), pr.cast_hammer())
    assert built(request(), pr.cast_hammer(), PruneInputs(element='pyro'))[0].element == Element.PYRO
    _, result = cast(request(), pr.cast_hammer(), inputs=PruneInputs(element='pyro'))
    assert result.damages[0].breakdown.skill_multiplier == pytest.approx(1.5)
    _, result = cast(request(), pr.cast_ricochet('skill'), inputs=PruneInputs(element='electro'))
    assert result.damages[0].breakdown.skill_multiplier == pytest.approx(.8)
    with pytest.raises(ValueError):
        pr.cast_ricochet('normal')


def attack_of(r, index=0):
    return resolve_member_stats(r, index)['attack']


@pytest.mark.parametrize('flat, expected', [(0, None), (3000, None), (5000, 50)])
def test_converted_hammer_grants_tolling_rally_from_current_attack(flat, expected):
    r = request(buffs=[Buff(name='test', flat_attack=flat)] if flat else ())
    attack = attack_of(r)
    after, result = cast(r, pr.cast_hammer(), inputs=PruneInputs(element='pyro'))
    bonus = min(max(attack - 2000, 0) * .025, 50) if expected is None else expected
    assert state_of(after).rally and state_of(after).rally_bonus == pytest.approx(bonus)
    assert ('prune.rally', 'refresh', 5) in keys(result)
    if bonus:
        names = [b.name for b in mechanics.collect_buffs(after, 1)]
        assert any('振铃鼓舞' in n for n in names)
        rally = next(b for b in mechanics.collect_buffs(after, 1) if '振铃鼓舞' in b.name)
        assert rally.damage_bonus == pytest.approx(bonus / 100)
        assert set(rally.damage_types) == {'normal', 'charged', 'plunge', 'skill', 'burst'}
        assert not mechanics.collect_buffs(after, 0)  # 布伦妮自身不获得


def test_rally_needs_ascension_four_and_converted_hammer():
    after, _ = cast(request(ascension=1), pr.cast_hammer(), inputs=PruneInputs(element='pyro'))
    assert not state_of(after).rally
    after, _ = cast(request(), pr.cast_bell())  # 饵铃不是元素转化后的誓锤
    assert not state_of(after).rally
    after, _ = cast(request(state=PruneState(recast='cryo')), pr.cast_skill_recast())
    assert state_of(after).rally


def test_c2_witch_hunt_stacks_on_bell_and_hammer_during_hunt():
    r, _ = cast(request(2), pr.cast_burst())
    for expected in (15, 20, 25, 30, 35, 40, 40):
        r, _ = cast(r, pr.cast_bell())
        assert state_of(r).c2_attack == expected
    buff, = [b for b in mechanics.collect_buffs(r, 0) if '寻猎魔女' in b.name]
    assert buff.attack_percent == pytest.approx(.4)
    r = mechanics.expire_prune(r, 'hunt')
    assert not [b for b in mechanics.collect_buffs(r, 0) if '寻猎魔女' in b.name]
    # 寻猎之外命中不叠加。
    r, _ = cast(r, pr.cast_hammer(), inputs=PruneInputs(element='pyro'))
    assert state_of(r).c2_attack == 40


def react(r, source, reaction, elements, active=None):
    r = r.model_copy(deep=True, update={'active_index': r.active_index if active is None else active})
    from gi_simulator.engine.events import dispatch_events
    effects = ActionEffects()
    dispatch_events(r, [ReactionEvent(source_id=source, reaction=reaction, elements=elements)], effects)
    return r, effects


def prune_effects(effects):
    return [e for e in effects.applied_effects if e.effect_id.startswith('prune.')]


def member_buffs(r, index):
    return [getattr(e, 'buff', e).name for e in r.party[index].buffs]


def test_secret_rite_with_two_hexerei_members_under_rally():
    rallied = PruneState(rally=True, rally_bonus=10)
    r, effects = react(request(state=rallied), SUCROSE, Reaction.SWIRL, ['anemo', 'pyro'])
    assert any('魔导·秘仪·布伦妮' in n for n in member_buffs(r, 0))
    assert any('魔导·秘仪·扩散' in n for n in member_buffs(r, 2))
    self_buff = next(e for e in effects.applied_effects if e.effect_id == 'prune.rite_self')
    assert self_buff.buff.attack_percent == pytest.approx(.6) and self_buff.duration == 5
    swirl_buff = next(e for e in effects.applied_effects if e.effect_id == 'prune.rite_swirl')
    assert swirl_buff.buff.attack_percent == pytest.approx(.3)
    # 非扩散反应只给布伦妮；只有一名魔女会成员、未处于振铃鼓舞时不触发。
    _, effects = react(request(state=rallied), SUCROSE, Reaction.OVERLOADED, ['pyro', 'electro'])
    assert [e.effect_id for e in prune_effects(effects)] == ['prune.rite_self']
    _, effects = react(request(state=rallied, partners=('xiangling', 'furina', 'zhongli')), XIANGLING,
                       Reaction.VAPORIZE, ['pyro', 'hydro'])
    assert not prune_effects(effects)  # 只有一名魔女会成员
    _, effects = react(request(), SUCROSE, Reaction.SWIRL, ['anemo', 'pyro'])
    assert not prune_effects(effects)


def test_secret_rite_skips_non_hexerei_triggerer():
    rallied = PruneState(rally=True, rally_bonus=10)
    _, effects = react(request(state=rallied), XIANGLING, Reaction.VAPORIZE, ['pyro', 'hydro'])
    assert not prune_effects(effects)


def test_c6_reaction_under_rally_buffs_prune_and_active_member():
    rallied = PruneState(rally=True, rally_bonus=10)
    r, effects = react(request(6, state=rallied, partners=('xiangling', 'furina', 'zhongli')), XIANGLING,
                       Reaction.VAPORIZE, ['pyro', 'hydro'], active=1)
    own = next(e for e in effects.applied_effects if e.effect_id == 'prune.c6_self')
    assert own.buff.flat_attack == 350 and own.duration == pytest.approx(5.5)
    assert state_of(r).c6_window and state_of(r).c6_holder == 1
    assert ('prune.c6', 'refresh', 5.5) in keys(effects)
    holder, = [b for b in mechanics.collect_buffs(r, 1) if '振铃鼓舞' in b.name and b.flat_attack]
    assert holder.flat_attack == 350 and not [b for b in mechanics.collect_buffs(r, 2) if b.flat_attack]
    r = mechanics.expire_prune(r, 'c6')
    assert not state_of(r).c6_window and state_of(r).c6_holder is None
    # 布伦妮在场时没有场上角色加成；布伦妮自己触发反应不计。
    r, _ = react(request(6, state=rallied), XIANGLING, Reaction.VAPORIZE, ['pyro', 'hydro'], active=0)
    assert state_of(r).c6_holder is None and state_of(r).c6_window
    r, effects = react(request(6, state=rallied), ID, Reaction.SWIRL, ['anemo', 'pyro'])
    assert not prune_effects(effects)


def test_convert_element_reads_swirled_element():
    swirl = ReactionEvent(source_id=ID, reaction=Reaction.SWIRL, elements=['anemo', 'electro'])
    stellar = ReactionEvent(source_id=ID, reaction=Reaction.STELLAR_SWIRL, elements=['anemo', 'cryo'])
    other = ReactionEvent(source_id=ID, reaction=Reaction.VAPORIZE, elements=['pyro', 'hydro'])
    assert mechanics.convert_element(swirl) == 'electro'
    assert mechanics.convert_element(stellar) == 'cryo'  # 星扩散按冰元素（gcsim）
    assert mechanics.convert_element(other) is None


def test_expiry_unknown_action_and_state_roundtrip():
    r = request(state=PruneState(recast='pyro', hunt=True, rally=True, rally_bonus=5, c2_attack=20))
    for key in ('recast', 'hunt', 'rally'):
        r = mechanics.expire_prune(r, key)
    state = state_of(r)
    assert (state.recast, state.hunt, state.rally) == (None, False, False)
    with pytest.raises(ValueError, match='Unknown Prune effect'):
        mechanics.expire_prune(r, 'mark')
    with pytest.raises(ValueError, match='Unsupported Prune action'):
        cast(r, DEFINITION.action('field_tick'))
    state = PruneState(recast='cryo', hunt=True, rally=True, rally_bonus=12.5, c2_attack=40, c6_window=True,
                       c6_holder=2)
    assert PruneState.model_validate(state.model_dump()) == state
    with pytest.raises(ValueError, match='another party member'):
        cast(request(state=PruneState(c6_holder=0)), pr.cast_bell())


# ---- 按帧战斗 -----------------------------------------------------------------------------------

BATTLE_TEAM = ('fischl', 'xiangling', 'furina')


def battle(steps, *, cons=0, partners=BATTLE_TEAM, energy=70, seed=0, first=None):
    members = [PartyMember(character=prune(), constellation=cons, talents=Talents()),
               *(PartyMember(character=load_character(p)) for p in partners)]
    if first is not None:
        members.insert(0, members.pop(1 + partners.index(first)))
    out = simulate_battle(BattleRequest(party=members, rotations=[Rotation(steps=steps)], log_mode='full',
                                        damage_mode='expected', equipment_states={'prune': {'energy': energy}},
                                        seed=seed))
    assert out.completed, out.error
    return out


def act(action, **kwargs):
    return ActionCommand(action=action, **kwargs)


def logs(out, kind, actor=ID):
    return [e for e in out.logs if e.kind == kind and (actor is None or e.actor == actor)]


def damage_frames(out, action):
    return [e.frame for e in logs(out, 'damage') if e.details.get('action') == action]


def state_logs(out, key):
    return [(e.frame, e.details['operation']) for e in logs(out, 'state') if e.details.get('key') == key]


# 菲谢尔战技先附着雷元素，布伦妮的战技随后扩散。
ELECTRO_OPENER = [act('skill'), Swap(actor='prune')]


def test_battle_skill_swirl_opens_recast_without_cooldown():
    out = battle([*ELECTRO_OPENER, act('skill'), act('skill'), Wait(frames=120)], first='fischl')
    press, = damage_frames(out, 'skill')
    recast, = damage_frames(out, 'skill_recast')
    starts = [e for e in logs(out, 'action_start') if not e.details.get('background')]
    skill_start = next(e.frame for e in starts if e.details['action'] == 'skill')
    recast_start = next(e.frame for e in starts if e.details['action'] == 'skill_recast')
    assert press == skill_start + 26 and recast_start == skill_start + 28 and recast == recast_start + 30
    assert state_logs(out, 'prune.recast') == [(press, 'refresh'), (recast_start, 'clear')]
    particles, = logs(out, 'particles_spawn')
    assert particles.details['count'] == 5 and particles.details['element'] == 'anemo'
    element = next(e.details['element'] for e in logs(out, 'damage') if e.details.get('action') == 'skill_recast')
    assert element == 'electro'


def test_battle_skill_without_swirl_goes_on_cooldown():
    out = simulate_battle(BattleRequest(party=[PartyMember(character=prune(), talents=Talents()),
                                               PartyMember(character=load_character('furina'))],
                                        rotations=[Rotation(steps=[act('skill'), act('skill')])], log_mode='full'))
    assert not out.completed and 'cooldown' in out.error


@pytest.mark.parametrize('cons, bells', [(0, 6), (6, 8)])
def test_battle_hunt_bells_and_a1_hammer(cons, bells):
    out = battle([*ELECTRO_OPENER, act('burst'), Wait(frames=1200)], cons=cons, first='fischl')
    start = next(e.frame for e in logs(out, 'action_start') if e.details['action'] == 'burst')
    assert damage_frames(out, 'burst') == [start + 34]
    assert state_logs(out, 'prune.hunt')[0] == (start + 57, 'refresh')
    bell_frames = damage_frames(out, 'bell')
    assert bell_frames == [start + 137 + 117 * i for i in range(bells)]
    swirled = sorted({e.frame for e in logs(out, 'reaction') if e.frame in bell_frames})
    hammers = damage_frames(out, 'hammer')
    assert swirled and hammers == [f + 45 for f in swirled]
    assert out.final_state['characters'][str(ID)]['hunt'] is False
    if cons >= 4:
        assert damage_frames(out, 'ricochet_burst') == [f + 63 for f in hammers]
    else:
        assert not damage_frames(out, 'ricochet_burst')


def test_battle_c1_energy_and_c4_ricochet_from_recast():
    steps = [*ELECTRO_OPENER, act('skill'), act('skill'), Wait(frames=120)]
    for cons, energy, ricochets in ((0, 0, 0), (1, 1, 0), (4, 1, 1)):  # 弹跳在 1.8 秒内，不再回能
        out = battle(steps, cons=cons, energy=0, first='fischl')
        recast, = damage_frames(out, 'skill_recast')
        assert damage_frames(out, 'ricochet_skill') == ([recast + 63] if ricochets else [])
        traces = [e for e in logs(out, 'energy') if '立下寻救的誓言' in json.dumps(e.details, ensure_ascii=False)]
        assert len(traces) == energy


def test_battle_rally_applies_to_off_field_snapshotted_attacks():
    """振铃鼓舞是攻击修正：锁面板的攻击（香菱的旋火轮）命中时仍实时获得（gcsim）。"""
    from gi_simulator.catalog.mechanisms import live_mechanism_ids
    assert 'character:prune.a4' in live_mechanism_ids()


def test_battle_is_deterministic():
    steps = [*ELECTRO_OPENER, act('skill'), act('skill'), act('burst'), Wait(frames=900)]
    first, second = battle(steps, cons=6, first='fischl'), battle(steps, cons=6, first='fischl')
    assert first.total_damage == pytest.approx(second.total_damage)
