"""茜特菈莉：固定数据、夜魂值与白燧、反应、命座及按帧战斗的验收用例。"""
import json
import shutil
from collections import Counter
from pathlib import Path

import pytest
from enka.enums.gi import Element

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, Buff, PartyMember, Rotation, Swap, Wait,
                          NightsoulBurstEvent, ReactionEvent, apply_action_result, artifacts_from_stats,
                          calculate_action, load_character, make_followup_request, record_combat_events,
                          simulate_battle)
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.skill import Skill
from gi_simulator.skills import collect_character_buffs
from gi_simulator.skills.citlali import actions as c
from gi_simulator.skills.citlali.definition import DEFINITION, MECHANISMS
from gi_simulator.skills.citlali.mechanics import drain_nightsoul, expire_citlali, statuses
from gi_simulator.skills.citlali.models import CitlaliState
from gi_simulator.skills.citlali.validation import validate_data

ID = 10000107
KAEYA = 10000015
FIXTURES = Path(__file__).with_name('fixtures') / 'citlali'
TALENTS = json.loads((FIXTURES / 'stats/talents.json').read_text())['citlali']
EM = 500


def param(combat, name, level=10):
    return TALENTS[combat][name][level - 1]


def request(cons=0, *, ascension=6, level=None, state=None, active=0):
    level = level or {6: 90, 4: 70, 3: 60, 0: 20}[ascension]
    r = ActionRequest(action=c.cast_skill(), active_index=active, party=[
        PartyMember(character=load_character('citlali', level=level, ascension=ascension), constellation=cons),
        PartyMember(character=load_character('kaeya'))])
    # 固定茜特菈莉施放前的元素精通（二命自身加成在状态初始化后另加），附加伤害与护盾可用独立算式核对。
    base = resolve_member_stats(r, 0)['elemental_mastery']
    r.party[0].buffs.append(Buff(name='test EM', elemental_mastery=EM - base))
    if state is not None:
        r.character_states[ID] = state
    return r


def own_em(cons):
    return EM + (125 if cons >= 2 else 0)


def step(r, action, *, caster=0, active=None, **kwargs):
    update = {'action': action, 'caster_index': caster,
              'active_index': caster if active is None else active, 'hit': True}
    r = r.model_copy(deep=True, update={**update, **kwargs})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def events(r, *items):
    result = record_combat_events(r, list(items))
    return apply_action_result(r, result), result


def additive(result, source, hit=0):
    return sum(u.values.get('additive_base_damage', 0) for u in result.damages[hit].buff_usages or []
               if u.origin and u.origin.mechanism_id.startswith(f'character:citlali.{source}'))


FREEZE = dict(reaction='freeze', elements=['hydro', 'cryo'])


# ---- 数据与定义 -------------------------------------------------------------------

def test_fixture_validation_and_registration():
    validate_data(FIXTURES)
    registration = character_registration('citlali')
    assert registration.energy_max == 60 and registration.constellation_id == 10701
    resolve(registration.validate_data)(None)


@pytest.mark.parametrize('key', [k for k, v in DEFINITION.components.items() if v.fixed_multiplier is None])
@pytest.mark.parametrize('level', [1, 10, 15])
def test_components_from_pinned_fixture(key, level):
    component = DEFINITION.components[key]
    combat, name, _, _ = component.rule
    skill = c.damage(key, level)
    assert skill.multiplier == pytest.approx(param(combat, name, level))
    assert skill.damage_type == component.damage_type and skill.element == Element.CRYO


def test_c4_skull_component_is_fixed_mastery_damage():
    skull = c.damage('c4_skull', level_mode='final')
    assert skull.multiplier == pytest.approx(18) and skull.scaling_stat.value == 'elemental_mastery'
    assert skull.damage_type is None


def test_validation_rejects_changed_assumptions(tmp_path):
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    path = tmp_path / 'ChineseSimplified/constellations/citlali.json'
    data = json.loads(path.read_text())
    data['c6']['description'] = data['c6']['description'].replace('40点', '50点')
    path.write_text(json.dumps(data, ensure_ascii=False))
    with pytest.raises(ValueError, match='c6'):
        validate_data(tmp_path)


