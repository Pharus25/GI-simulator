"""桑多涅：固定数据、解算功率、解算重击计划、辉映星烁转化、突破天赋、命座与按帧战斗。"""
import json
import shutil
from collections import Counter
from pathlib import Path

import pytest
from enka.enums.gi import Element

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, Buff, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, calculate_action, load_character, simulate_battle)
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.enums import Reaction
from gi_simulator.models.reactions import ReactionContributor, ReactionDamageRequest, ReactionDamageResult
from gi_simulator.skills import collect_character_buffs
from gi_simulator.skills.sandrone import actions as s
from gi_simulator.skills.sandrone import mechanics
from gi_simulator.skills.sandrone.definition import DEFINITION, MECHANISMS
from gi_simulator.skills.sandrone.mechanics import cool_fagio, expire_sandrone, plan_charged_attack
from gi_simulator.skills.sandrone.models import SandroneState
from gi_simulator.skills.sandrone.validation import validate_data

ID = 10000133
KAZUHA = 10000047
FIXTURES = Path(__file__).with_name('fixtures') / 'sandrone'
TALENTS = json.loads((FIXTURES / 'stats/talents.json').read_text())['sandrone']


def param(combat, name, level=10):
    return TALENTS[combat][name][level - 1]


def request(cons=0, *, ascension=6, level=None, state=None, attack=None):
    level = level or {6: 90, 4: 70, 3: 60, 0: 20}[ascension]
    r = ActionRequest(action=s.cast_skill(), party=[
        PartyMember(character=load_character('sandrone', level=level, ascension=ascension), constellation=cons),
        PartyMember(character=load_character('kaedeharakazuha'))])
    if attack is not None:
        r.party[0].buffs.append(Buff(name='test ATK', flat_attack=attack - resolve_member_stats(r, 0)['attack']))
    if state is not None:
        r.character_states[ID] = state
    return r


def step(r, action, **kwargs):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': 0, 'active_index': 0, 'hit': True, **kwargs})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def state(r):
    return r.character_states[ID]


def kinds(result):
    return Counter(type(d).__name__ for d in result.damages)


# ---- 数据与定义 -------------------------------------------------------------------

def test_fixture_validation_and_registration():
    validate_data(FIXTURES)
    registration = character_registration('sandrone')
    assert registration.energy_max == 60 and registration.constellation_id == 13301
    assert DEFINITION.talent_upgrades == {'combat1': 3, 'combat3': 5}
    resolve(registration.validate_data)(None)
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('key', [k for k, v in DEFINITION.components.items() if v.fixed_multiplier is None])
@pytest.mark.parametrize('level', [1, 10, 15])
def test_components_from_pinned_fixture(key, level):
    component = DEFINITION.components[key]
    combat, name, element, _ = component.rule
    skill = s.damage(key, level)
    assert skill.multiplier == pytest.approx(param(combat, name, level))
    assert skill.damage_type == component.damage_type
    assert skill.element == (Element.NONE if element == 'none' else Element.CRYO)


def test_validation_rejects_changed_assumptions(tmp_path):
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    path = tmp_path / 'ChineseSimplified/constellations/sandrone.json'
    data = json.loads(path.read_text())
    data['c4']['description'] = data['c4']['description'].replace('187.5%', '190%')
    path.write_text(json.dumps(data, ensure_ascii=False))
    with pytest.raises(ValueError, match='c4'):
        validate_data(tmp_path)


# ---- 解算重击 ----------------------------------------------------------------------------

@pytest.mark.parametrize('power,cons,beams', [(0, 0, 3), (21, 0, 3), (22, 0, 2), (55, 0, 1), (88, 0, 0),
                                              (0, 1, 6), (12, 1, 5), (95, 1, 0)])
def test_beam_count_from_remaining_power(power, cons, beams):
    plan, _, _ = plan_charged_attack(SandroneState(power=power), cons)
    assert sum(1 for _, kind in plan if kind == 'beam') == beams
    if not beams:
        # 剩余空间不足一次射线：继续扫射直到功率达到上限，不是功率过载射击。
        assert {kind for _, kind in plan} == {'sweep'}
    overdrive, _, gain = plan_charged_attack(SandroneState(power=100, overdrive=True), cons)
    assert {kind for _, kind in overdrive} == {'overdrive'} and gain == 0


def test_plan_orders_sweeps_beams_and_c6_clusters():
    plan, end, _ = plan_charged_attack(SandroneState(), 6)
    assert end == 360
    beams = [f for f, k in plan if k == 'beam']
    clusters = [f for f, k in plan if k == 'cluster']
    assert beams == [60 * n for n in range(1, 7)] and clusters == [60 * n + 3 for n in range(3, 7)]
    assert [f for f, _ in plan] == sorted(f for f, _ in plan)
    sweeps = [f for f, k in plan if k == 'sweep']
    assert sweeps[:4] == [0, 24, 42, 67] and sweeps[-1] <= 360


