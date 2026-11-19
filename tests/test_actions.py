import copy

import pytest
from enka.enums.gi import Element, FightPropType
from enka.models.gi import FightProp
from pydantic import ValidationError

from gi_simulator import (
    ActionRequest, AppliedEffect, Buff, Healing, HealingRequest,
    PartyMember, SimulationRequest, Skill, active_buffs, apply_effects,
    calculate_action, calculate_damage, calculate_healing,
)
from gi_simulator.skills.escoffier import actions as escoffier
from gi_simulator.data.upstream import read_json
from enka_helpers import make_character


def character(identity, element=Element.CRYO, ascension=6, **stats):
    char = make_character(element=element, **stats)
    char.id = identity
    char.ascension = ascension
    return char


def request(action=None, elements=(Element.CRYO,), ascension=6, hit=True):
    members = [PartyMember(character=character(10000112, elements[0], ascension))]
    members.extend(PartyMember(character=character(i + 2, element))
                   for i, element in enumerate(elements[1:]))
    return ActionRequest(action=action or escoffier.cast_burst(), party=members, hit=hit)


@pytest.mark.parametrize('level', [1, 10, 15])
def test_burst_uses_upstream_values_and_preserves_damage(level):
    req = request(escoffier.cast_burst(level=level), (Element.CRYO, Element.HYDRO))
    result = calculate_action(req)
    params = read_json('stats/talents.json')['escoffier']['combat3']
    expected = 100 * params['param2'][level - 1] + params['param3'][level - 1]
    assert [h.target_index for h in result.healings] == [0, 1]
    assert [h.healing.amount for h in result.healings] == pytest.approx([expected, expected])
    assert result.damages == [calculate_damage(SimulationRequest(
        character=req.party[0].character, skill=escoffier.burst(level=level), enemy=req.enemy,
    ))]


@pytest.mark.parametrize('count,amount', [(1, .05), (2, .10), (3, .15), (4, .55)])
def test_shred_counts_only_hydro_and_cryo_including_caster(count, amount):
    elements = (Element.CRYO,) + (Element.HYDRO,) * (count - 1) + (Element.PYRO,) * (4 - count)
    result = calculate_action(request(elements=elements))
    effect, = result.applied_effects
    assert effect.buff.elemental_resistance_shred == {Element.CRYO: amount, Element.HYDRO: amount}
    assert effect.duration == 12
    assert effect.source_id == 10000112 and effect.target == 'enemy'


@pytest.mark.parametrize('ascension,periodic,shred', [(0, False, False), (1, True, False), (3, True, False), (4, True, True)])
def test_ascension_unlocks(ascension, periodic, shred):
    result = calculate_action(request(ascension=ascension))
    assert bool(result.periodic_effects) == periodic
    assert bool(result.applied_effects) == shred
    assert len(result.healings) == 1


def test_missing_hit_still_heals_and_starts_recovery():
    result = calculate_action(request(hit=False))
    assert not result.damages and not result.applied_effects
    assert result.healings
    periodic, = result.periodic_effects
    assert (periodic.interval, periodic.duration, periodic.target) == (1, 9, 'active')


def test_skill_followup_and_refresh_on_hit():
    req = request(escoffier.cast_skill())
    result = calculate_action(req)
    assert len(result.damages) == 1 and not result.healings
    periodic, = result.periodic_effects
    assert periodic.duration == 20 and periodic.action == escoffier.cast_skill_tick()
    req = apply_effects(req, result.applied_effects)
    req.action = periodic.action
    followup = calculate_action(req)
    assert len(followup.damages) == 1 and len(followup.applied_effects) == 1
    assert not followup.periodic_effects
    req.hit = False
    missed = calculate_action(req)
    assert not missed.damages and not missed.applied_effects


@pytest.mark.parametrize('element,affected', [(Element.CRYO, True), (Element.HYDRO, True), (Element.PYRO, False), (Element.NONE, False)])
def test_shred_is_element_specific_in_existing_damage_api(element, affected):
    effect = calculate_action(request(elements=(Element.CRYO,) * 4)).applied_effects[0]
    req = SimulationRequest(character=character(1), skill=Skill(name='Hit', element=element, multiplier=100))
    before = calculate_damage(req)
    req.buffs = [effect.buff]
    after = calculate_damage(req)
    if affected:
        assert after.breakdown.resistance_multiplier == pytest.approx(1.225)
        assert after.non_critical > before.non_critical
    else:
        assert after == before


