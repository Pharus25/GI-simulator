"""Fixed numerical references and exact contributor ranking, independent of gauges."""
import random
import pytest
from pydantic import ValidationError
from gi_simulator import (Reaction as R, ReactionContributor, ReactionModifier, ReactionDamageRequest,
    Buff, Skill, SimulationRequest, Enemy, calculate_damage, calculate_reaction_damage)
from gi_simulator.engine.reactions import roll_reaction_damage, crystallize_shield
from enka_helpers import make_character

A, B = 10000089, 10000112


@pytest.mark.parametrize('reaction,element,expected', [
    (R.OVERLOADED, 'pyro', 3580.9624125), (R.ELECTRO_CHARGED, 'electro', 2604.3363),
    (R.SUPERCONDUCT, 'cryo', 1953.252225), (R.SWIRL, 'hydro', 781.30089),
    (R.BURNING, 'pyro', 325.5420375), (R.BLOOM, 'dendro', 2604.3363),
    (R.BURGEON, 'dendro', 3906.50445), (R.HYPERBLOOM, 'dendro', 3906.50445),
    (R.SHATTER, 'none', 3906.50445),
])
def test_transformative_fixed_values(reaction, element, expected):
    result = calculate_reaction_damage(ReactionDamageRequest(reaction=reaction, element=element,
        contributors=[ReactionContributor(source_id=A, crit_rate=1, crit_damage=10)]))
    assert result.non_critical == pytest.approx(expected)
    assert result.expected == result.non_critical
    assert result.effective_crit_rate == 0


@pytest.mark.parametrize('resistance,multiplier', [(-.4, 1.2), (0, 1), (.1, .9), (.75, .25), (1, .2)])
def test_shared_resistance_and_mastery(resistance, multiplier):
    result = calculate_reaction_damage(ReactionDamageRequest(reaction=R.BLOOM, element='dendro',
        contributors=[ReactionContributor(source_id=A, level=1, mastery=200, resistance=resistance,
            modifiers=[ReactionModifier(reactions={R.BLOOM}, damage_bonus=20)])]))
    assert result.non_critical == pytest.approx(91.13376276363637 * multiplier)


@pytest.mark.parametrize('reaction,element,addition', [
    (R.AGGRAVATE, 'electro', 2852.3683285714284),
    (R.SPREAD, 'dendro', 3100.400357142857),
])
def test_additive_enters_regular_skill_formula(reaction, element, addition):
    request = SimulationRequest(character=make_character(elemental_mastery=200, crit_rate=.5, crit_damage=1),
        skill=Skill(name='additive', element=element, multiplier=100), additive_base_damage=50,
        enemy=Enemy(level=90, resistance=10), reaction=reaction,
        buffs=[Buff(name='ordinary bonus', damage_bonus=100)])
    result = calculate_damage(request)
    assert result.breakdown.additive_reaction_damage == pytest.approx(addition)
    assert result.non_critical == pytest.approx((150 + addition) * .9)
    assert result.expected == pytest.approx(result.non_critical * 1.5)


@pytest.mark.parametrize('reaction,element,coefficient', [
    (R.LUNAR_CHARGED, 'electro', 3), (R.LUNAR_BLOOM, 'dendro', 1),
    (R.LUNAR_CRYSTALLIZE, 'geo', 1.6), (R.STELLAR_CONDUCT, 'cryo', 1),
    (R.STELLAR_SWIRL, 'anemo', 1),
])
def test_direct_special_damage_stat_base_not_level(reaction, element, coefficient):
    damage = ReactionDamageRequest(reaction=reaction, element=element, origin='direct', contributors=[
        ReactionContributor(source_id=A, base_damage=1000, mastery=2000, resistance=0,
            crit_rate=.5, crit_damage=1, modifiers=[ReactionModifier(base_damage_bonus=20, damage_bonus=50,
                additive_base_damage=100, elevation=25)])])
    result = calculate_reaction_damage(damage)
    expected = (5400 * coefficient + 100) * 1.25
    assert result.non_critical == expected
    assert result.expected == expected * 1.5
    damage.contributors[0].level = 1
    assert calculate_reaction_damage(damage).non_critical == expected


def ranked_request():
    return ReactionDamageRequest(reaction=R.LUNAR_CHARGED, element='electro', coefficient=0, contributors=[
        ReactionContributor(source_id=A, crit_rate=.5, crit_damage=1, resistance=0,
            modifiers=[ReactionModifier(additive_base_damage=100)]),
        ReactionContributor(source_id=B, crit_rate=.5, crit_damage=1, resistance=0,
            modifiers=[ReactionModifier(additive_base_damage=110)]),
    ])