@pytest.mark.parametrize('cons,gain', [(0, 99), (1, 99)])
def test_charged_attack_raises_power_once(cons, gain):
    r, result = step(request(cons), s.cast_charged_attack())
    beams = 6 if cons >= 1 else 3
    assert kinds(result)['DamageResult'] == len(plan_charged_attack(SandroneState(), cons)[0])
    assert sum(1 for d in result.damages if d.breakdown.skill_multiplier == pytest.approx(param('combat1', 'param5'))) == beams
    assert state(r).power == pytest.approx(gain) and not state(r).decoding and not state(r).overdrive


def test_near_full_power_decodes_until_overdrive():
    r, result = step(request(state=SandroneState(power=95)), s.cast_charged_attack())
    assert all(d.breakdown.skill_multiplier == pytest.approx(param('combat1', 'param4')) for d in result.damages)
    assert state(r).power == 100 and state(r).overdrive
    _, end, _ = plan_charged_attack(SandroneState(power=95), 0)
    assert end == 2 * 12 + 19  # 两次 0.2 秒提升后再经 19 帧切换


def test_overdrive_entry_exit_and_overdrive_shots():
    r, _ = step(request(state=SandroneState(power=80)), s.cast_charged_attack())
    assert state(r).power == 100 and state(r).overdrive
    r, shots = step(r, s.cast_charged_attack())
    assert [d.breakdown.skill_multiplier for d in shots.damages] == [pytest.approx(param('combat1', 'param7'))] * 3
    cooled = cool_fagio(r, 9)
    assert state(cooled).power == pytest.approx(55) and state(cooled).overdrive
    cooled = cool_fagio(r, 11)
    assert state(cooled).power == pytest.approx(45) and not state(cooled).overdrive
    assert state(cool_fagio(r, 3, off_field=True)).power == pytest.approx(55)


# ---- 辉映星烁转化 -------------------------------------------------------------------------

def radiant(power=0, radiance='stellar_swirl', **extra):
    return SandroneState(power=power, radiance=radiance, **extra)


@pytest.mark.parametrize('radiance,reaction', [('stellar_conduct', Reaction.STELLAR_CONDUCT),
                                               ('stellar_swirl', Reaction.STELLAR_SWIRL)])
def test_beams_convert_with_radiance(radiance, reaction):
    _, result = step(request(state=radiant(radiance=radiance)), s.cast_charged_attack())
    stellar = [d for d in result.damages if isinstance(d, ReactionDamageResult)]
    assert len(stellar) == 3 and {d.breakdown.reaction for d in stellar} == {reaction}
    _, plain = step(request(), s.cast_charged_attack())
    assert kinds(plain) == {'DamageResult': len(plain.damages)}


def test_skill_second_shot_and_a1_boost():
    _, plain = step(request(state=radiant(power=40)), s.cast_skill())
    first, second = plain.damages
    assert isinstance(first, type(plain.damages[0])) and not isinstance(first, ReactionDamageResult)
    assert second.breakdown.reaction == Reaction.STELLAR_SWIRL
    _, boosted = step(request(state=radiant(power=60)), s.cast_skill())
    assert boosted.damages[1].non_critical == pytest.approx(plain.damages[1].non_critical * 4)
    _, low = step(request(ascension=0, state=radiant(power=60)), s.cast_skill())
    assert low.damages[1].non_critical == pytest.approx(
        step(request(ascension=0, state=radiant(power=40)), s.cast_skill())[1].damages[1].non_critical)


def test_power_reduction_builds_tactics_and_burst_spends_them():
    r, _ = step(request(state=radiant(power=46)), s.cast_skill())
    assert state(r).power == 0 and state(r).tactics == 4 and state(r).tactics_progress == pytest.approx(6)
    _, base = step(request(state=radiant()), s.cast_burst())
    r, burst = step(r, s.cast_burst())
    assert burst.damages[-1].non_critical == pytest.approx(base.damages[-1].non_critical * 1.4)
    assert state(r).tactics == 0
    r, _ = step(request(state=SandroneState(power=100)), s.cast_skill())
    assert state(r).tactics == 10
    assert not state(expire_sandrone(r, 'tactics')).tactics


# ---- 突破四与星烁修正 -----------------------------------------------------------------------

def test_a4_mastery_from_attack():
    r = request(attack=1500)
    mastery = {b.name: b for b in collect_character_buffs(r, 0)}['淑女的行事准则'].elemental_mastery
    assert mastery == pytest.approx(120)
    assert {b.name: b for b in collect_character_buffs(request(attack=3000), 0)}['淑女的行事准则'].elemental_mastery == 160
    assert not collect_character_buffs(request(ascension=3), 0)


