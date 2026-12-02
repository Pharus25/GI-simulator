"""枫原万叶：固定数据、乱岚拨止与元素转化、流风秋野、突破天赋、命座及按帧战斗的验收用例。"""
import json
import shutil
from pathlib import Path

import pytest
from enka.enums.gi import Element

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, Buff, PartyMember, ReactionEvent, Rotation,
                          Swap, Wait, apply_action_result, calculate_action, load_character, record_combat_events,
                          simulate_battle)
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.skill import Skill
from gi_simulator.skills import collect_character_buffs
from gi_simulator.skills.kazuha import actions as k
from gi_simulator.skills.kazuha.definition import DEFINITION, MECHANISMS
from gi_simulator.skills.kazuha.mechanics import absorb_element, expire_kazuha
from gi_simulator.skills.kazuha.models import KazuhaState
from gi_simulator.skills.kazuha.validation import validate_data

ID = 10000047
FIXTURES = Path(__file__).with_name('fixtures') / 'kazuha'
TALENTS = json.loads((FIXTURES / 'stats/talents.json').read_text())['kaedeharakazuha']
EM = 800


def param(combat, name, level=10):
    return TALENTS[combat][name][level - 1]


def request(cons=0, *, ascension=6, level=None, state=None, energy=None):
    level = level or {6: 90, 4: 70, 3: 60, 0: 20}[ascension]
    r = ActionRequest(action=k.cast_skill(), party=[
        PartyMember(character=load_character('kaedeharakazuha', level=level, ascension=ascension), constellation=cons),
        PartyMember(character=load_character('xingqiu'))])
    base = resolve_member_stats(r, 0)['elemental_mastery']
    r.party[0].buffs.append(Buff(name='test EM', elemental_mastery=EM - base))
    if state is not None:
        r.character_states[ID] = state
    if energy is not None:
        from gi_simulator.equipment.models import EquipmentState
        r.equipment_states[ID] = EquipmentState(energy=energy)
    return r


def step(r, action, *, caster=0, active=None, **kwargs):
    update = {'action': action, 'caster_index': caster,
              'active_index': caster if active is None else active, 'hit': True}
    r = r.model_copy(deep=True, update={**update, **kwargs})
    result = calculate_action(r)
    return apply_action_result(r, result), result


# ---- 数据与定义 -------------------------------------------------------------------

def test_fixture_validation_and_registration():
    validate_data(FIXTURES)
    registration = character_registration('kaedeharakazuha')
    assert registration.energy_max == 60 and registration.constellation_id == 4701
    resolve(registration.validate_data)(None)


@pytest.mark.parametrize('key', [n for n, c in DEFINITION.components.items() if c.fixed_multiplier is None])
@pytest.mark.parametrize('level', [1, 10, 15])
def test_components_from_pinned_fixture(key, level):
    component = DEFINITION.components[key]
    combat, name, element, _ = component.rule
    skill = k.damage(key, level)
    assert skill.multiplier == pytest.approx(param(combat, name, level))
    assert skill.damage_type == component.damage_type
    assert skill.element == (Element.NONE if element == 'none' else Element.ANEMO)


def test_validation_rejects_changed_assumptions(tmp_path):
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    path = tmp_path / 'ChineseSimplified/talents/kaedeharakazuha.json'
    data = json.loads(path.read_text())
    data['passive2']['description'] = data['passive2']['description'].replace('0.04%', '0.05%')
    path.write_text(json.dumps(data, ensure_ascii=False))
    with pytest.raises(ValueError, match='passive2'):
        validate_data(tmp_path)


def test_mechanism_ids_unique_and_resolvable():
    ids = [m['id'] for m in MECHANISMS]
    assert len(ids) == len(set(ids))
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


def test_normal_attack_hit_counts():
    _, n5 = step(request(), k.cast_normal_attack(5))
    assert [d.breakdown.skill_multiplier for d in n5.damages] == [pytest.approx(param('combat1', 'param6'))] * 3
    _, ca = step(request(), k.cast_charged_attack())
    assert len(ca.damages) == 2


