"""叶洛亚：固定数据、战技与爆发的精通 + 防御倍率、魇夜的莺歌与夜莺之歌、执灯之誓、命座及按帧战斗的验收用例。"""
import json
import shutil
from pathlib import Path

import pytest
from enka.enums.gi import Element

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Skill, Swap, Wait,
                          apply_action_result, calculate_action, load_character, simulate_battle)
from gi_simulator.catalog.references import resolve_character_id
from gi_simulator.engine.member_stats import collect_member_buffs, resolve_member_stats
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.enums import Reaction
from gi_simulator.models.reactions import ReactionContributor, ReactionDamageRequest
from gi_simulator.models.actions import ActionEffects
from gi_simulator.skills.illuga import actions as il
from gi_simulator.skills.illuga import mechanics
from gi_simulator.skills.illuga.definition import DEFINITION
from gi_simulator.skills.illuga.models import IllugaState
from gi_simulator.skills.illuga.validation import validate_data

ID = 10000127
ZIBAI = resolve_character_id('zibai')
LCR = Reaction.LUNAR_CRYSTALLIZE
FIXTURES = Path(__file__).with_name('fixtures') / 'illuga'
TALENTS = json.loads((FIXTURES / 'stats/talents.json').read_text())['illuga']
LEVELS = {0: 20, 1: 40, 4: 70, 6: 90}  # 突破阶段对应的等级
TEAM = ('zibai', 'columbina', 'furina')  # 两名岩元素（含叶洛亚）、两名水元素：突破四按 3 人计


def illuga(ascension=6):
    return load_character('illuga', level=LEVELS[ascension], ascension=ascension)


def param(combat, name, level=10):
    return TALENTS[combat][name][level - 1]


# ---- 数据 ---------------------------------------------------------------------------------------

def test_fixture_validation_and_registration():
    validate_data(FIXTURES)
    registration = character_registration('illuga')
    assert registration.energy_max == 60 and registration.constellation_id == 12701
    resolve(registration.validate_data)(None)


@pytest.mark.parametrize('key', [k for k, c in DEFINITION.components.items() if c.fixed_multiplier is None])
@pytest.mark.parametrize('level', [1, 10, 15])
def test_components_from_pinned_fixture(key, level):
    combat, name, element, scaling = DEFINITION.components[key].rule
    skill = DEFINITION.damage(key, level)
    assert skill.multiplier == pytest.approx(param(combat, name, level))
    expected = (Element.GEO, 'elemental_mastery') if combat in ('combat2', 'combat3') else (Element.NONE, 'attack')
    assert (skill.element, skill.scaling_stat.value) == expected


@pytest.mark.parametrize('kind, part, old, new', [
    ('talents', 'passive1', '暴击率提升5%', '暴击率提升6%'), ('talents', 'passive2', '7%/14%/24%', '8%/16%/24%'),
    ('talents', 'combat3', '额外获得15层', '额外获得20层'), ('constellations', 'c2', '每消耗7层', '每消耗8层'),
    ('constellations', 'c4', '200点', '300点')])
def test_validation_rejects_changed_assumptions(tmp_path, kind, part, old, new):
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    path = tmp_path / f'ChineseSimplified/{kind}/illuga.json'
    data = json.loads(path.read_text())
    assert old in data[part]['description']
    data[part]['description'] = data[part]['description'].replace(old, new)
    path.write_text(json.dumps(data, ensure_ascii=False))
    with pytest.raises(ValueError, match=part):
        validate_data(tmp_path)


# ---- 显式接口 -----------------------------------------------------------------------------------

def request(cons=0, ascension=6, state=None, partners=TEAM, **kwargs):
    party = [PartyMember(character=illuga(ascension), constellation=cons),
             *(PartyMember(character=load_character(p)) for p in partners)]
    return ActionRequest(action=il.cast_skill(), party=party, character_states={ID: state or IllugaState()},
                         **kwargs)


def cast(r, action, caster=0):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': caster, 'active_index': caster})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def keys(result):
    return [(e.key, e.operation, e.duration) for e in result.state_events]


def stats(r, index=0):
    return resolve_member_stats(r, index)


GEO_NORMAL = Skill(name='岩元素普攻', multiplier=100, element='geo', damage_type='normal')
PHYSICAL_NORMAL = Skill(name='物理普攻', multiplier=100, element='none', damage_type='normal')
DIRECT_LCR = Skill(name='直接月结晶', multiplier=100, element='geo', scaling_stat='defense',
                   reaction_damage=LCR)