def test_effects_are_applied_explicitly_refreshed_and_do_not_mutate():
    req = request(elements=(Element.CRYO,) * 4)
    req.party[0].buffs = [Buff(name='A', flat_attack=30)]
    original = copy.deepcopy(req)
    initial = calculate_action(req)
    assert req == original
    updated = apply_effects(req, initial.applied_effects)
    again = apply_effects(updated, initial.applied_effects)
    assert len(again.enemy_buffs) == 1
    assert req == original
    assert calculate_action(again).damages == calculate_action(updated).damages
    assert calculate_action(updated).damages[0].non_critical > initial.damages[0].non_critical
    again.enemy_buffs[0].buff.name = 'Changed copy'
    assert updated.enemy_buffs[0].buff.name != 'Changed copy'
    assert initial.applied_effects[0].buff.name != 'Changed copy'


def test_member_effects_refresh_by_identity_and_plain_buffs_still_stack():
    req = request()
    req.party[0].buffs = [Buff(name='same', flat_attack=10), Buff(name='same', flat_attack=10)]
    effect = AppliedEffect(effect_id='test', source_id=10000112, target='member', target_index=0,
                           duration=5, buff=Buff(name='same', flat_attack=20))
    updated = apply_effects(req, [effect])
    replacement = effect.model_copy(update={'duration': 10, 'buff': Buff(name='same', flat_attack=50)})
    updated = apply_effects(updated, [replacement])
    assert len(updated.party[0].buffs) == 3
    assert updated.party[0].buffs[-1].duration == 10
    assert sum(b.flat_attack for b in active_buffs(updated.party[0].buffs)) == 70
    assert len(req.party[0].buffs) == 2
    assert sum(b.flat_attack for b in active_buffs([effect, replacement])) == 50


def test_recovery_heals_current_active_once_with_current_caster_buffs():
    req = request(escoffier.recovery_tick(), (Element.CRYO, Element.HYDRO))
    req.active_index = 1
    req.party[0].buffs = [Buff(name='Attack', flat_attack=100)]
    first = calculate_action(req)
    healing, = first.healings
    assert healing.target_index == 1
    assert healing.healing.amount == pytest.approx(200 * 1.3824)
    assert not first.damages and not first.applied_effects and not first.periodic_effects
    req.party[0].buffs = []
    req.active_index = 0
    second = calculate_action(req)
    assert second.healings[0].target_index == 0
    assert second.healings[0].healing.amount == pytest.approx(100 * 1.3824)
    with pytest.raises(ValueError, match='ascension'):
        calculate_action(request(escoffier.recovery_tick(), ascension=0))


def test_healing_uses_caster_and_recipient_bonuses_but_not_damage_modifiers():
    caster = character(10000112, base_attack=100)
    target = character(2)
    for char, prop, value in [(caster, FightPropType.FIGHT_PROP_HEAL_ADD, .1),
                              (target, FightPropType.FIGHT_PROP_HEALED_ADD, .2)]:
        char.stats[prop] = FightProp(type=prop, value=value)
    result = calculate_healing(HealingRequest(
        caster=caster, target=target, healing=Healing(name='Heal', multiplier=200, flat=50),
        caster_buffs=[Buff(name='Source', attack_percent=20, flat_attack=30, healing_bonus=20,
                           crit_rate=100, crit_damage=300, damage_bonus=500, resistance_shred=90)],
        target_buffs=[Buff(name='Target', incoming_healing_bonus=10, healing_bonus=999, flat_attack=999)],
    ))
    assert result.scaling_stat_value == 150
    assert result.amount == pytest.approx((150 * 2 + 50) * (1 + .1 + .2 + .2 + .1))


def test_party_healing_applies_each_targets_incoming_bonus():
    req = request(elements=(Element.CRYO, Element.HYDRO))
    req.party[1].buffs = [Buff(name='Incoming', incoming_healing_bonus=50)]
    result = calculate_action(req)
    assert result.healings[1].healing.amount == pytest.approx(result.healings[0].healing.amount * 1.5)


@pytest.mark.parametrize('level', [0, 16, True, 1.5])
def test_invalid_action_level(level):
    with pytest.raises(ValidationError):
        escoffier.cast_burst(level=level)


def test_invalid_contexts_and_actions_are_rejected():
    req = request()
    with pytest.raises(ValidationError, match='duplicate'):
        ActionRequest(action=req.action, party=req.party * 2)
    for bad_index in [-1, 1]:
        with pytest.raises(ValidationError):
            ActionRequest(action=req.action, party=req.party, caster_index=bad_index)
        with pytest.raises(ValidationError):
            ActionRequest(action=req.action, party=req.party, active_index=bad_index)
    with pytest.raises(ValidationError):
        ActionRequest(action=req.action, party=[])
    with pytest.raises(ValidationError):
        request(elements=(Element.CRYO,) * 5)
    with pytest.raises(ValidationError, match='caster'):
        ActionRequest(action=req.action, party=[PartyMember(character=character(3))])
    req.party.append(req.party[0])
    with pytest.raises(ValueError, match='duplicate'):
        calculate_action(req)
    req = request()
    req.action.key = 'unknown'
    with pytest.raises(ValueError, match='Unsupported'):
        calculate_action(req)