# ---- 千早振、乱岚拨止、突破一 ------------------------------------------------------------

@pytest.mark.parametrize('action,name,level', [('skill', 'param1', 10), ('skill_hold', 'param3', 13)])
def test_skill_opens_midare_window(action, name, level):
    cons = 3 if level == 13 else 0
    r, result = step(request(cons), getattr(k, 'cast_' + action)())
    assert result.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat2', name, level))
    state = r.character_states[ID]
    assert state.midare_ready and state.midare_hold == (action == 'skill_hold') and state.skill_absorb is None
    assert ('kazuha.midare', 10) in {(e.key, e.duration) for e in result.state_events}


def test_midare_ranzan_with_absorbed_element():
    with pytest.raises(ValueError, match='Chihayaburu'):
        step(request(), k.cast_midare_ranzan())
    r, _ = step(request(), k.cast_skill())
    r = absorb_element(r, 'skill', 'pyro')
    # 每次千早振只吸收一次。
    assert absorb_element(r, 'skill', 'hydro').character_states[ID].skill_absorb == 'pyro'
    r, plunge = step(r, k.cast_midare_ranzan())
    soumon, midare = plunge.damages
    assert soumon.breakdown.skill_multiplier == pytest.approx(2)
    assert midare.breakdown.skill_multiplier == pytest.approx(param('combat1', 'param12'))
    state = r.character_states[ID]
    assert not state.midare_ready and state.skill_absorb is None
    with pytest.raises(ValueError):
        absorb_element(r, 'skill', 'cryo')


def test_soumon_requires_ascension_one():
    r, _ = step(request(ascension=0), k.cast_skill())
    _, plunge = step(absorb_element(r, 'skill', 'cryo'), k.cast_midare_ranzan())
    assert len(plunge.damages) == 1


def test_c4_energy_below_threshold():
    _, low = step(request(4, energy=40), k.cast_skill_hold())
    assert [(e.kind, e.amount) for e in low.energy_events] == [('direct_energy', 4)]
    _, press = step(request(4, energy=10), k.cast_skill())
    assert [e.amount for e in press.energy_events] == [3]
    _, high = step(request(4, energy=50), k.cast_skill())
    assert not high.energy_events
    _, c3 = step(request(3, energy=10), k.cast_skill())
    assert not c3.energy_events


# ---- 流风秋野与二命 ---------------------------------------------------------------------

def test_burst_field_ticks_and_absorb():
    r, burst = step(request(5), k.cast_burst())
    assert burst.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat3', 'param1', 13))
    period = burst.periodic_effects[0]
    assert period.effect_id == 'kazuha.field' and period.action.key == 'field_tick'
    r, tick = step(r, period.action)
    assert len(tick.damages) == 1 and tick.damages[0].breakdown.effective_talent_level == 13
    r = absorb_element(r, 'burst', 'electro')
    r, tick = step(r, period.action)
    assert [d.breakdown.skill_multiplier for d in tick.damages] == [
        pytest.approx(param('combat3', 'param2', 13)), pytest.approx(param('combat3', 'param3', 13))]
    # 附加元素能与敌人身上的元素反应时先结算（按帧战斗在判定前设置，gcsim 未反应的附着延到帧末）。
    r.character_states[ID].field_absorb_first = True
    _, tick = step(r, period.action)
    assert [d.breakdown.skill_multiplier for d in tick.damages] == [
        pytest.approx(param('combat3', 'param3', 13)), pytest.approx(param('combat3', 'param2', 13))]
    with pytest.raises(ValueError, match='Autumn'):
        step(expire_kazuha(r, 'field'), period.action)


def test_c2_mastery_for_kazuha_and_active_only_once():
    r, _ = step(request(2), k.cast_burst())
    names = lambda req, i: [b.elemental_mastery for b in collect_character_buffs(req, i) if b.name == '山岚残芯']
    assert names(r, 0) == [200] and names(r, 1) == []
    r.active_index = 1
    assert names(r, 0) == [200] and names(r, 1) == [200]
    assert names(expire_kazuha(r, 'field'), 0) == []


