"""那维莱特：固定数据、衡平推裁与源水之滴、生命值消耗、灵息之刺、遗龙之荣、突破四与按帧战斗。"""
import json
import shutil
from pathlib import Path

import pytest
from enka.enums.gi import Element

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, calculate_action, load_character, simulate_battle)
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent
from gi_simulator.models.health import HealthState
from gi_simulator.skills import collect_character_buffs
from gi_simulator.skills.neuvillette import actions as nv
from gi_simulator.skills.neuvillette import mechanics
from gi_simulator.skills.neuvillette.definition import DEFINITION, MECHANISMS
from gi_simulator.skills.neuvillette.mechanics import expire_neuvillette
from gi_simulator.skills.neuvillette.models import NeuvilletteState
from gi_simulator.skills.neuvillette.validation import validate_data

ID = 10000087
FIXTURES = Path(__file__).with_name('fixtures') / 'neuvillette'
TALENTS = json.loads((FIXTURES / 'stats/talents.json').read_text())['neuvillette']


def param(combat, name, level=10):
    return TALENTS[combat][name][level - 1]


def request(cons=0, *, ratio=None):
    r = ActionRequest(action=nv.cast_skill(), party=[
        PartyMember(character=load_character('neuvillette'), constellation=cons),
        PartyMember(character=load_character('xingqiu'))])
    if ratio is not None:
        for i, m in enumerate(r.party):
            hp = resolve_member_stats(r, i)['hp']
            r.health_states[m.character.id] = HealthState(current=hp * (ratio if i == 0 else 1), maximum=hp)
    return r


def step(r, action, **kwargs):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': 0, 'active_index': 0, 'hit': True, **kwargs})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def state(r):
    return r.character_states[ID]


def test_fixture_validation_and_registration():
    validate_data(FIXTURES)
    registration = character_registration('neuvillette')
    assert registration.energy_max == 70 and registration.constellation_id == 8701
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('key', list(DEFINITION.components))
def test_components_from_pinned_fixture(key):
    combat, name, _, _ = DEFINITION.components[key].rule
    assert nv.damage(key, level=10).multiplier == pytest.approx(param(combat, name))


def test_validation_rejects_changed_assumptions(tmp_path):
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    path = tmp_path / 'ChineseSimplified/talents/neuvillette.json'
    data = json.loads(path.read_text())
    data['passive2']['description'] = data['passive2']['description'].replace('0.6%', '0.5%')
    path.write_text(json.dumps(data, ensure_ascii=False))
    with pytest.raises(ValueError, match='passive2'):
        validate_data(tmp_path)


def test_skill_droplets_thorn_and_judgment_pickup():
    r, skill = step(request(), nv.cast_skill())
    assert len(skill.damages) == 2 and state(r).droplets == 3 and not state(r).thorn_ready
    _, again = step(r, nv.cast_skill())
    assert len(again.damages) == 1
    r, burst = step(r, nv.cast_burst())
    assert state(r).droplets == 9
    r, judgment = step(r, nv.cast_judgment())
    assert len(judgment.damages) == 8 and len(judgment.healings) == 3 and state(r).droplets == 6
    assert judgment.damages[0].breakdown.scaling_stat.value == 'hp'
    assert state(expire_neuvillette(r, 'droplets')).droplets == 0


@pytest.mark.parametrize('ratio,drained', [(1, True), (.5, False)])
def test_judgment_drain(ratio, drained):
    r = request(ratio=ratio)
    r.character_states[ID] = NeuvilletteState()
    before = r.health_states[ID].current
    r, _ = step(r, nv.cast_drain())
    hp = r.health_states[ID].maximum
    assert before - r.health_states[ID].current == pytest.approx(hp * .08 if drained else 0)


def glory(r, reaction, elements):
    effects = ActionEffects()
    mechanics.on_event(r, ReactionEvent(source_id=10000025, reaction=reaction, elements=elements), effects)
    return effects


