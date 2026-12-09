"""妮露：固定数据、翩转舞步、祷月、净天水环、金杯的丰馈与丰穰之核、命座与按帧战斗。"""
import json
import shutil
from pathlib import Path

import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, Buff, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, calculate_action, load_character, simulate_battle)
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.enums import Reaction
from gi_simulator.models.reactions import ReactionContributor, ReactionDamageRequest
from gi_simulator.skills import collect_character_buffs
from gi_simulator.skills.nilou import actions as ni
from gi_simulator.skills.nilou import mechanics
from gi_simulator.skills.nilou.definition import DEFINITION, MECHANISMS
from gi_simulator.skills.nilou.mechanics import expire_nilou, leave_field
from gi_simulator.skills.nilou.models import NilouState
from gi_simulator.skills.nilou.validation import validate_data

ID = 10000070
FIXTURES = Path(__file__).with_name('fixtures') / 'nilou'
TALENTS = json.loads((FIXTURES / 'stats/talents.json').read_text())['nilou']


def param(combat, name, level=10):
    return TALENTS[combat][name][level - 1]


def request(cons=0, *, party=('nahida',), hp=None):
    r = ActionRequest(action=ni.cast_skill(), party=[
        PartyMember(character=load_character('nilou'), constellation=cons),
        *(PartyMember(character=load_character(k)) for k in party)])
    if hp is not None:
        r.party[0].buffs.append(Buff(name='test HP', flat_hp=hp - resolve_member_stats(r, 0)['hp']))
    return r


def step(r, action, **kwargs):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': 0, 'active_index': 0, 'hit': True, **kwargs})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def state(r):
    return r.character_states[ID]


def run(r, *actions):
    results = []
    for action in actions:
        r, result = step(r, action)
        results.append(result)
    return r, results


def test_fixture_validation_and_registration():
    validate_data(FIXTURES)
    registration = character_registration('nilou')
    assert registration.energy_max == 70 and registration.constellation_id == 7001
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('key', [k for k, v in DEFINITION.components.items() if v.fixed_multiplier is None])
def test_components_from_pinned_fixture(key):
    combat, name, _, _ = DEFINITION.components[key].rule
    assert ni.damage(key, level=10).multiplier == pytest.approx(param(combat, name))


def test_validation_rejects_changed_assumptions(tmp_path):
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    path = tmp_path / 'ChineseSimplified/talents/nilou.json'
    data = json.loads(path.read_text())
    data['passive2']['description'] = data['passive2']['description'].replace('400%', '300%')
    path.write_text(json.dumps(data, ensure_ascii=False))
    with pytest.raises(ValueError, match='passive2'):
        validate_data(tmp_path)


def test_whirling_steps_end_in_aura_and_chalice():
    r, results = run(request(), ni.cast_skill(), ni.cast_whirl(1), ni.cast_whirl(2), ni.cast_whirl(3))
    s = state(r)
    assert not s.pirouette and s.aura and s.chalice and not s.prayer
    period, = results[-1].periodic_effects
    assert period.effect_id == 'nilou.aura' and period.duration == pytest.approx(param('combat2', 'param8'))
    assert results[-1].damages[0].breakdown.skill_multiplier == pytest.approx(param('combat2', 'param5'))
    with pytest.raises(ValueError, match='Next Nilou dance step'):
        run(request(), ni.cast_skill(), ni.cast_whirl(2))


def test_sword_dance_ends_in_prayer_and_cycles():
    r, _ = run(request(), ni.cast_skill(), ni.cast_dance(1), ni.cast_dance(2), ni.cast_dance(3))
    assert state(r).prayer and not state(r).pirouette and state(r).step == 0
    r, _ = run(r, ni.cast_dance(1))
    assert state(r).step == 1
    with pytest.raises(ValueError, match='Whirling'):
        step(r, ni.cast_whirl(2))
    assert not state(leave_field(r)).prayer


