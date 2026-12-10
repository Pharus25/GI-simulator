"""菲林斯：固定数据、幽焰显迹、北国枪阵、夜客致访与雷霆交响、月感电修正、命座与按帧战斗。"""
import json
import shutil
from pathlib import Path

import pytest
from enka.enums.gi import Element

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, Buff, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, calculate_action, load_character, simulate_battle)
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.buffs import StatConversion
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent
from gi_simulator.models.reactions import ReactionContributor, ReactionDamageRequest, ReactionDamageResult
from gi_simulator.skills import collect_character_buffs
from gi_simulator.skills.flins import actions as f
from gi_simulator.skills.flins import mechanics
from gi_simulator.skills.flins.definition import DEFINITION, MECHANISMS
from gi_simulator.skills.flins.mechanics import expire_flins, leave_field
from gi_simulator.skills.flins.models import FlinsState
from gi_simulator.skills.flins.validation import validate_data

ID = 10000120
INEFFA = 10000116
XINGQIU = 10000025
FIXTURES = Path(__file__).with_name('fixtures') / 'flins'
TALENTS = json.loads((FIXTURES / 'stats/talents.json').read_text())['flins']


def param(combat, name, level=10):
    return TALENTS[combat][name][level - 1]


def request(cons=0, *, ascension=6, attack=None, party=('xingqiu',)):
    level = {6: 90, 4: 70, 1: 40, 0: 20}[ascension]
    r = ActionRequest(action=f.cast_skill(), party=[
        PartyMember(character=load_character('flins', level=level, ascension=ascension), constellation=cons),
        *(PartyMember(character=load_character(k)) for k in party)])
    if attack is not None:
        r.party[0].buffs.append(Buff(name='test ATK', flat_attack=attack - resolve_member_stats(r, 0)['attack']))
    return r


def gleaming(cons=0, **kwargs):
    """伊涅芙同队：两名月兆角色，队伍月兆为满辉。"""
    return request(cons, party=('ineffa', 'xingqiu'), **kwargs)


def step(r, action, **kwargs):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': 0, 'active_index': 0, 'hit': True, **kwargs})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def state(r):
    return r.character_states[ID]


def cloudy(r):
    r = r.model_copy(deep=True)
    r.character_states.setdefault(ID, FlinsState()).thundercloud = True
    return r


def raw(r, action):
    """角色规则给出的 Skill（含元素），不经过通用结算。"""
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': 0, 'active_index': 0})
    mechanics.initialize_state(r)
    return mechanics.build_effects(r).damages


# ---- 数据与定义 -------------------------------------------------------------------

def test_fixture_validation_and_registration():
    validate_data(FIXTURES)
    registration = character_registration('flins')
    assert registration.energy_max == 80 and registration.constellation_id == 12001
    resolve(registration.validate_data)(None)
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('key', [k for k, v in DEFINITION.components.items() if v.fixed_multiplier is None])
@pytest.mark.parametrize('level', [1, 10, 15])
def test_components_from_pinned_fixture(key, level):
    component = DEFINITION.components[key]
    combat, name, element, _ = component.rule
    skill = f.damage(key, level=level)
    assert skill.multiplier == pytest.approx(param(combat, name, level))
    assert skill.damage_type == component.damage_type
    assert skill.element == (Element.NONE if element == 'none' else Element.ELECTRO)


def test_validation_rejects_changed_assumptions(tmp_path):
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    path = tmp_path / 'ChineseSimplified/talents/flins.json'
    data = json.loads(path.read_text())
    data['passive2']['description'] = data['passive2']['description'].replace('160点', '180点')
    path.write_text(json.dumps(data, ensure_ascii=False))
    with pytest.raises(ValueError, match='passive2'):
        validate_data(tmp_path)


def test_capabilities_and_moonsign_level():
    context, = mechanics.reaction_capabilities(request())
    assert context.enabled_variants == {Reaction.LUNAR_CHARGED} and context.moonsign_members == {ID}
    assert not mechanics.gleam(request()) and mechanics.gleam(gleaming())


# ---- 幽焰显迹与北国枪阵 ---------------------------------------------------------------------

def test_skill_enters_flame_and_replaces_attacks():
    r, result = step(request(), f.cast_skill())
    assert state(r).flame and not result.damages
    flame, = [e for e in result.state_events if e.key == 'flins.flame']
    assert flame.duration == pytest.approx(10 + 19 / 60)
    _, flame = step(r, f.cast_normal(4, flame=True, level=1))
    assert [d.breakdown.skill_multiplier for d in flame.damages] == [pytest.approx(param('combat2', 'param4'))] * 2
    assert all(s.element == Element.ELECTRO for s in raw(r, f.cast_normal(4, flame=True)))
    _, charged = step(r, f.cast_charged(flame=True))
    assert charged.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat2', 'param6'))
    with pytest.raises(ValueError, match='Manifest Flame'):
        step(r, f.cast_normal(1))
    with pytest.raises(ValueError, match='Spearstorm'):
        step(r, f.cast_skill())
    with pytest.raises(ValueError, match='Manifest Flame'):
        step(request(), f.cast_normal(1, flame=True))
    assert not state(leave_field(r)).flame and not state(expire_flins(r, 'flame')).flame