def test_mechanism_ids_unique_and_resolvable():
    ids = [m['id'] for m in MECHANISMS]
    assert len(ids) == len(set(ids))
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


# ---- 元素战技与白燧 -----------------------------------------------------------------

@pytest.mark.parametrize('cons', [0, 1, 3])
def test_skill_summons_itzpapa_and_shield(cons):
    r, result = step(request(cons), c.cast_skill())
    state = r.character_states[ID]
    level = 13 if cons >= 3 else 10
    assert state.blessing and not state.opal_fire and state.nightsoul == 24 and state.skill_level == level
    assert state.shield_absorption == pytest.approx(param('combat2', 'param2', level) * own_em(cons) + param('combat2', 'param3', level))
    assert state.stellar_blades == (10 if cons >= 1 else 0)
    assert {(e.key, e.duration) for e in result.state_events} == {('citlali.blessing', 20), ('citlali.shield', 20)}
    assert statuses(r)[0].key == 'nightsoul_blessing'
    assert result.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat2', 'param1', level))


def test_opal_fire_threshold_and_frostfall():
    r, result = step(request(state=CitlaliState(nightsoul=25)), c.cast_skill())
    state = r.character_states[ID]
    # 25 + 24 = 49 < 50：仍未进入白燧。
    assert state.nightsoul == 49 and not state.opal_fire
    r, result = step(request(state=CitlaliState(nightsoul=26)), c.cast_skill())
    assert r.character_states[ID].opal_fire
    assert [(e.key, e.operation) for e in result.state_events if e.key == 'citlali.opal_fire'] == [('citlali.opal_fire', 'activate')]
    r, tick = step(r, c.cast_frostfall_tick())
    # 突破四：追加元素精通 90% 的基础伤害。
    assert additive(tick, 'a4_damage') == pytest.approx(.9 * EM)
    assert tick.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat2', 'param5'))
    with pytest.raises(ValueError, match='Opal Fire'):
        step(step(request(), c.cast_skill())[0], c.cast_frostfall_tick())


def test_frostfall_uses_level_at_cast_and_a4_gate():
    r, _ = step(request(3, state=CitlaliState(nightsoul=30)), c.cast_skill())
    _, tick = step(r, c.cast_frostfall_tick())
    assert tick.damages[0].breakdown.effective_talent_level == 13
    r, _ = step(request(ascension=3, level=60, state=CitlaliState(nightsoul=30)), c.cast_skill())
    _, tick = step(r, c.cast_frostfall_tick())
    assert additive(tick, 'a4_damage') == 0


def test_drain_ends_opal_fire_and_c6_converts_points():
    r, _ = step(request(state=CitlaliState(nightsoul=30)), c.cast_skill())
    assert r.character_states[ID].nightsoul == 54
    drained = drain_nightsoul(r, 5)
    assert drained.character_states[ID].nightsoul == pytest.approx(14) and drained.character_states[ID].opal_fire
    assert r.character_states[ID].nightsoul == 54  # 输入不变
    ended = drain_nightsoul(r, 10)
    assert ended.character_states[ID].nightsoul == 0 and not ended.character_states[ID].opal_fire
    # 六命：施放时消耗全部夜魂值转为秘律之数，白燧始终存在。
    r6, _ = step(request(6, state=CitlaliState(nightsoul=30)), c.cast_skill())
    state = r6.character_states[ID]
    assert state.c6_stacks == 30 and state.nightsoul == 24 and state.opal_fire
    later = drain_nightsoul(r6, 10).character_states[ID]
    assert later.nightsoul == 0 and later.opal_fire and later.c6_stacks == 40


def test_blessing_expiry_clears_dependent_state():
    r, _ = step(request(6, state=CitlaliState(nightsoul=30)), c.cast_skill())
    expired = expire_citlali(r, 'blessing').character_states[ID]
    assert not expired.blessing and not expired.opal_fire
    assert expired.stellar_blades == 0 and expired.c6_stacks == 0 and expired.shield_active
    assert not expire_citlali(r, 'shield').character_states[ID].shield_active
    with pytest.raises(ValueError):
        expire_citlali(r, 'unknown')