@pytest.mark.parametrize('hold, em_param, def_param', [(False, 'param1', 'param2'), (True, 'param3', 'param4')])
def test_skill_scales_with_mastery_and_defense(hold, em_param, def_param):
    r = request(ascension=0)
    _, result = cast(r, il.cast_skill(hold=hold))
    damage, = result.damages
    assert damage.breakdown.scaling_stat_value == pytest.approx(stats(r)['elemental_mastery'])
    assert damage.breakdown.additive_base_damage == pytest.approx(param('combat2', def_param) * stats(r)['defense'])
    assert damage.breakdown.skill_multiplier == pytest.approx(param('combat2', em_param))
    assert not keys(result)  # 未突破一：没有执灯之誓


@pytest.mark.parametrize('ascension, events', [(0, []), (1, [('illuga.oath', 'refresh', 20)])])
def test_skill_grants_lamplight_oath_with_a1(ascension, events):
    after, result = cast(request(ascension=ascension), il.cast_skill())
    assert keys(result) == events and after.character_states[ID].oath == (ascension >= 1)


def test_burst_starts_song_and_its_own_hit_consumes_a_stack():
    r = request()
    after, result = cast(r, il.cast_burst())
    state = after.character_states[ID]
    assert ('illuga.song', 'refresh', 20) in keys(result) and ('illuga.oath', 'refresh', 20) in keys(result)
    assert state.song and state.stacks == 21 - 1 and state.construct_budget == 15 and state.c2_counter == 0
    damage, = result.damages
    geo_ratio = param('combat3', 'param3') + .24
    expected = param('combat3', 'param2') * stats(r)['defense'] + geo_ratio * stats(r)['elemental_mastery']
    assert damage.breakdown.additive_base_damage == pytest.approx(expected)


@pytest.mark.parametrize('moondrift, constructs, stacks', [(False, 0, 21), (False, 1, 26), (True, 0, 36),
                                                           (True, 2, 36)])
def test_geo_constructs_add_stacks_at_cast(moondrift, constructs, stacks):
    r = request(state=IllugaState(constructs=constructs), moondrift=moondrift)
    after, _ = cast(r, il.cast_burst())
    state = after.character_states[ID]
    assert state.stacks + 1 == stacks and state.construct_budget == 15 - (stacks - 21)


def test_new_moondrift_during_song_adds_stacks_once_per_budget():
    from gi_simulator.models.reactions import ReactionStateEvent
    r = request(state=IllugaState(song=True, stacks=10, construct_budget=15))
    event = ReactionStateEvent(kind='moondrift_created', source_id=ZIBAI, reaction=LCR)
    mechanics.reaction_state(r, event, ActionEffects())
    mechanics.reaction_state(r, event, ActionEffects())
    state = r.character_states[ID]
    assert state.stacks == 25 and state.construct_budget == 0
    idle = request()
    mechanics.reaction_state(idle, event, ActionEffects())
    assert idle.character_states[ID].stacks == 0  # 莺歌外不获得


def song_state(**kwargs):
    return IllugaState(**{'song': True, 'stacks': 21, 'construct_budget': 15, **kwargs})


@pytest.mark.parametrize('ascension, a4', [(1, 0), (4, .24)])
def test_song_adds_mastery_damage_to_active_geo_hits(ascension, a4):
    r = request(ascension=ascension, state=song_state())
    em = stats(r)['elemental_mastery']
    after, result = cast(r, GEO_NORMAL, caster=1)
    assert result.damages[0].breakdown.additive_base_damage == pytest.approx((param('combat3', 'param3') + a4) * em)
    assert after.character_states[ID].stacks == 20
    # 物理伤害、以及非当前场上角色的伤害不消耗层数。
    after, result = cast(r, PHYSICAL_NORMAL, caster=1)
    assert after.character_states[ID].stacks == 21 and not result.damages[0].breakdown.additive_base_damage
    off = r.model_copy(deep=True, update={'action': GEO_NORMAL, 'caster_index': 1, 'active_index': 2})
    assert apply_action_result(off, calculate_action(off)).character_states[ID].stacks == 21


def test_song_uses_lunar_ratio_on_direct_lunar_crystallize():
    r = request(state=song_state())
    em = stats(r)['elemental_mastery']
    after, result = cast(r, DIRECT_LCR, caster=1)
    added = result.damages[0].contributions[0].modifiers.get('additive_base_damage', 0)
    assert added == pytest.approx((param('combat3', 'param4') + 1.6) * em)
    assert after.character_states[ID].stacks == 20


def test_song_ends_when_stacks_run_out():
    after, result = cast(request(state=song_state(stacks=1)), GEO_NORMAL, caster=1)
    state = after.character_states[ID]
    assert not state.song and state.stacks == 0 and ('illuga.song', 'clear', None) in keys(result)