def test_physical_normals_outside_flame():
    _, result = step(request(), f.cast_normal(4))
    assert [d.breakdown.skill_multiplier for d in result.damages] == [pytest.approx(param('combat1', 'param4'))] * 2
    assert all(s.element == Element.NONE for s in raw(request(), f.cast_normal(4)))


def test_spearstorm_opens_symphony_window():
    r, _ = step(request(), f.cast_skill())
    r, storm = step(r, f.cast_spearstorm())
    assert storm.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat2', 'param7'))
    assert state(r).symphony_ready and ('flins.symphony', 6) in {(e.key, e.duration) for e in storm.state_events}
    with pytest.raises(ValueError, match='Thunderous Symphony'):
        step(r, f.cast_burst())
    with pytest.raises(ValueError, match='Manifest Flame'):
        step(request(), f.cast_spearstorm())


# ---- 夜客致访与雷霆交响 ----------------------------------------------------------------------

@pytest.mark.parametrize('gleam,cloud,middle', [(False, False, 2), (False, True, 2), (True, False, 2), (True, True, 4)])
def test_burst_middle_hits(gleam, cloud, middle):
    r = gleaming() if gleam else request()
    _, burst = step(cloudy(r) if cloud else r, f.cast_burst())
    first, *rest = burst.damages
    assert first.breakdown.skill_multiplier == pytest.approx(param('combat3', 'param1'))
    assert len(rest) == middle + 1 and all(isinstance(d, ReactionDamageResult) for d in rest)
    assert all(d.breakdown.reaction == Reaction.LUNAR_CHARGED for d in rest)


@pytest.mark.parametrize('gleam,cloud,hits', [(False, True, 1), (True, False, 1), (True, True, 2)])
def test_symphony_hits_and_window(gleam, cloud, hits):
    r = gleaming() if gleam else request()
    r, _ = step(r, f.cast_skill())
    r, _ = step(r, f.cast_spearstorm())
    r, sym = step(cloudy(r) if cloud else r, f.cast_symphony())
    assert len(sym.damages) == hits and not state(r).symphony_ready
    with pytest.raises(ValueError, match='Spearstorm'):
        step(r, f.cast_symphony())


# ---- 月感电修正、突破与命座 -------------------------------------------------------------------

def modifiers(r):
    damage = ReactionDamageRequest(reaction=Reaction.LUNAR_CHARGED, element='electro', origin='indirect', contributors=[
        ReactionContributor(source_id=ID), ReactionContributor(source_id=XINGQIU)])
    mechanics.prepare_reaction_damage(r, damage, ActionEffects())
    return {c.source_id: c.modifiers[-1] for c in damage.contributors if c.modifiers}


@pytest.mark.parametrize('cons,gleam', [(0, False), (0, True), (6, False), (6, True)])
def test_lunar_modifiers(cons, gleam):
    r = gleaming(cons, attack=1500) if gleam else request(cons, attack=1500)
    mods = modifiers(r)
    base = min(.14, resolve_member_stats(r, 0)['attack'] / 100 * .007)
    assert mods[ID].base_damage_bonus == pytest.approx(base) and mods[XINGQIU].base_damage_bonus == pytest.approx(base)
    assert mods[ID].damage_bonus == pytest.approx(.2 if gleam else 0) and mods[XINGQIU].damage_bonus == 0
    own = (.35 + (.1 if gleam else 0)) if cons >= 6 else 0
    other = .1 if cons >= 6 and gleam else 0
    assert mods[ID].elevation == pytest.approx(own) and mods[XINGQIU].elevation == pytest.approx(other)


@pytest.mark.parametrize('cons,attack,mastery', [(0, 1500, 120), (0, 2500, 160), (4, 2000, 200), (4, 2500, 220)])
def test_a4_mastery_from_attack_and_c4(cons, attack, mastery):
    r = request(cons, attack=attack)
    base = load_character('flins').stats
    stats = resolve_member_stats(r, 0)
    without = request(cons, ascension=1, attack=attack)
    assert stats['elemental_mastery'] - resolve_member_stats(without, 0)['elemental_mastery'] == pytest.approx(mastery)
    names = {b.name: b for b in collect_character_buffs(r, 0)}
    assert ('荒山嘶啭之夜' in names) == (cons >= 4)
    assert not {'幽焰的呢喃', '荒山嘶啭之夜'} & {b.name for b in collect_character_buffs(r, 1)}
    assert base  # 角色基础数据可加载