# ---- 突破四 -----------------------------------------------------------------------------

def test_a4_swirl_bonus_uses_current_mastery():
    r, result = step(request(), k.cast_skill())
    r = apply_action_result(r, record_combat_events(r, [ReactionEvent(source_id=ID, reaction='swirl',
                                                                       elements=['anemo', 'hydro'])]))
    result = record_combat_events(r, [ReactionEvent(source_id=ID, reaction='swirl', elements=['anemo', 'pyro'])])
    effects = {e.effect_id for e in result.applied_effects}
    assert effects == {'kazuha.a4.pyro'}
    pyro = next(e for e in result.applied_effects if e.effect_id == 'kazuha.a4.pyro')
    assert pyro.duration == 8 and pyro.buff.elemental_damage_bonus == {Element.PYRO: pytest.approx(.0004 * EM)}
    r = apply_action_result(r, result)
    # 不同元素可共存，队友同样获得。
    bonuses = {}
    for b in r.party[1].buffs:
        buff = getattr(b, 'buff', None)
        if buff is not None and buff.name.startswith('风物之诗咏'):
            bonuses.update(buff.elemental_damage_bonus)
    assert set(bonuses) == {Element.HYDRO, Element.PYRO}


def test_a4_ignores_others_and_low_ascension():
    r, _ = step(request(), k.cast_skill())
    other = record_combat_events(r, [ReactionEvent(source_id='xingqiu', reaction='swirl', elements=['anemo', 'hydro'])])
    assert not other.applied_effects
    low, _ = step(request(ascension=3), k.cast_skill())
    own = record_combat_events(low, [ReactionEvent(source_id=ID, reaction='swirl', elements=['anemo', 'hydro'])])
    assert not own.applied_effects


# ---- 六命 -------------------------------------------------------------------------------

def test_c6_infusion_and_mastery_bonus():
    r, result = step(request(6), k.cast_skill())
    assert ('kazuha.c6', 5) in {(e.key, e.duration) for e in result.state_events}
    r, normal = step(r, k.cast_normal_attack(1))
    assert normal.damages[0].breakdown.damage_bonus_multiplier == pytest.approx(1 + .002 * EM)
    _, plain = step(request(5), k.cast_normal_attack(1))
    assert plain.damages[0].breakdown.damage_bonus_multiplier == pytest.approx(1)
    r, _ = step(expire_kazuha(r, 'c6'), k.cast_normal_attack(1))
    with pytest.raises(ValueError, match='constellation 6'):
        calculate_action(request(5, state=KazuhaState(c6_active=True)))


def test_state_roundtrip():
    state = KazuhaState(midare_ready=True, skill_absorb='cryo', field_active=True, field_absorb='pyro')
    assert KazuhaState.model_validate_json(state.model_dump_json()) == state
    with pytest.raises(ValueError):
        KazuhaState(skill_absorb='anemo')


# ---- 按帧战斗 ----------------------------------------------------------------------------

def battle(cons, steps, partner='xingqiu'):
    r = BattleRequest(party=[PartyMember(character=load_character('kaedeharakazuha'), constellation=cons),
                             PartyMember(character=load_character(partner))],
                      rotations=[Rotation(steps=steps)], log_mode='full')
    return simulate_battle(r)


def act(action):
    return ActionCommand(action=action)


def damages(out):
    return [(e.frame, e.details['skill'], e.details['element']) for e in out.logs if e.kind == 'damage']


def test_battle_skill_absorbs_enemy_aura_and_plunge_maps():
    out = battle(0, [Swap(actor='xingqiu'), act('skill'), Swap(actor='kaedeharakazuha'), act('skill'),
                     act('high_plunge')])
    assert out.completed, out.error
    starts = [e for e in out.logs if e.kind == 'action_start' and e.details['action'] == 'midare_ranzan']
    assert len(starts) == 1
    plunge = [d for d in damages(out) if d[0] >= starts[0].frame]
    assert plunge[0][1:] == ('相闻之剑法', 'hydro') and plunge[1][2] == 'anemo'
    assert plunge[1][0] - plunge[0][0] == 1 and plunge[1][0] == starts[0].frame + 36