# ---- 元素爆发 ----------------------------------------------------------------------

def test_burst_restores_nightsoul_and_summons_skull():
    r, _ = step(request(), c.cast_skill())
    r, burst = step(r, c.cast_burst())
    assert additive(burst, 'a4_damage') == pytest.approx(12 * EM)
    assert r.character_states[ID].nightsoul == 48 and not r.character_states[ID].opal_fire
    assert [f.skill.source.key for f in burst.followups] == ['burst_skull']
    follow = make_followup_request(r, burst.followups[0])
    skull = calculate_action(follow)
    r = apply_action_result(follow, skull)
    assert skull.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat3', 'param2'))
    assert additive(skull, 'a4_damage') == 0
    assert r.character_states[ID].nightsoul == 51 and r.character_states[ID].opal_fire


# ---- 反应：突破一与一命 ---------------------------------------------------------------

@pytest.mark.parametrize('cons,amount', [(0, 20), (2, 40)])
def test_a1_reaction_shred_and_gated_nightsoul(cons, amount):
    r, _ = step(request(cons), c.cast_skill())
    r, result = events(r, ReactionEvent(source_id='kaeya', **FREEZE))
    shred = next(e for e in result.applied_effects if e.effect_id == 'citlali.a1_shred')
    assert shred.duration == 12
    assert shred.buff.elemental_resistance_shred == {Element.PYRO: pytest.approx(amount / 100),
                                                     Element.HYDRO: pytest.approx(amount / 100)}
    assert r.character_states[ID].nightsoul == 40 and not r.character_states[ID].a1_ready
    assert ('citlali.a1_icd', 8) in {(e.key, e.duration) for e in result.state_events}
    r, again = events(r, ReactionEvent(source_id=ID, reaction='melt', elements=['pyro', 'cryo']))
    assert r.character_states[ID].nightsoul == 40 and any(e.effect_id == 'citlali.a1_shred' for e in again.applied_effects)
    r = expire_citlali(r, 'a1_icd')
    r, _ = events(r, ReactionEvent(source_id='kaeya', **FREEZE))
    assert r.character_states[ID].nightsoul == 56 and r.character_states[ID].opal_fire


def test_a1_requires_itzpapa_and_ascension_and_matching_reaction():
    r, result = events(request(), ReactionEvent(source_id='kaeya', **FREEZE))
    assert not result.applied_effects
    r, _ = step(request(ascension=0), c.cast_skill())
    r, result = events(r, ReactionEvent(source_id='kaeya', **FREEZE))
    assert not result.applied_effects and r.character_states[ID].nightsoul == 24
    r, _ = step(request(), c.cast_skill())
    r, result = events(r, ReactionEvent(source_id='kaeya', reaction='superconduct', elements=['electro', 'cryo']))
    assert not result.applied_effects


def test_c1_blades_for_other_active_member():
    r, _ = step(request(1), c.cast_skill())
    hit = Skill(name='test physical', multiplier=100, element='none', damage_type='normal')
    # 后台角色、茜特菈莉自己的伤害都不消耗星刃。
    r, off = step(r, hit, caster=1, active=0)
    assert additive(off, 'c1_consume') == 0 and r.character_states[ID].stellar_blades == 10
    r, own = step(r, c.cast_normal_attack(1))
    assert additive(own, 'c1_consume') == 0 and r.character_states[ID].stellar_blades == 10
    r, on = step(r, hit, caster=1)
    assert additive(on, 'c1_consume') == pytest.approx(2 * EM) and r.character_states[ID].stellar_blades == 9
    r, _ = events(r, ReactionEvent(source_id='kaeya', **FREEZE))
    assert r.character_states[ID].stellar_blades == 12 and not r.character_states[ID].c1_ready
    r, _ = events(r, ReactionEvent(source_id='kaeya', **FREEZE))
    assert r.character_states[ID].stellar_blades == 12
    r, _ = step(r, c.cast_skill())
    assert r.character_states[ID].stellar_blades == 10


# ---- 二命、四命、六命、突破四 ------------------------------------------------------------

