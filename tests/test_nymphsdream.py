"""水仙之梦：描述校验、二件套水伤、四件套镜中水仙（五种来源独立、在场、层数档位）与到期。"""
from pathlib import Path

import pytest
from enka.enums.gi import Element

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Wait,
                          apply_action_result, artifacts_from_stats, calculate_action, load_character,
                          simulate_battle)
from gi_simulator.data.upstream import read_json
from gi_simulator.engine.member_stats import collect_member_buffs
from gi_simulator.equipment.artifacts.nymphs_dream.definition import MECHANISMS
from gi_simulator.equipment.artifacts.nymphs_dream.mechanics import expire_nymphs_dream
from gi_simulator.equipment.artifacts.nymphs_dream.validation import validate_record
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.models.actions import HitContext
from gi_simulator.skills.tartaglia import actions as tg

FIXTURES = Path(__file__).with_name('fixtures') / 'artifacts'
MAIN = dict(sands='attack_percent', goblet='hydro_damage_bonus', circlet='crit_rate')
TARTAGLIA = 10000033
SOURCE = 'artifact:nymphsdream'


def build(pieces):
    return artifacts_from_stats(main_stats=MAIN, substats={}, sets={'nymphsdream': pieces} if pieces else {})


def request(pieces=4, *, active=0):
    return ActionRequest(action=tg.cast('normal_attack_1'), active_index=active, party=[
        PartyMember(character=load_character('tartaglia'), artifacts=build(pieces)),
        PartyMember(character=load_character('xiangling'))])


def step(r, action, **update):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': 0, **update})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def state(r):
    return r.equipment_states.get(TARTAGLIA, EquipmentState()).effect(SOURCE)


def nymph(r):
    return next(((b.attack_percent, b.elemental_damage_bonus[Element.HYDRO]) for b in collect_member_buffs(r, 0)
                 if b.name.startswith('水仙之梦·') and not b.name.endswith('件套')), (0, 0))


def test_registration_record_and_mechanisms():
    assert equipment_registration(SOURCE).identity == 15029
    validate_record(read_json('ChineseSimplified/artifacts/nymphsdream.json', FIXTURES))
    with pytest.raises(ValueError):
        validate_record({'effect2Pc': '获得15%水元素伤害加成。', 'effect4Pc': 'changed'})
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


def test_two_piece_hydro_bonus():
    two = [b for b in collect_member_buffs(request(2), 0) if Element.HYDRO in b.elemental_damage_bonus]
    none = [b for b in collect_member_buffs(request(0), 0) if Element.HYDRO in b.elemental_damage_bonus]
    assert sum(b.elemental_damage_bonus[Element.HYDRO] for b in two) - sum(
        b.elemental_damage_bonus[Element.HYDRO] for b in none) == pytest.approx(.15)


def test_sources_stack_independently_with_tiers():
    r, first = step(request(), tg.cast('normal_attack_1'))
    # 命中后才获得：本次命中不受益。
    assert not any(u.name.startswith('水仙之梦·') for u in first.damages[0].buff_usages)
    assert state(r).normal and nymph(r) == pytest.approx((.07, .04))
    r, _ = step(r, tg.cast('normal_attack_2'))
    assert state(r).stacks == 1  # 同一来源只刷新
    r, _ = step(r, tg.cast('charged_attack'))
    assert state(r).stacks == 2 and nymph(r) == pytest.approx((.16, .09))
    r, _ = step(r, tg.cast('burst'))
    assert state(r).stacks == 3 and nymph(r) == pytest.approx((.25, .15))
    r, _ = step(r, tg.cast('skill'))
    assert state(r).skill and state(r).stacks == 3  # 三层及以上同档
    r = expire_nymphs_dream(r, 'tartaglia', 'normal')
    r = expire_nymphs_dream(r, 'tartaglia', 'charged')
    assert not state(r).normal and nymph(r) == pytest.approx((.16, .09))


def test_non_triggers():
    r, _ = step(request(), tg.cast('normal_attack_1'), hit_contexts=[HitContext(hit=False)])
    assert state(r).stacks == 0
    r, _ = step(request(2), tg.cast('normal_attack_1'))
    assert state(r).stacks == 0
    off, _ = step(request(active=1), tg.cast('skill'))
    assert state(off).stacks == 0


def test_battle_independent_expiry():
    out = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('tartaglia'), artifacts=build(4)),
               PartyMember(character=load_character('xiangling'))],
        equipment_states={'tartaglia': {'energy': 60}},
        rotations=[Rotation(steps=[ActionCommand(action='normal_attack_1'), Wait(frames=120),
                                   ActionCommand(action='burst'), Wait(frames=600)])], log_mode='full'))
    assert out.completed, out.error
    starts = {e.details['key']: e.frame for e in out.logs if e.kind == 'state' and e.details['key'].startswith('nymphsdream.')}
    ends = {e.details['key']: e.frame for e in out.logs if e.kind == 'state_expire' and e.details['key'].startswith('nymphsdream.')}
    assert set(starts) == {'nymphsdream.normal', 'nymphsdream.burst'}
    assert all(ends[key] == starts[key] + 480 for key in starts)