def test_battle_no_absorb_without_aura_and_physical_plunge_without_skill():
    out = battle(0, [act('skill'), act('high_plunge'), Wait(frames=700), act('high_plunge')])
    assert out.completed, out.error
    names = [d[1] for d in damages(out)]
    assert '相闻之剑法' not in names
    plunges = [d for d in damages(out) if '坠地' in d[1] or '乱岚拨止' in d[1]]
    assert [p[2] for p in plunges] == ['anemo', 'none']


def test_battle_field_five_ticks_absorbs_and_c1_resets():
    out = battle(1, [Swap(actor='xingqiu'), act('skill'), Swap(actor='kaedeharakazuha'), act('skill'),
                     act('burst'), act('skill'), Wait(frames=600)])
    assert out.completed, out.error
    start = next(e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'] == 'burst')
    ticks = [d[0] for d in damages(out) if d[1] == '万叶之一刀 · 持续伤害']
    assert ticks == [start + 140 + 117 * i for i in range(5)]
    extra = [d for d in damages(out) if d[1] == '万叶之一刀 · 附加元素伤害']
    assert extra and all(d[2] == 'hydro' for d in extra)
    no_c1 = battle(0, [act('skill'), act('burst'), act('skill')])
    assert not no_c1.completed and 'cooldown' in no_c1.error


def test_battle_c1_cooldown_reduction():
    out = battle(1, [act('skill'), Wait(frames=330), act('skill')])
    assert out.completed, out.error
    cd = [e.details['ready_frame'] for e in out.logs if e.kind == 'cooldown']
    assert cd[0] == 8 + 324


def test_battle_field_tick_order_follows_aura():
    """流风秋野：敌人身上有可与附加元素反应的元素时，附加元素伤害先结算（蒸发），风元素持续伤害不再扩散。"""
    out = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('kaedeharakazuha')), PartyMember(character=load_character('bennett')),
               PartyMember(character=load_character('xingqiu'))],
        rotations=[Rotation(steps=[Swap(actor='bennett'), ActionCommand(action='skill'), Swap(actor='kaedeharakazuha'),
                                   ActionCommand(action='burst'), Swap(actor='xingqiu'), ActionCommand(action='skill'),
                                   Wait(frames=400)])],
        log_mode='full', equipment_states={'kaedeharakazuha': {'energy': 60}}))
    assert out.completed, out.error
    ticks = [e for e in out.logs if e.kind == 'damage' and e.actor == ID and '附加' in (e.details.get('skill') or '')]
    assert ticks and any(e.details['reaction'] == 'vaporize' for e in ticks)
    for tick in (e for e in ticks if e.details['reaction'] == 'vaporize'):
        same = [e for e in out.logs if e.kind == 'damage' and e.actor == ID and e.frame == tick.frame]
        assert same[0] is tick


def test_battle_glide_cancel_frames_and_no_midare():
    # gcsim skill[glide_cancel=1]：滑翔取消的衔接帧（点按接爆发 61 帧，长按接普攻 158 帧），之后不能施展乱岚拨止。
    def starts(out):
        return [(e.frame, e.details['action']) for e in out.logs if e.kind == 'action_start'
                and not e.details.get('background')]
    out = battle(6, [act('skill[glide_cancel=1]'), act('burst'), Wait(frames=30)])
    assert out.completed, out.error
    assert starts(out)[:2] == [(0, 'skill'), (61, 'burst')]
    out = battle(0, [act('skill_hold[glide_cancel=1]'), act('normal'), Wait(frames=10)])
    assert out.completed, out.error
    assert starts(out) == [(0, 'skill_hold'), (158, 'normal_attack_1')]
    out = battle(0, [act('skill[glide_cancel=1]'), act('high_plunge'), Wait(frames=100)])
    assert out.completed, out.error
    assert [a for _, a in starts(out)] == ['skill', 'high_plunge']