def test_stat_conversion_reads_panel_without_conversions():
    conversion = StatConversion(source='attack', target='elemental_mastery', ratio=.1, cap=50)
    assert conversion.amount({'attack': 300}) == pytest.approx(30)
    assert conversion.amount({'attack': 3000}) == pytest.approx(50)


def lunar_event():
    return ReactionEvent(source_id=XINGQIU, reaction=Reaction.LUNAR_CHARGED, elements=['hydro', 'electro'])


def test_c1_energy_with_interval():
    r, _ = step(request(1), f.cast_skill())
    effects = ActionEffects()
    mechanics.on_event(r, lunar_event(), effects)
    assert [e.amount for e in effects.energy_events] == [8]
    assert ('flins.c1_icd', 5.5) in {(e.key, e.duration) for e in effects.state_events}
    again = ActionEffects()
    mechanics.on_event(r, lunar_event(), again)
    assert not again.energy_events
    zero = ActionEffects()
    mechanics.on_event(request(0), lunar_event(), zero)
    assert not zero.energy_events


def test_c2_next_normal_strike_and_gleam_shred():
    r, _ = step(gleaming(2), f.cast_skill())
    r, _ = step(r, f.cast_spearstorm())
    assert state(r).c2_pending
    r, hit = step(r, f.cast_normal(1, flame=True))
    assert [x.skill.source.key for x in hit.followups] == ['c2_strike']
    assert hit.followups[0].skill.reaction_damage == Reaction.LUNAR_CHARGED
    assert hit.followups[0].skill.multiplier == pytest.approx(.5)
    assert not state(r).c2_pending
    shred = [e for e in hit.applied_effects if e.effect_id == 'flins.c2_shred']
    assert shred and shred[0].duration == 7
    assert shred[0].buff.elemental_resistance_shred == {Element.ELECTRO: pytest.approx(.25)}
    _, later = step(r, f.cast_normal(2, flame=True))
    assert not later.followups
    r1, _ = step(request(2), f.cast_skill())
    _, lone = step(r1, f.cast_normal(1, flame=True))
    assert not [e for e in lone.applied_effects if e.effect_id == 'flins.c2_shred']


def test_state_validation_and_roundtrip():
    bad = request(0)
    bad.character_states[ID] = FlinsState(c2_pending=True)
    with pytest.raises(ValueError, match='constellation 2'):
        calculate_action(bad)
    s = FlinsState(flame=True, skill_level=12, symphony_ready=True, thundercloud=True, c1_ready=False)
    assert FlinsState.model_validate_json(s.model_dump_json()) == s


# ---- 按帧战斗 ----------------------------------------------------------------------------

def battle(cons, steps, party=('flins', 'ineffa', 'xingqiu'), seed=1):
    r = BattleRequest(party=[PartyMember(character=load_character(k), constellation=cons) for k in party],
                      rotations=[Rotation(steps=steps)], log_mode='full', seed=seed)
    return simulate_battle(r)


def act(action):
    return ActionCommand(action=action)


def starts(out):
    return [(e.frame, e.details['action']) for e in out.logs
            if e.kind == 'action_start' and e.actor == ID and not e.details['background']]


def test_battle_flame_resolution_and_spearstorm_cooldown():
    out = battle(0, [act('skill'), act('normal'), act('skill'), act('burst'), Wait(frames=300), act('skill')])
    assert out.completed, out.error
    keys = [k for _, k in starts(out)]
    assert keys == ['skill', 'flame_normal_attack_1', 'skill_spearstorm', 'burst_symphony', 'skill_spearstorm']
    storms = [frame for frame, k in starts(out) if k == 'skill_spearstorm']
    assert storms[1] - storms[0] >= 360


def test_battle_symphony_ignores_burst_cooldown():
    # 普通爆发耗尽能量且进入冷却：雷霆交响只因能量不足而失败，不受元素爆发冷却限制。
    out = battle(0, [act('burst'), act('skill'), act('skill'), act('burst')])
    assert not out.completed and 'needs 30 energy' in out.error and 'cooldown' not in out.error
    assert [k for _, k in starts(out)] == ['burst', 'skill', 'skill_spearstorm']


def test_battle_flame_ends_on_swap():
    out = battle(0, [act('skill'), Swap(actor='xingqiu'), Swap(actor='flins'), act('normal'), act('skill')])
    # 离场结束幽焰显迹：回场后是物理普攻，战技重新进入冷却中的古律·孤灯遗秘。
    assert [k for _, k in starts(out)] == ['skill', 'normal_attack_1']
    assert 'flins.skill cooldown' in out.error


def test_battle_burst_hit_frames_and_lunar_damage():
    out = battle(0, [act('burst'), Wait(frames=200)])
    assert out.completed, out.error
    hits = [e.frame for e in out.logs if e.kind == 'damage' and e.actor == ID]
    assert hits == [93, 110, 119, 164]
    lunar = [e for e in out.logs if e.kind == 'damage' and e.actor == ID and e.details.get('reaction') == 'lunar_charged']
    assert len(lunar) == 3