def test_c2_every_seventh_stack_calls_aedon():
    r = request(cons=2, state=song_state(c2_counter=5))
    after, result = cast(r, GEO_NORMAL, caster=1)
    assert after.character_states[ID].c2_counter == 6 and not result.followups
    after, result = cast(after, GEO_NORMAL, caster=1)
    assert after.character_states[ID].c2_counter == 0
    followup, = result.followups
    assert followup.skill.source.key == 'c2_hit' and followup.skill.damage_type == 'burst'
    hit = after.model_copy(deep=True, update={'action': followup.skill, 'caster_index': 0, 'active_index': 1})
    damage, = calculate_action(hit).damages
    assert damage.breakdown.skill_multiplier == pytest.approx(4)
    assert damage.breakdown.additive_base_damage == pytest.approx(2 * stats(hit)['defense'])
    with pytest.raises(ValueError, match='constellation 2'):
        cast(request(state=song_state(c2_counter=3)), GEO_NORMAL, caster=1)


@pytest.mark.parametrize('cons, crit_rate, crit_damage, mastery', [(0, .05, .1, 50), (6, .1, .3, 80)])
def test_oath_crit_on_other_members_geo_damage(cons, crit_rate, crit_damage, mastery):
    r = request(cons=cons, state=IllugaState(oath=True))
    plain = request(cons=cons)
    damage = calculate_action(r.model_copy(update={'action': GEO_NORMAL, 'caster_index': 1, 'active_index': 1}))
    base = calculate_action(plain.model_copy(update={'action': GEO_NORMAL, 'caster_index': 1, 'active_index': 1}))
    assert damage.damages[0].effective_crit_rate - base.damages[0].effective_crit_rate == pytest.approx(crit_rate)
    # 叶洛亚是月兆角色、兹白与哥伦比娅也是：满辉，其他角色获得元素精通。
    assert stats(r, 1)['elemental_mastery'] - stats(plain, 1)['elemental_mastery'] == pytest.approx(mastery)
    assert stats(r, 0)['elemental_mastery'] == pytest.approx(stats(plain, 0)['elemental_mastery'])
    own = calculate_action(r.model_copy(update={'action': il.cast_skill(), 'caster_index': 0, 'active_index': 0}))
    own_plain = calculate_action(plain.model_copy(update={'action': il.cast_skill(), 'caster_index': 0,
                                                          'active_index': 0}))
    assert own.damages[0].effective_crit_rate == pytest.approx(own_plain.damages[0].effective_crit_rate)
    physical = calculate_action(r.model_copy(update={'action': PHYSICAL_NORMAL, 'caster_index': 1,
                                                     'active_index': 1}))
    physical_plain = calculate_action(plain.model_copy(update={'action': PHYSICAL_NORMAL, 'caster_index': 1,
                                                               'active_index': 1}))
    assert physical.damages[0].effective_crit_rate == pytest.approx(physical_plain.damages[0].effective_crit_rate)


def test_oath_mastery_needs_ascendant_gleam():
    r = request(state=IllugaState(oath=True), partners=('furina', 'bennett', 'xingqiu'))
    assert stats(r, 1)['elemental_mastery'] == pytest.approx(stats(request(partners=('furina', 'bennett', 'xingqiu')),
                                                                    1)['elemental_mastery'])


def test_oath_crit_on_other_contributors_of_reaction_lunar_crystallize():
    r = request(state=IllugaState(oath=True))
    damage = ReactionDamageRequest(reaction=LCR, element=Element.GEO, contributors=[
        ReactionContributor(source_id=ID), ReactionContributor(source_id=ZIBAI)])
    mechanics.prepare_reaction_damage(r, damage, ActionEffects())
    own, other = damage.contributors
    assert not own.modifiers
    modifier, = other.modifiers
    assert (modifier.crit_rate, modifier.crit_damage) == pytest.approx((.05, .1))
    direct = damage.model_copy(deep=True, update={'origin': 'direct', 'contributors': [
        ReactionContributor(source_id=ZIBAI)]})
    mechanics.prepare_reaction_damage(r, direct, ActionEffects())
    assert not direct.contributors[0].modifiers  # 直接月结晶已在命中前加入


def test_c4_defense_for_active_member_during_song():
    r = request(cons=4, state=song_state()).model_copy(update={'active_index': 1})
    names = lambda index: [b.name for b in collect_member_buffs(r, index)]
    assert '逐日之狼' in names(1) and '逐日之狼' not in names(0)
    assert '逐日之狼' not in [b.name for b in collect_member_buffs(request(cons=3, state=song_state()), 0)]


