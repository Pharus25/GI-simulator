"""白术：固定数据、游丝徵灵、无郤气护盾刷新、突破、命座与按帧战斗。"""
import json
import shutil
from pathlib import Path

import pytest
from enka.enums.gi import Element

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, Buff, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, calculate_action, load_character, simulate_battle)
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ShieldEvent
from gi_simulator.skills import collect_character_buffs
from gi_simulator.skills.baizhu import actions as bz
from gi_simulator.skills.baizhu import mechanics
from gi_simulator.skills.baizhu.definition import DEFINITION, MECHANISMS
from gi_simulator.skills.baizhu.models import BaizhuState
from gi_simulator.skills.baizhu.validation import validate_data

ID = 10000082
FIXTURES = Path(__file__).with_name('fixtures') / 'baizhu'
TALENTS = json.loads((FIXTURES / 'stats/talents.json').read_text())['baizhu']


def param(combat, name, level=10):
    return TALENTS[combat][name][level - 1]


def request(cons=0, *, hp=None):
    r = ActionRequest(action=bz.cast_skill(), party=[
        PartyMember(character=load_character('baizhu'), constellation=cons),
        PartyMember(character=load_character('nilou'))])
    if hp is not None:
        r.party[0].buffs.append(Buff(name='test HP', flat_hp=hp - resolve_member_stats(r, 0)['hp']))
    return r


def step(r, action, **kwargs):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': 0, 'active_index': 0, 'hit': True, **kwargs})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def test_fixture_validation_and_registration():
    validate_data(FIXTURES)
    registration = character_registration('baizhu')
    assert registration.energy_max == 80 and registration.constellation_id == 8201
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('key', [k for k, v in DEFINITION.components.items() if v.fixed_multiplier is None])
def test_components_from_pinned_fixture(key):
    combat, name, _, _ = DEFINITION.components[key].rule
    assert bz.damage(key, level=10).multiplier == pytest.approx(param(combat, name))


def test_validation_rejects_changed_assumptions(tmp_path):
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    path = tmp_path / 'ChineseSimplified/constellations/baizhu.json'
    data = json.loads(path.read_text())
    data['c4']['description'] = data['c4']['description'].replace('80点', '60点')
    path.write_text(json.dumps(data, ensure_ascii=False))
    with pytest.raises(ValueError, match='c4'):
        validate_data(tmp_path)


def test_skill_three_hits_and_party_heal():
    _, result = step(request(hp=40000), bz.cast_skill())
    assert len(result.damages) == 3 and len(result.healings) == 2
    expected = (param('combat2', 'param2') * 40000 + param('combat2', 'param3'))
    # 当前场上角色满血：突破一给草伤而非治疗加成。
    assert result.healings[0].healing.amount == pytest.approx(expected)


def spiritvein(r, tick):
    return calculate_action(r.model_copy(deep=True, update={'action': tick.followups[0].skill})).damages[0]


def test_burst_shield_refresh_heals_and_spiritvein():
    r, burst = step(request(4, hp=40000), bz.cast_burst())
    assert r.character_states[ID].pulse and burst.periodic_effects[0].effect_id == 'baizhu.shield'
    assert {e.effect_id for e in burst.applied_effects} == {'baizhu.c4'}
    r, tick = step(r, bz.cast_shield_tick())
    # 灵气脉是刷新后的追加攻击（按帧战斗 29 帧后命中），刷新本身只治疗。
    assert not tick.damages and [f.skill.source.key for f in tick.followups] == ['spiritvein']
    assert spiritvein(r, tick).breakdown.skill_multiplier == pytest.approx(param('combat3', 'param7', 13))  # 三命
    assert tick.healings and [e.effect_id for e in tick.applied_effects] == ['baizhu.a4']
    wood = tick.applied_effects[0].buff.reaction_modifiers
    assert wood[0].damage_bonus == pytest.approx(40 * .02) and wood[1].damage_bonus == pytest.approx(40 * .008)
    effects = mechanics.ActionEffects()
    mechanics.shield_event(r, effects, r.character_states[ID])
    assert isinstance(effects.emitted_events[0], ShieldEvent)


def test_a4_hp_cap_and_a1_dendro_bonus():
    r, _ = step(request(hp=80000), bz.cast_burst())
    _, tick = step(r, bz.cast_shield_tick())
    assert tick.applied_effects[0].buff.reaction_modifiers[0].damage_bonus == pytest.approx(50 * .02)
    names = {b.name: b for b in collect_character_buffs(request(), 0)}
    assert names['五运终天'].elemental_damage_bonus == {Element.DENDRO: pytest.approx(.25)}


def test_c2_splice_and_c6_flat():
    r, hit = step(request(2), bz.cast_skill())
    assert [f.skill.source.key for f in hit.followups] == ['c2_splice']
    assert not r.character_states[ID].c2_ready
    r6, _ = step(request(6, hp=40000), bz.cast_burst())
    r6, tick = step(r6, bz.cast_shield_tick())
    assert spiritvein(r6, tick).breakdown.additive_base_damage == pytest.approx(40000 * .08)


def test_state_roundtrip():
    s = BaizhuState(pulse=True, burst_level=13, c2_ready=False)
    assert BaizhuState.model_validate_json(s.model_dump_json()) == s


def test_battle_refresh_cadence_and_c1_charges():
    out = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('baizhu'), constellation=1), PartyMember(character=load_character('nilou'))],
        rotations=[Rotation(steps=[ActionCommand(action='burst'), ActionCommand(action='skill'), ActionCommand(action='skill'),
                                   Wait(frames=1000)])], log_mode='full'))
    assert out.completed, out.error
    veins = [e.frame for e in out.logs if e.kind == 'damage' and '灵气脉' in e.details['skill']]
    # 5 次刷新间隔 146 帧；最后一次是护盾持续 152 帧后到期。
    assert veins == [223 + 29 + 146 * i for i in range(5)] + [223 + 146 * 4 + 152 + 29]