def modifiers(r):
    damage = ReactionDamageRequest(reaction=Reaction.STELLAR_SWIRL, element='cryo', origin='indirect', contributors=[
        ReactionContributor(source_id=ID), ReactionContributor(source_id=KAZUHA)])
    mechanics.prepare_reaction_damage(r, damage, ActionEffects())
    return {c.source_id: c.modifiers[-1] for c in damage.contributors}


@pytest.mark.parametrize('cons,decoding,radiance', [(0, False, 'none'), (1, True, 'none'), (1, False, 'none'),
                                                    (6, True, 'stellar_swirl')])
def test_stellar_modifiers(cons, decoding, radiance):
    r = request(cons, attack=1800, state=SandroneState(decoding=decoding, radiance=radiance))
    mods = modifiers(r)
    attack = resolve_member_stats(r, 0)['attack']
    assert mods[KAZUHA].base_damage_bonus == pytest.approx(min(14, attack / 100 * .7) / 100)
    assert mods[KAZUHA].damage_bonus == pytest.approx(.3 if cons >= 1 and decoding else 0)
    assert mods[ID].elevation == pytest.approx(.2 if cons >= 6 and radiance != 'none' else 0)
    assert mods[KAZUHA].elevation == 0


# ---- 二命与四命 ---------------------------------------------------------------------------

def test_c2_beam_crit_damage_stacks():
    _, result = step(request(2, state=radiant()), s.cast_charged_attack())
    beams = [d for d in result.damages if isinstance(d, ReactionDamageResult)]
    crit = [d.contributions[0].crit_damage for d in beams]
    _, base = step(request(0, state=radiant()), s.cast_charged_attack())
    base_crit = [d.contributions[0].crit_damage for d in base.damages if isinstance(d, ReactionDamageResult)]
    assert [a - b for a, b in zip(crit, base_crit)][:3] == [pytest.approx(.6), pytest.approx(.8), pytest.approx(1.0)]  # 首道射线已叠 1 层


def test_c4_coordinated_attack_and_interval():
    r, result = step(request(4, state=radiant()), s.cast_skill())
    assert [f.skill.source.key for f in result.followups] == ['c4_swirl']
    _, again = step(r, s.cast_skill())
    assert not again.followups
    assert state(expire_sandrone(r, 'c4_icd')).c4_ready
    assert not step(request(3, state=radiant()), s.cast_skill())[1].followups


def test_state_roundtrip():
    st = SandroneState(power=55.5, overdrive=True, radiance='stellar_conduct', tactics=3, tactics_progress=4)
    assert SandroneState.model_validate_json(st.model_dump_json()) == st


# ---- 按帧战斗 ----------------------------------------------------------------------------

def battle(cons, steps):
    r = BattleRequest(party=[PartyMember(character=load_character('sandrone'), constellation=cons),
                             PartyMember(character=load_character('xingqiu'))],
                      rotations=[Rotation(steps=steps)], log_mode='full')
    return simulate_battle(r)


def act(action):
    return ActionCommand(action=action)


def test_battle_charged_attack_frames_and_duration():
    out = battle(0, [act('charged_attack'), Wait(frames=10)])
    assert out.completed, out.error
    beams = [e.frame for e in out.logs if e.kind == 'damage' and '冷凝射线' in e.details['skill']]
    first = 25 + 18
    assert beams == [first + 60 * n for n in (1, 2, 3)]
    end = next(e.frame for e in out.logs if e.kind == 'action_end' and e.details['action'] == 'charged_attack')
    assert end == first + 180 + 1 + 20


def test_battle_power_decays_after_decoding():
    out = battle(0, [act('charged_attack'), Wait(frames=300)])
    assert out.completed, out.error
    # 99 点，结束后每 30 帧降低 2.5 点，约 10 次。
    assert out.final_state['characters'][str(ID)]['power'] == pytest.approx(99 - 2.5 * 10, abs=2.5)
    off = battle(0, [act('charged_attack'), Swap(actor='xingqiu'), Wait(frames=300)])
    assert off.final_state['characters'][str(ID)]['power'] < out.final_state['characters'][str(ID)]['power'] - 40


def test_battle_overdrive_after_full_power():
    out = battle(0, [act('charged_attack'), act('normal'), act('charged_attack'), act('normal'),
                     act('charged_attack'), Wait(frames=30)])
    assert out.completed, out.error
    names = Counter(e.details['skill'] for e in out.logs if e.kind == 'damage')
    assert names['事象数式·自明演绎 · 功率过载时伤害'] >= 3