BASIC_ATTACKS = [
    (escoffier.cast_normal_attack_1, (escoffier.normal_attack_1,)),
    (escoffier.cast_normal_attack_2, (escoffier.normal_attack_2,)),
    (escoffier.cast_normal_attack_3, (escoffier.normal_attack_3_hit_1, escoffier.normal_attack_3_hit_2)),
    (escoffier.cast_charged_attack, (escoffier.charged_attack,)),
    (escoffier.cast_plunge_collision, (escoffier.plunge_collision,)),
    (escoffier.cast_low_plunge, (escoffier.low_plunge,)),
    (escoffier.cast_high_plunge, (escoffier.high_plunge,)),
]


@pytest.mark.parametrize('factory,components', BASIC_ATTACKS)
@pytest.mark.parametrize('level', [1, 10, 15])
def test_basic_actions_match_individual_hits_and_do_not_trigger_talents(factory, components, level):
    req = request(factory(level=level), elements=(Element.CRYO,) * 4)
    req.party[0].buffs = [Buff(name='Attack', flat_attack=100)]
    # Existing effects apply to calculations, but basic attacks must not refresh them.
    req.enemy_buffs = [Buff(name='Physical shred', elemental_resistance_shred={Element.NONE: 20})]
    before = copy.deepcopy(req)
    result = calculate_action(req)
    assert result.damages == [calculate_damage(SimulationRequest(
        character=req.party[0].character, skill=component(level=level),
        buffs=[*req.party[0].buffs, *req.enemy_buffs], enemy=req.enemy,
    )) for component in components]
    assert not result.healings and not result.applied_effects and not result.periodic_effects
    assert req == before


@pytest.mark.parametrize('factory,components', BASIC_ATTACKS)
def test_basic_action_miss_suppresses_all_hits(factory, components):
    result = calculate_action(request(factory(), hit=False))
    assert not result.damages and not result.applied_effects


def test_action_prints_current_buffs_and_defers_new_effects(capsys):
    req = request()
    req.party[0].buffs = [Buff(name='攻击测试', attack_percent=20)]
    result = calculate_action(req, print_buffs=True)
    output = capsys.readouterr().out
    assert '攻击测试（attack_percent=20%）' in output
    assert all(line in output for line in result.buff_log)
    shred = result.applied_effects[0].buff.name
    assert all(shred not in line for line in result.buff_log if line.startswith(('伤害段', '治疗「')))
    assert any(shred in line for line in result.buff_log if line.startswith('新增效果'))
    calculate_action(apply_effects(req, result.applied_effects), print_buffs=True)
    assert shred in capsys.readouterr().out


def test_action_buff_log_filters_components_and_can_be_silent(capsys):
    req = request(elements=(Element.CRYO, Element.HYDRO))
    req.party[0].buffs = [
        Buff(name='普攻专用', damage_types=['normal'], damage_bonus=50),
        Buff(name='火伤专用', elemental_damage_bonus={'pyro': 50}),
        Buff(name='治疗专用', healing_bonus=20),
    ]
    req.party[1].buffs = [Buff(name='目标受治疗', incoming_healing_bonus=10)]
    result = calculate_action(req)
    assert capsys.readouterr().out == ''
    assert '普攻专用' not in '\n'.join(result.buff_log)
    assert '火伤专用' not in '\n'.join(result.buff_log)
    assert '治疗专用' not in result.buff_log[0]
    assert '治疗专用' in result.buff_log[1]
    assert '目标受治疗' not in result.buff_log[1]
    assert '目标受治疗' in result.buff_log[2]


def test_missed_action_does_not_log_damage_buffs():
    req = request(hit=False)
    req.enemy_buffs = [Buff(name='敌人减抗', resistance_shred=20)]
    result = calculate_action(req, print_buffs=False)
    assert all('伤害段' not in line and '敌人减抗' not in line for line in result.buff_log)


def test_arkhe_action_is_skill_damage_and_applies_shred():
    req = request(escoffier.cast_arkhe(), (Element.CRYO, Element.HYDRO))
    result = calculate_action(req)
    assert result.damages == [calculate_damage(SimulationRequest(
        character=req.party[0].character, skill=escoffier.arkhe(level=10), enemy=req.enemy,
    ))]
    effect, = result.applied_effects
    assert effect.effect_id == 'escoffier.inspiration'


def test_explicit_energy_is_capped_by_registration():
    from gi_simulator import EquipmentState
    req = request()
    req.equipment_states[10000112] = EquipmentState(energy=60)
    calculate_action(req)
    req.equipment_states[10000112] = EquipmentState(energy=61)
    with pytest.raises(ValueError, match='maximum 60'):
        calculate_action(req)