def test_initial_state_validation():
    with pytest.raises(ValueError, match='stack'):
        cast(request(state=IllugaState(song=True)), GEO_NORMAL, caster=1)
    with pytest.raises(ValueError, match='ascension 1'):
        cast(request(ascension=0, state=IllugaState(oath=True)), GEO_NORMAL, caster=1)


def test_talent_levels_follow_constellations():
    assert DEFINITION.talent_level('combat3', 10, 3, 'base') == 13
    assert DEFINITION.talent_level('combat2', 10, 3, 'base') == 10
    assert DEFINITION.talent_level('combat2', 10, 5, 'base') == 13
    after, _ = cast(request(cons=3), il.cast_burst())
    assert after.character_states[ID].burst_level == 13


# ---- 按帧战斗 ---------------------------------------------------------------------------------

def battle(steps, *, cons=0, partners=TEAM, ascension=6):
    party = [PartyMember(character=illuga(ascension), constellation=cons),
             *(PartyMember(character=load_character(p)) for p in partners)]
    out = simulate_battle(BattleRequest(party=party, rotations=[Rotation(steps=steps)], log_mode='full',
                                        damage_mode='expected'))
    assert out.completed, out.error
    return out


def act(action, **kwargs):
    return ActionCommand(action=action, **kwargs)


def logs(out, kind, actor=ID):
    return [e for e in out.logs if e.kind == kind and (actor is None or e.actor == actor)]


def final(out):
    return out.final_state['characters'][str(ID)]


@pytest.mark.parametrize('action, hit, effect', [('skill', 27, 24), ('skill_hold', 36, 33)])
def test_skill_timing_cooldown_and_particles(action, hit, effect):
    out = battle([act(action), Wait(frames=60)])
    damage, = logs(out, 'damage')
    assert damage.frame == hit
    cooldown, = logs(out, 'cooldown')  # 长按与点按共用 skill 冷却
    assert cooldown.details['ready_frame'] == effect + 900
    oath = next(e for e in logs(out, 'state') if e.details.get('key') == 'illuga.oath')
    assert oath.frame == effect
    spawn, = logs(out, 'particles_spawn')
    assert spawn.frame == hit and spawn.details['count'] in (4, 5) and spawn.details['element'] == 'geo'


def test_burst_song_timing_and_expiry():
    out = battle([act('burst'), Wait(frames=1300)])
    damage, = logs(out, 'damage')
    assert damage.frame == 48
    expire = [e for e in logs(out, 'state_expire') if e.details['key'] == 'illuga.song']
    assert [e.frame for e in expire] == [48 + 1200] and not final(out)['song']


def test_song_feeds_zibai_and_c2_aedon_lands_50_frames_later():
    steps = [act('burst'), Swap(actor='zibai'), act('skill'), *[act('normal') for _ in range(8)], Wait(frames=60)]
    out = battle(steps, cons=2)
    aedon = [e for e in logs(out, 'damage') if e.details['skill'].startswith('噬枝之麋')]
    assert aedon
    followups = [e for e in logs(out, 'followup')]
    assert [e.details['hit_frame'] - e.frame for e in followups] == [50] * len(followups)
    assert [e.frame for e in aedon] == [e.details['hit_frame'] for e in followups][:len(aedon)]
    consumed = 21 - final(out)['stacks']
    assert len(followups) == consumed // 7


def test_moondrift_during_song_adds_stacks():
    steps = [act('burst'), Swap(actor='furina'), act('skill'), Swap(actor='zibai'), act('skill'),
             *[act('normal') for _ in range(4)], Wait(frames=30)]
    out = battle(steps)
    traces = [e for e in out.logs if e.kind == 'reaction_construct' and e.details.get('construct') == 'moondrift'
              and e.details.get('operation') != 'expire']
    assert traces  # 月笼已生成
    assert final(out)['construct_budget'] == 0


def test_c1_energy_from_own_lunar_crystallize_once_per_15s():
    # 先放爆发清空能量；芙宁娜挂水后叶洛亚的战技触发月结晶，两次触发间隔不足 15 秒只回能一次。
    steps = [Swap(actor='furina'), act('skill'), Swap(actor='illuga'), act('burst'), act('skill'), Wait(frames=200),
             Swap(actor='furina'), Wait(frames=30), Swap(actor='illuga'), act('normal'), Wait(frames=30)]
    with_c1 = battle(steps, cons=1)
    without = battle(steps, cons=0)
    gain = lambda out: [e for e in out.logs if e.kind == 'energy' and e.details.get('reason') == '告警之雉']
    event, = gain(with_c1)
    assert not gain(without) and event.details['after'] - event.details['before'] == pytest.approx(12)