def test_c2_mastery_bonuses():
    r, _ = step(request(2), c.cast_skill())
    names = lambda req, i: [b.elemental_mastery for b in collect_character_buffs(req, i) if b.name == '吞心者的巡行']
    assert names(r, 0) == [125] and names(r, 1) == []
    r.active_index = 1
    assert names(r, 1) == [250]
    gone = expire_citlali(expire_citlali(r, 'blessing'), 'shield')
    assert names(gone, 1) == [] and names(gone, 0) == [125]
    assert resolve_member_stats(r, 0)['elemental_mastery'] == pytest.approx(EM + 125)


def test_c4_black_skull_energy_and_gate():
    r, _ = step(request(4, state=CitlaliState(nightsoul=30)), c.cast_skill())
    r, tick = step(r, c.cast_frostfall_tick())
    assert [f.skill.source.key for f in tick.followups] == ['c4_skull']
    assert [(e.kind, e.amount) for e in tick.energy_events] == [('direct_energy', 8)]
    assert r.character_states[ID].nightsoul == 70 and not r.character_states[ID].c4_ready
    follow = make_followup_request(r, tick.followups[0])
    skull = calculate_action(follow)
    breakdown = skull.damages[0].breakdown
    assert breakdown.scaling_stat_value == pytest.approx(own_em(4)) and breakdown.skill_multiplier == pytest.approx(18)
    r, again = step(r, c.cast_frostfall_tick())
    assert not again.followups and not again.energy_events
    r, _ = step(expire_citlali(r, 'c4_icd'), c.cast_frostfall_tick())
    assert not r.character_states[ID].c4_ready


def test_c6_stack_buffs():
    r, _ = step(request(6, state=CitlaliState(nightsoul=20)), c.cast_skill())
    buffs = {b.name: b for b in collect_character_buffs(r, 1)}
    party = buffs['原动天的密契·秘律之数']
    assert party.elemental_damage_bonus == {Element.PYRO: pytest.approx(.3), Element.HYDRO: pytest.approx(.3)}
    own = {b.name: b for b in collect_character_buffs(r, 0)}
    assert own['原动天的密契·增伤'].damage_bonus == pytest.approx(.5)


def test_a4_nightsoul_burst_event():
    r, _ = step(request(), c.cast_skill())
    r, _ = events(r, NightsoulBurstEvent(source_id='kaeya'))
    assert r.character_states[ID].nightsoul == 28
    low, _ = step(request(ascension=3, level=60), c.cast_skill())
    low, _ = events(low, NightsoulBurstEvent(source_id='kaeya'))
    assert low.character_states[ID].nightsoul == 24


def test_state_validation_and_roundtrip():
    with pytest.raises(ValueError):
        CitlaliState(opal_fire=True)
    with pytest.raises(ValueError, match='constellation 1'):
        calculate_action(request(0, state=CitlaliState(stellar_blades=3)))
    state = CitlaliState(nightsoul=12.5, blessing=True, opal_fire=True, c6_stacks=3)
    assert CitlaliState.model_validate_json(state.model_dump_json()) == state


# ---- 按帧战斗 ----------------------------------------------------------------------------

def battle(cons, steps, *, citlali_sets=None, seed=0, auto_nightsoul_burst=True):
    citlali = PartyMember(character=load_character('citlali'), constellation=cons)
    if citlali_sets:
        citlali.artifacts = artifacts_from_stats(main_stats=dict(sands='elemental_mastery', goblet='elemental_mastery',
                                                 circlet='elemental_mastery'), substats={}, sets=citlali_sets)
    r = BattleRequest(party=[citlali, PartyMember(character=load_character('furina'))],
                      rotations=[Rotation(steps=steps)], log_mode='full', seed=seed,
                      auto_nightsoul_burst=auto_nightsoul_burst)
    return simulate_battle(r)


def act(action):
    return ActionCommand(action=action)


def frames_of(out, name):
    return [e.frame for e in out.logs if e.kind == 'damage' and e.details['skill'] == name]