def test_rank_after_crit_exact_expectation_and_realized_attribution():
    result = calculate_reaction_damage(ranked_request())
    # Four equally likely totals: 96, 153, 162, 192. Ranking averages gives 144.
    assert result.expected == 150.75
    assert result.non_critical == 96
    assert result.critical == 192
    assert result.effective_crit_rate == .75
    class Draws:
        def __init__(self): self.values = iter((.4, .6))
        def random(self): return next(self.values)
    actual = roll_reaction_damage(result, Draws())
    assert actual.amount == 153
    assert actual.attribution == {A: 120, B: 33}
    assert actual.critical_hit
    assert result.amount is None  # pure expectation remains untouched


def test_missing_contributors_not_renormalized_and_seed_stable():
    request = ranked_request()
    request.contributors.pop()
    result = calculate_reaction_damage(request)
    assert result.non_critical == 60
    assert result.expected == 90
    assert roll_reaction_damage(result, random.Random(4)) == roll_reaction_damage(result, random.Random(4))


def test_indirect_stellar_flat_addition_after_coefficient():
    # 附加基础伤害在星扩散系数之后加算（KQM）：0.6 × (3 × 等级系数 + 100)，旧实现为 0.6 × 3 × (等级系数 + 100)。
    request = ReactionDamageRequest(reaction=R.STELLAR_SWIRL, element='cryo', coefficient=3,
        contributors=[ReactionContributor(source_id=A, resistance=0,
            modifiers=[ReactionModifier(additive_base_damage=100)])])
    assert calculate_reaction_damage(request).non_critical == pytest.approx(2664.3363)


def test_modifier_scope_and_transformative_crit_opt_in():
    request = ReactionDamageRequest(reaction=R.BLOOM, element='dendro', contributors=[
        ReactionContributor(source_id=A, crit_rate=.2, crit_damage=1, modifiers=[
            ReactionModifier(reactions={R.LUNAR_BLOOM}, damage_bonus=999),
            ReactionModifier(reactions={R.BLOOM}, allow_crit=True),
        ])])
    assert calculate_reaction_damage(request).expected == pytest.approx(3125.20356)


@pytest.mark.parametrize('reaction,element', [(R.LUNAR_BLOOM, 'dendro'), (R.STELLAR_CONDUCT, 'cryo'),
                                            (R.FREEZE, 'cryo'), (R.CRYSTALLIZE, 'geo')])
def test_non_damage_triggers_cannot_be_fabricated_as_damage(reaction, element):
    with pytest.raises(ValidationError):
        ReactionDamageRequest(reaction=reaction, element=element, contributors=[ReactionContributor(source_id=A)])


def test_shield_fixed_level_values():
    assert crystallize_shield(1, 0) == 91.1791
    assert crystallize_shield(90, 0) == 1851.0603
    assert crystallize_shield(100, 1400) == pytest.approx(7085.067333333334)


def test_fixed_reaction_crit_does_not_inherit_character_crit_and_json_roundtrip():
    request = ReactionDamageRequest(reaction=R.BLOOM, element='dendro', contributors=[
        ReactionContributor(source_id=A, crit_rate=1, crit_damage=3, modifiers=[
            ReactionModifier(fixed_crit_rate=15, fixed_crit_damage=100),
            ReactionModifier(fixed_crit_rate=20, fixed_crit_damage=100),
        ])])
    result = calculate_reaction_damage(request)
    assert result.effective_crit_rate == pytest.approx(.35)
    assert result.effective_crit_damage == 1
    assert result.expected == pytest.approx(result.non_critical * 1.35)
    assert ReactionDamageRequest.model_validate_json(request.model_dump_json()) == request


def test_direct_skill_can_scale_on_mastery_and_ignores_regular_bonus_defense():
    from gi_simulator import load_character
    request = SimulationRequest(character=load_character('escoffier'),
        skill=Skill(name='direct', element='dendro', scaling_stat='elemental_mastery',
                    multiplier=300, reaction_damage=R.LUNAR_BLOOM),
        buffs=[Buff(name='EM and irrelevant modifiers', elemental_mastery=2000,
                    damage_bonus=100, defense_shred=90)])
    assert calculate_damage(request).non_critical == pytest.approx(21600)