def test_chalice_needs_bloom_team():
    r, _ = run(request(party=('raidenshogun',)), ni.cast_skill(), ni.cast_whirl(1), ni.cast_whirl(2), ni.cast_whirl(3))
    assert not state(r).chalice
    assert mechanics.bloom_core_lifetime(r, ID) is None


def bountiful(r):
    damage = ReactionDamageRequest(reaction=Reaction.BLOOM, element='dendro', variant='bountiful',
                                   contributors=[ReactionContributor(source_id=ID)])
    mechanics.prepare_reaction_damage(r, damage, ActionEffects())
    return damage.contributors[0].modifiers


@pytest.mark.parametrize('hp,bonus', [(30000, 0), (50000, 1.8), (90000, 4)])
def test_bountiful_cores_and_a4(hp, bonus):
    r, _ = run(request(hp=hp), ni.cast_skill(), ni.cast_whirl(1), ni.cast_whirl(2), ni.cast_whirl(3))
    assert mechanics.bloom_core_lifetime(r, ID) == 25
    mods = bountiful(r)
    assert (mods[-1].damage_bonus if mods else 0) == pytest.approx(bonus)


@pytest.mark.parametrize('variant,chalice,triggered', [
    ('bountiful', True, True), (None, True, True), (None, False, False)])
def test_a1_mastery_from_any_core_hitting_the_party(variant, chalice, triggered):
    """gcsim：持有金杯的丰馈的角色受到草原核或丰穰之核爆炸（自伤）时全队精通 +100；金杯生效前生成的普通草原核也算。"""
    from types import SimpleNamespace
    r = request()
    r.character_states[ID] = NilouState(chalice=chalice)
    breakdown = SimpleNamespace(reaction=Reaction.BLOOM, variant=variant)
    mechanics.on_reaction_damage(r, SimpleNamespace(result=SimpleNamespace(breakdown=breakdown)), ActionEffects())
    assert state(r).bloom_mastery is triggered
    names = {b.name for b in collect_character_buffs(r, 0)}
    assert ('金杯的丰馈·元素精通' in names) is triggered


def test_c4_energy_and_burst_bonus():
    r, results = run(request(4), ni.cast_skill(), ni.cast_whirl(1), ni.cast_whirl(2), ni.cast_whirl(3))
    assert [e.amount for e in results[-1].energy_events if e.reason == '挽漪的节音'] == [15]
    assert '挽漪的节音' in {b.name for b in collect_character_buffs(r, 0)}
    assert not state(expire_nilou(r, 'c4')).c4_active


def test_burst_lingering_aeon_followup():
    _, burst = step(request(), ni.cast_burst())
    assert [f.skill.source.key for f in burst.followups] == ['lingering_aeon']


def test_c6_crit_from_hp():
    r = request(6, hp=40000)
    base = resolve_member_stats(request(5, hp=40000), 0)
    stats = resolve_member_stats(r, 0)
    assert stats['crit_rate'] - base['crit_rate'] == pytest.approx(.24)
    assert stats['crit_damage'] - base['crit_damage'] == pytest.approx(.48)


def test_state_roundtrip():
    s = NilouState(pirouette=True, step=2, prayer=False, aura=True, chalice=True)
    assert NilouState.model_validate_json(s.model_dump_json()) == s


def test_battle_bountiful_cores_burst_quickly():
    steps = [Swap(actor='nahida'), ActionCommand(action='skill'), Swap(actor='nilou'),
             *[ActionCommand(action='skill') for _ in range(4)], Wait(frames=400)]
    out = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character(k)) for k in ('nilou', 'nahida', 'sangonomiyakokomi')],
        rotations=[Rotation(steps=steps)], log_mode='full'))
    assert out.completed, out.error
    cores = [e for e in out.logs if e.kind == 'reaction_construct' and e.details.get('construct') == 'dendro_core'
             and e.details.get('operation') == 'create']
    assert any(e.details['expires'] - e.frame == 25 for e in cores)
    ticks = [e.frame for e in out.logs if e.kind == 'damage' and e.details['skill'] == '净天水环']
    assert ticks[1] - ticks[0] == 30