def test_a1_glory_stacks_and_c2():
    r, _ = step(request(2), nv.cast_skill())
    glory(r, Reaction.VAPORIZE, ['hydro', 'pyro'])
    glory(r, Reaction.SWIRL, ['anemo', 'hydro'])
    glory(r, Reaction.SWIRL, ['anemo', 'pyro'])  # 非水元素扩散不计
    assert state(r).glory == ['swirl_hydro', 'vaporize']
    _, hit = step(r, nv.cast_judgment())
    _, plain = step(request(2), nv.cast_judgment())
    ratio = hit.damages[0].non_critical / plain.damages[0].non_critical
    assert ratio == pytest.approx(1.6 / 1.1)  # 二命已含一命的常驻一层：3 层对 1 层
    assert hit.damages[0].effective_crit_damage - plain.damages[0].effective_crit_damage == pytest.approx(.28)
    assert state(expire_neuvillette(r, 'glory_vaporize')).glory == ['swirl_hydro']


@pytest.mark.parametrize('ratio,bonus', [(1, .3), (.6, .18), (.3, 0)])
def test_a4_hydro_bonus_from_hp(ratio, bonus):
    r = request(ratio=ratio)
    r.character_states[ID] = NeuvilletteState()
    buffs = [b for b in collect_character_buffs(r, 0) if b.name == '至高仲裁的纪律']
    assert (buffs[0].elemental_damage_bonus[Element.HYDRO] if buffs else 0) == pytest.approx(bonus)


def test_state_roundtrip():
    s = NeuvilletteState(droplets=4, glory=['bloom', 'vaporize'], thorn_ready=False)
    assert NeuvilletteState.model_validate_json(s.model_dump_json()) == s


# ---- 按帧战斗 ----------------------------------------------------------------------------

def battle(steps):
    return simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('neuvillette')), PartyMember(character=load_character('xingqiu'))],
        rotations=[Rotation(steps=steps)], log_mode='full', seed=1))


@pytest.mark.parametrize('prefix,start', [([], 14 + 3 + 209), ([ActionCommand(action='skill')], 3 + 0)])
def test_battle_judgment_frames_by_droplets(prefix, start):
    out = battle([*prefix, ActionCommand(action='charged_attack'), Wait(frames=30)])
    assert out.completed, out.error
    cast = [e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'] == 'charged_attack'][0]
    ticks = [e.frame - cast for e in out.logs if e.kind == 'damage' and '衡平推裁' in e.details['skill']]
    assert ticks == [start + t for t in (6, 28, 53, 78, 103, 128, 153, 173)]
    drains = [e for e in out.logs if e.kind == 'action_start' and e.details['action'] == 'judgment_drain']
    assert len(drains) == 5
    heals = [e for e in out.logs if e.kind == 'action_start' and e.details['action'] == 'droplet_heal']
    assert len(heals) == (3 if prefix else 0)
    hp = out.final_state['health'][str(ID)]
    assert hp['current'] < hp['maximum']


def test_judgment_ticks_param():
    r, result = step(request(), nv.cast_judgment(ticks=3))
    assert len(result.damages) == 3
    r, result = step(request(), nv.cast_judgment(ticks=0))
    assert len(result.damages) == 1


def test_battle_judgment_ticks_early_end_and_drain_cutoff():
    def frames(out, action):
        return [e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'] == action]
    out = battle([ActionCommand(action='skill'), ActionCommand(action='charged_attack[ticks=3]'),
                  ActionCommand(action='dash'), ActionCommand(action='charged_attack'), Wait(frames=30)])
    assert out.completed, out.error
    # gcsim：第 21 帧施放，第 24 帧开始，3 次结算（第 30、52、77 帧）后在第 77 帧接冲刺；那维莱特冲刺 19 帧。
    ticks = [e.frame for e in out.logs if e.kind == 'damage' and '衡平推裁' in e.details['skill']]
    assert ticks[:3] == [30, 52, 77] and frames(out, 'dash') == [77] and frames(out, 'charged_attack')[1] == 96
    # 提前结束后生命值消耗照常进行，直到第 96 帧施放下一次衡平推裁（第 64、94 帧两次），之后为新一次的 5 次。
    assert frames(out, 'judgment_drain') == [64, 94, *range(362, 483, 30)]
    for steps in ([ActionCommand(action='normal')], [Swap(actor='xingqiu')], [Wait(frames=10), ActionCommand(action='normal')]):
        bad = battle([ActionCommand(action='skill'), ActionCommand(action='charged_attack[ticks=2]'), *steps])
        assert not bad.completed and 'ended early by ticks' in bad.error
