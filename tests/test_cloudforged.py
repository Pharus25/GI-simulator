"""筑云：元素能量减少后叠层提升元素精通（爆发消耗与能量扣除都算，能量为 0 时不算）。"""
from copy import deepcopy

import pytest

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    EquipmentState,
    PartyMember,
    Rotation,
    Swap,
    Wait,
    artifacts_from_stats,
    load_character,
    load_weapon,
    simulate_battle,
)
from gi_simulator.catalog.characters import BENNETT, YOIMIYA
from gi_simulator.data.weapons import read_weapon_data
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.equipment.weapons.cloudforged.mechanics import expire_cloudforged, gain_cloudforged_stack
from gi_simulator.extensions.registry import equipment, resolve
from gi_simulator.models.weapons import WeaponBuild
from gi_simulator.skills.yoimiya.definition import DEFINITION as YOIMIYA_DEF

KEY = 'cloudforged'
SHIMENAWA = '追忆之注连'
MAIN = dict(sands='attack_percent', goblet='pyro_damage_bonus', circlet='crit_damage')


def test_refinement_parameters_summary_and_mechanisms():
    reg = equipment()[f'weapon:{KEY}']
    validator = resolve(reg.passive_validator)
    record, *_ = read_weapon_data(KEY)
    assert validator(record['r1'], 1) == [40.0]
    assert validator(record['r5'], 5) == [80.0]
    assert resolve(reg.summary_builder)([40.0]) == {
        'elemental_mastery_per_stack': 40.0, 'max_stacks': 2, 'duration': 18}
    mechanisms = resolve(reg.mechanisms_loader)
    assert [m['id'] for m in mechanisms] == ['weapon:cloudforged.stacks', 'weapon:cloudforged.expiry']
    for mechanism in mechanisms:
        assert callable(resolve(mechanism['implementation']))
    tampered = deepcopy(record['r1'])
    tampered['description'] = '已篡改描述'
    with pytest.raises(ValueError):
        validator(tampered, 1)


@pytest.mark.parametrize(('refinement', 'per_stack'), [(1, 40.0), (5, 80.0)])
def test_explicit_stacks_cap_at_two_and_expire(refinement, per_stack):
    request = ActionRequest(
        party=[PartyMember(character=load_character(YOIMIYA.key), weapon=load_weapon(KEY, refinement=refinement))],
        action=YOIMIYA_DEF.action('normal_attack_1'),
    )
    holder = YOIMIYA.character_id
    base = resolve_member_stats(request, 0)['elemental_mastery']

    one = gain_cloudforged_stack(request, holder)
    assert resolve_member_stats(one, 0)['elemental_mastery'] == pytest.approx(base + per_stack)
    two = gain_cloudforged_stack(one, holder)
    assert resolve_member_stats(two, 0)['elemental_mastery'] == pytest.approx(base + 2 * per_stack)
    three = gain_cloudforged_stack(two, holder)
    assert three.equipment_states[holder].effect('weapon:cloudforged').stacks == 2
    assert resolve_member_stats(three, 0)['elemental_mastery'] == pytest.approx(base + 2 * per_stack)
    assert resolve_member_stats(expire_cloudforged(three, holder), 0)['elemental_mastery'] == pytest.approx(base)


def _party():
    return [
        PartyMember(character=load_character(YOIMIYA.key), weapon=WeaponBuild(key=KEY, refinement=1),
                    artifacts=artifacts_from_stats(main_stats=MAIN, substats={},
                                                   sets={'shimenawasreminiscence': 4})),
        PartyMember(character=load_character(BENNETT.key)),
    ]


def test_battle_drain_and_burst_cost_stack_teammate_burst_does_not():
    out = simulate_battle(BattleRequest(
        party=_party(), damage_mode='expected', log_mode='full', ignore_burst_energy=True,
        rotations=[Rotation(steps=[
            Swap(actor='bennett'),
            ActionCommand(actor='bennett', action='burst'),
            Swap(actor='yoimiya'),
            ActionCommand(actor='yoimiya', action='skill'),
            ActionCommand(actor='yoimiya', action='burst'),
            Wait(frames=1200),
        ])],
    ))
    assert out.completed, out.error
    holder = YOIMIYA.character_id
    losses = [e for e in out.logs if e.kind == 'energy' and e.details['after'] < e.details['before']]
    assert [(e.actor, e.details['reason']) for e in losses] == [
        (BENNETT.character_id, 'burst_cost'), (holder, SHIMENAWA), (holder, 'burst_cost')]
    gains = [e for e in out.logs if e.kind == 'weapon_effect' and e.details.get('effect') == 'cloudforged.gain_stack']
    assert [(e.frame, e.details['stacks']) for e in gains] == [(losses[1].frame, 1), (losses[2].frame, 2)]
    expiries = [e.frame for e in out.logs if e.kind == 'state_expire' and e.details.get('key') == 'cloudforged.stacks']
    assert expiries == [losses[2].frame + 18 * 60]


def test_battle_burst_at_zero_energy_does_not_stack():
    out = simulate_battle(BattleRequest(
        party=_party()[:1], damage_mode='expected', log_mode='full', ignore_burst_energy=True,
        equipment_states={YOIMIYA.character_id: EquipmentState(energy=0)},
        rotations=[Rotation(steps=[ActionCommand(action='burst'), Wait(frames=60)])],
    ))
    assert out.completed, out.error
    costs = [e for e in out.logs if e.kind == 'energy' and e.details['reason'] == 'burst_cost']
    assert [(e.details['before'], e.details['after']) for e in costs] == [(0, 0)]
    assert [e for e in out.logs if e.kind == 'weapon_effect' and e.details.get('effect') == 'cloudforged.gain_stack'] == []