def test_battle_c6_opal_fire_lasts_whole_blessing():
    out = battle(6, [act('skill'), Wait(frames=1300)])
    assert out.completed, out.error
    ticks = frames_of(out, '霜昼黑星 · 霜陨风暴伤害')
    # 第 18 帧进入白燧，每 59 帧一次，第 18+1200 帧伊兹帕帕退场。
    assert ticks[0] == 18 + 59 and all(b - a == 59 for a, b in zip(ticks, ticks[1:]))
    assert len(ticks) == 20 and ticks[-1] < 1218
    assert [e.frame for e in out.logs if e.kind == 'state_expire' and e.details['key'] == 'citlali.blessing'] == [1218]
    final = out.final_state['characters'][str(ID)]
    assert not final['blessing'] and not final['opal_fire'] and final['c6_stacks'] == 0


def test_battle_opal_fire_ends_when_points_run_out():
    # 关闭自动夜魂迸发，避免突破四的额外 4 点改变本用例的点数推算。
    out = battle(0, [act('skill'), act('burst'), Wait(frames=1300)], auto_nightsoul_burst=False)
    assert out.completed, out.error
    skull = frames_of(out, '诸曜饬令 · 宿灵之髑伤害')
    burst_start = next(e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'] == 'burst')
    assert len(skull) == 1 and burst_start + 118 + 87 <= skull[0] <= burst_start + 118 + 117
    ticks = frames_of(out, '霜昼黑星 · 霜陨风暴伤害')
    # 51 点夜魂值，每秒消耗 8 点：约 6.4 秒后白燧结束，单人场景约 6 次。
    assert 5 <= len(ticks) <= 7 and ticks[0] > skull[0]
    assert ticks[-1] < skull[0] + 6.5 * 60


def test_battle_is_deterministic_per_seed():
    steps = [act('skill'), act('burst'), Wait(frames=600)]
    a, b = battle(0, steps, seed=3), battle(0, steps, seed=3)
    assert a.total_damage == b.total_damage
    assert frames_of(a, '诸曜饬令 · 宿灵之髑伤害') == frames_of(b, '诸曜饬令 · 宿灵之髑伤害')


def test_battle_freeze_marks_nightsoul_blessing_for_scroll():
    steps = [Swap(actor='furina'), act('skill'), Swap(actor='citlali'), act('skill'), Wait(frames=300)]
    out = battle(0, steps, citlali_sets={'scrolloftheheroofcindercity': 4})
    assert out.completed, out.error
    freezes = [e for e in out.logs if e.kind == 'reaction_event' and e.details['event'].get('reaction') == 'freeze'
               and e.details['event']['source_id'] == ID]
    assert freezes and all(e.details['event']['nightsoul_blessing'] for e in freezes)
    assert any(e.kind == 'buff' and e.details.get('effect', '').startswith('scroll.') and '28' in e.details['effect']
               for e in out.logs)
    assert Counter(e.details['key'] for e in out.logs if e.kind == 'state' and e.details['key'].startswith('citlali.a1'))


def test_battle_nightsoul_burst_starts_opal_fire_earlier():
    # 自动夜魂迸发（突破四 +4）：24 + 4 + 24 = 52 点，冰风暴命中即进入白燧，早于宿灵之髑。
    out = battle(0, [act('skill'), act('burst'), Wait(frames=1300)])
    assert out.completed, out.error
    skull = frames_of(out, '诸曜饬令 · 宿灵之髑伤害')[0]
    storm = frames_of(out, '诸曜饬令 · 冰风暴伤害')[0]
    ticks = frames_of(out, '霜昼黑星 · 霜陨风暴伤害')
    assert ticks[0] == storm + 59 and ticks[0] < skull


def test_battle_shield_raised_after_obsidian_hit():
    # gcsim：黑曜星魔第 20 帧命中，白曜护盾第 37 帧展开，持续 20 秒。
    out = battle(0, [act('skill'), Wait(frames=1300)])
    assert out.completed, out.error
    shields = [e.frame for e in out.logs if e.kind == 'reaction_event' and e.details['event'].get('kind') == 'shield']
    assert frames_of(out, '霜昼黑星 · 黑曜星魔伤害') == [20] and shields == [37]
    assert [e.frame for e in out.logs if e.kind == 'state_expire' and e.details['key'] == 'citlali.shield'] == [37 + 1200]
