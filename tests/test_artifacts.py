"""Artifact integration tests with local metadata and native Enka equipment."""
import asyncio
from copy import deepcopy
import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from enka.enums.gi import EquipmentType, FightPropType, StatType
from enka.models.gi import Artifact, FightProp

from gi_simulator import (
    ActionRequest, ArtifactBuild, Buff, Healing, HealingRequest, PartyMember, SimulationRequest,
    Skill, apply_effects, artifacts_from_enka, artifacts_from_rolls, artifacts_from_stats,
    calculate_action, calculate_damage, calculate_healing, fetch_enka_characters, load_character,
)
from gi_simulator.integrations import enka as api
from gi_simulator.equipment.artifacts.stats import artifact_buffs
from gi_simulator.data import artifacts as artifact_data
from gi_simulator.engine.stats import resolve_stats, sum_buffs
from gi_simulator.skills.escoffier import actions as escoffier
from enka_helpers import make_character

MAINS = dict(sands='attack_percent', goblet='cryo_damage_bonus', circlet='crit_damage')


@pytest.fixture(autouse=True)
def local_assets(monkeypatch):
    metadata = json.loads(Path(__file__).with_name('fixtures').joinpath('goldentroupe.json').read_text(encoding='utf-8'))
    finale = json.loads(Path(__file__).with_name('fixtures').joinpath(
        'skirk/ChineseSimplified/artifacts/finaleofthedeepgalleries.json').read_text(encoding='utf-8'))
    records = {'goldentroupe': metadata, 'finaleofthedeepgalleries': finale}
    for key in ('tenacityofthemillelith', 'scrolloftheheroofcindercity'):
        records[key] = json.loads(Path(__file__).with_name('fixtures').joinpath(
            f'vodyanitsa/ChineseSimplified/artifacts/{key}.json').read_text(encoding='utf-8'))
    monkeypatch.setattr(artifact_data, 'read_json', lambda path, *a, **k: deepcopy(records[Path(path).stem]))
    monkeypatch.setattr(api, '_enka_items', lambda: {str(i): {'SetId': 15032} for i in range(1, 6)})


def build(**kwargs):
    return artifacts_from_stats(main_stats=MAINS, substats={}, **kwargs)


def hit(config, *, character=None, damage_type='skill', element='ice', buffs=()):
    return calculate_damage(SimulationRequest(
        character=character or make_character(), artifacts=config, buffs=list(buffs),
        skill=Skill(name='test', element=element, multiplier=100, damage_type=damage_type),
    ))


def donor_for(config):
    reverse = {value: key for key, value in api.ENKA_STATS.items()}
    equipment = []
    for i, piece in enumerate(config.pieces, 1):
        subs = config.substats if i == 1 else {}
        equipment.append(Artifact.model_validate({
            'itemId': i, 'equipType': EquipmentType[piece.slot.upper()].value,
            'level': piece.level + 1, 'rankLevel': piece.rarity,
            'mainPropId': 1, 'icon': 'UI_test', 'itemType': 'ITEM_RELIQUARY',
            'nameTextMapHash': 1, 'setNameTextMapHash': 2,
            'reliquaryMainstat': {'mainPropId': StatType[reverse[piece.main_stat]].value, 'statValue': piece.main_value},
            'reliquarySubstats': [{'appendPropId': StatType[reverse[key]].value, 'statValue': value}
                                 for key, value in subs.items()],
        }))
    donor = make_character(base_attack=9999, crit_rate=.99)
    donor.artifacts = equipment
    return donor


def test_three_modes_agree_and_roundtrip_without_percent_conversion():
    automatic = artifacts_from_rolls(main_stats=MAINS, effective_stats=['crit_rate', 'crit_damage', 'attack_percent'], total_rolls=30, sets={'goldentroupe': 4})
    assert automatic.roll_counts == {'attack_percent': 10, 'crit_rate': 10, 'crit_damage': 10}
    assert automatic.substats == {'attack_percent': 49.55, 'crit_rate': 33.05, 'crit_damage': 66.05}
    manual = artifacts_from_stats(main_stats=MAINS, substats=automatic.substats, sets={'黄金剧团': 4})
    imported = artifacts_from_enka(donor_for(manual), sets={15032: 4})
    c = make_character()
    expected_hit = hit(manual)
    expected_heal = calculate_healing(HealingRequest(caster=c, target=c, healing=Healing(name='heal', multiplier=100), caster_artifacts=manual))
    for config in (automatic, manual, imported):
        restored = ArtifactBuild.model_validate_json(config.model_dump_json())
        assert restored == config
        assert hit(restored) == expected_hit
        heal = calculate_healing(HealingRequest(caster=c, target=c, healing=Healing(name='heal', multiplier=100), caster_artifacts=restored))
        assert heal == expected_heal
        assert config.to_display_dict()['main_stat_totals']['flat_hp'] == 4780
        assert config.to_display_dict()['main_stat_totals']['flat_attack'] == 311


def test_weighted_allocation_ties_zero_and_input_order():
    options = dict(main_stats=MAINS, total_rolls=7, weights={'crit_damage': 2})
    one = artifacts_from_rolls(effective_stats=['crit_damage', 'crit_rate', 'attack_percent'], **options)
    two = artifacts_from_rolls(effective_stats=['attack_percent', 'crit_rate', 'crit_damage'], **options)
    assert one.roll_counts == two.roll_counts == {'attack_percent': 2, 'crit_rate': 2, 'crit_damage': 3}
    zero = artifacts_from_rolls(main_stats=MAINS, effective_stats=['crit_rate'], total_rolls=0)
    assert zero.roll_counts == {'crit_rate': 0}
    tied = artifacts_from_rolls(main_stats=MAINS, effective_stats=['crit_damage', 'crit_rate', 'attack_percent'], total_rolls=1)
    assert tied.roll_counts == {'attack_percent': 1, 'crit_rate': 0, 'crit_damage': 0}


@pytest.mark.parametrize('overrides', [
    {'total_rolls': -1}, {'total_rolls': 1.5}, {'total_rolls': True},
    {'effective_stats': []}, {'effective_stats': ['crit_rate', 'crit_rate']},
    {'effective_stats': ['healing_bonus']}, {'effective_stats': 'crit_rate'},
    {'weights': {'crit_rate': 0}}, {'weights': {'crit_rate': -1}},
    {'weights': {'crit_rate': float('nan')}}, {'weights': {'crit_rate': float('inf')}},
    {'weights': {'crit_rate': True}}, {'weights': {'attack_percent': 1}},
])
def test_invalid_roll_inputs(overrides):
    options = dict(main_stats=MAINS, effective_stats=['crit_rate'], total_rolls=30)
    options.update(overrides)
    with pytest.raises(ValueError):
        artifacts_from_rolls(**options)


@pytest.mark.parametrize('substats', [
    {'flat_attack': -1}, {'damage_bonus': 10}, {'healing_bonus': 10},
    {'crit_rate': float('nan')}, {'energy_recharge': float('inf')},
    {'flat_hp': True}, {'attack_percent': '20'},
])
def test_invalid_substats(substats):
    with pytest.raises(ValueError):
        artifacts_from_stats(main_stats=MAINS, substats=substats)


@pytest.mark.parametrize('mains', [{}, {**MAINS, 'flower': 'flat_hp'}, {**MAINS, 'sands': 'crit_rate'}, {**MAINS, 'circlet': 'cryo_damage_bonus'}])
def test_mains_must_be_explicit_and_allowed(mains):
    with pytest.raises(ValueError):
        artifacts_from_stats(main_stats=mains, substats={})


@pytest.mark.parametrize('count,bonus', [(1, 0), (2, .2), (3, .2), (4, .45), (5, .45)])
def test_troupe_thresholds_once(count, bonus):
    result = hit(build(sets={'goldentroupe': count}))
    assert result.breakdown.damage_bonus_multiplier == pytest.approx(1.466 + bonus)


def test_set_aliases_scatter_and_unsupported_sets():
    for key in ('黄金剧团', 'goldentroupe', 15032, '15032'):
        assert build(sets={key: 4}).sets == {'goldentroupe': 4}
    assert build(sets={}).sets == {}
    for sets in ({'goldentroupe': 6}, {'goldentroupe': 0}, {'goldentroupe': True},
                 {'goldentroupe': 2, 15032: 2}, {'gladiatorsfinale': 2}, {15001: 1}):
        with pytest.raises(ValueError):
            build(sets=sets)


@pytest.mark.parametrize('damage_type,bonus', [('normal', 0), ('charged', 0), ('plunge', 0), ('skill', .45), ('burst', 0), (None, 0)])
def test_troupe_only_applies_to_skill_damage(damage_type, bonus):
    assert hit(build(sets={'goldentroupe': 4}), damage_type=damage_type).breakdown.damage_bonus_multiplier == pytest.approx(1.466 + bonus)


def test_explicit_typed_damage_buff_does_not_affect_healing():
    config = build(sets={'goldentroupe': 4})
    background = Buff(name='后台额外增伤', damage_bonus=25, damage_types=['skill'])
    assert hit(config, buffs=[background]).breakdown.damage_bonus_multiplier == pytest.approx(2.166)
    assert hit(config, buffs=[background], damage_type='burst').breakdown.damage_bonus_multiplier == pytest.approx(1.466)
    c = make_character()
    healing = Healing(name='heal', multiplier=100)
    a = calculate_healing(HealingRequest(caster=c, target=c, healing=healing, caster_artifacts=config, caster_buffs=[background]))
    b = calculate_healing(HealingRequest(caster=c, target=c, healing=healing, caster_artifacts=build()))
    assert a == b
    report = config.to_display_dict()['set_effects'][0]
    assert sum(rule['stats']['damage_bonus'] for rule in report['automatic']) == 45
    assert report['manual'][0]['stats']['damage_bonus'] == 25
    report['automatic'][0]['stats']['damage_bonus'] = 999
    assert hit(config).breakdown.damage_bonus_multiplier == pytest.approx(1.916)


def test_all_scaling_stats_recharge_physical_healing_and_crit_clamp():
    config = artifacts_from_stats(
        main_stats=dict(sands='energy_recharge', goblet='physical_damage_bonus', circlet='healing_bonus'),
        substats=dict(flat_hp=100, hp_percent=20, flat_attack=40, attack_percent=20,
                      flat_defense=30, defense_percent=20, crit_rate=150, elemental_mastery=50, energy_recharge=10),
    )
    c = make_character(flat_hp=10, flat_attack=20, flat_defense=40)
    before = deepcopy(c.stats)
    stats = resolve_stats(c, sum_buffs(artifact_buffs(config, c)))
    assert (stats['attack'], stats['hp'], stats['defense']) == pytest.approx((491, 6090, 670))
    assert stats['energy_recharge'] == pytest.approx(1.618)
    assert stats['elemental_mastery'] == 50
    assert stats['physical_damage_bonus'] == pytest.approx(.583)
    damage = hit(config, character=c, element='none')
    assert damage.effective_crit_rate == 1
    assert damage.breakdown.damage_bonus_multiplier == pytest.approx(1.583)
    heal = calculate_healing(HealingRequest(caster=c, target=c, caster_artifacts=config, healing=Healing(name='heal', multiplier=100)))
    assert heal.amount == pytest.approx(491 * 1.359)
    assert c.stats == before


def test_final_enka_stats_are_not_reconstructed_or_counted_twice():
    c = make_character(base_attack=100, flat_attack=50, attack_percent=.2,
                       base_hp=1000, flat_hp=50, hp_percent=.2,
                       base_defense=500, flat_defense=50, defense_percent=.2)
    for prop, value in ((FightPropType.FIGHT_PROP_CUR_ATTACK, 777), (FightPropType.FIGHT_PROP_MAX_HP, 8888), (FightPropType.FIGHT_PROP_CUR_DEFENSE, 999)):
        c.stats[prop] = FightProp(type=prop, value=value)
    stats = resolve_stats(c, sum_buffs([Buff(name='extra', attack_percent=20, flat_attack=10, hp_percent=10, defense_percent=10, energy_recharge=20)]))
    assert (stats['attack'], stats['hp'], stats['defense'], stats['energy_recharge']) == pytest.approx((807, 8988, 1049, 1.2))


def test_import_partial_non_max_equipment_and_override():
    donor = donor_for(build())
    donor.artifacts = donor.artifacts[:1]
    donor.artifacts[0].level = 4
    donor.artifacts[0].rarity = 4
    donor.artifacts[0].main_stat.value = 1377
    imported = artifacts_from_enka(donor)
    assert imported.pieces[0].main_value == 1377
    assert (imported.pieces[0].level, imported.pieces[0].rarity) == (4, 4)
    assert imported.sets == {'goldentroupe': 1}
    assert hit(imported).effective_crit_rate == .05  # not the donor's .99
    scattered = artifacts_from_enka(donor, sets={})
    assert scattered.pieces == imported.pieces and scattered.sets == {}
    with pytest.raises(ValueError, match='exceed'):
        artifacts_from_enka(donor, sets={'goldentroupe': 4})


def test_unknown_imported_set_requires_override(monkeypatch):
    donor = donor_for(build())
    monkeypatch.setattr(api, '_enka_items', lambda: {str(i): {'SetId': 15001} for i in range(1, 6)})
    with pytest.raises(ValueError, match='Unsupported artifact set'):
        artifacts_from_enka(donor)
    assert artifacts_from_enka(donor, sets={}).sets == {}
    assert artifacts_from_enka(donor, sets={'黄金剧团': 4}).sets == {'goldentroupe': 4}


def test_empty_duplicate_and_unrecognized_enka_equipment():
    donor = donor_for(build())
    donor.artifacts = [donor.artifacts[0], donor.artifacts[0]]
    with pytest.raises(ValueError, match='Duplicate artifact slots'):
        artifacts_from_enka(donor)
    donor.artifacts = donor.artifacts[:1]
    donor.artifacts[0].main_stat = SimpleNamespace(type=SimpleNamespace(name='UNKNOWN'), value=12)
    with pytest.raises(ValueError, match='Unsupported Enka artifact stat'):
        artifacts_from_enka(donor)
    donor.artifacts[0].id = 999
    with pytest.raises(ValueError, match='Unknown Enka artifact item'):
        artifacts_from_enka(donor)
    donor.artifacts = []
    with pytest.raises(ValueError, match='no artifacts'):
        artifacts_from_enka(donor)


def test_double_equipping_rejected_but_direct_enka_still_works():
    donor = donor_for(build())
    with pytest.raises(ValueError, match='already has artifacts'):
        hit(build(), character=donor)
    assert hit(None, character=donor).effective_crit_rate == .99
    with pytest.raises(ValueError, match='already has artifacts'):
        PartyMember(character=donor, artifacts=build())
    with pytest.raises(ValueError, match='already has artifacts'):
        HealingRequest(caster=make_character(), target=donor, target_artifacts=build(), healing=Healing(name='heal', multiplier=100))


def test_nested_mutations_are_revalidated():
    config = build()
    config.substats['crit_rate'] = float('nan')
    with pytest.raises(ValueError):
        hit(config)
    config = build()
    config.pieces.append(config.pieces[0])
    with pytest.raises(ValueError):
        hit(config)
    imported = artifacts_from_enka(donor_for(build()))
    imported.pieces[0].substats['flat_attack'] = 100
    with pytest.raises(ValueError, match='must match'):
        hit(imported)


def test_actions_healing_and_effect_copies_keep_artifacts():
    config = build(sets={'goldentroupe': 4})
    caster = load_character('escoffier')
    request = ActionRequest(action=escoffier.cast_burst(), party=[PartyMember(character=caster, artifacts=config), PartyMember(character=load_character('barbara'))], active_index=1)
    result = calculate_action(request)
    direct = calculate_damage(SimulationRequest(character=caster, skill=escoffier.burst(), artifacts=config))
    assert result.damages[0] == direct
    assert result.healings[0].healing.scaling_stat_value == pytest.approx(direct.breakdown.scaling_stat_value)
    updated = apply_effects(request, result.applied_effects)
    assert updated.party[0].artifacts == config and updated.party[0].artifacts is not config
    updated.action = escoffier.cast_skill_tick()
    # The caster is off field, so the runtime now adds Golden Troupe's conditional 25%.
    assert calculate_action(updated).damages[0].breakdown.damage_bonus_multiplier == pytest.approx(2.166)


@pytest.mark.parametrize('factory,expected', [
    (escoffier.normal_attack_1, 'normal'), (escoffier.normal_attack_3_hit_2, 'normal'),
    (escoffier.charged_attack, 'charged'), (escoffier.plunge_collision, 'plunge'),
    (escoffier.low_plunge, 'plunge'), (escoffier.high_plunge, 'plunge'),
    (escoffier.skill_initial, 'skill'), (escoffier.skill_tick, 'skill'),
    (escoffier.burst, 'burst'), (escoffier.arkhe, None),
])
def test_skill_classifications(factory, expected):
    assert factory().damage_type == expected


def test_fetch_showcase_and_empty_result_close_client(monkeypatch):
    import enka
    closed = []
    chars = [donor_for(build())]
    class Client:
        def __init__(self, **kwargs): assert kwargs == {'lang': 'zh-cn', 'timeout': 30}
        async def __aenter__(self): return self
        async def __aexit__(self, *args): closed.append(True)
        async def fetch_showcase(self, uid): return SimpleNamespace(characters=chars)
    monkeypatch.setattr(enka, 'GenshinClient', Client)
    assert asyncio.run(fetch_enka_characters('123456789')) == chars
    chars.clear()
    with pytest.raises(ValueError, match='no visible showcase'):
        asyncio.run(fetch_enka_characters(123456789))
    assert closed == [True, True]
    for uid in (True, '', 'not-a-uid', 0, -1, 123.4):
        with pytest.raises(ValueError, match='numeric UID'):
            asyncio.run(fetch_enka_characters(uid))
    assert closed == [True, True]


@pytest.mark.parametrize('failure', [TimeoutError('timeout'), RuntimeError('429 rate limited'), FileNotFoundError('assets')])
def test_fetch_errors_preserve_cause_and_close(monkeypatch, failure):
    import enka
    closed = []
    class Client:
        def __init__(self, **kwargs): pass
        async def __aenter__(self): return self
        async def __aexit__(self, *args): closed.append(True)
        async def fetch_showcase(self, uid): raise failure
    monkeypatch.setattr(enka, 'GenshinClient', Client)
    with pytest.raises(RuntimeError, match='Cannot fetch Enka') as error:
        asyncio.run(fetch_enka_characters(123456789))
    assert error.value.__cause__ is failure
    assert closed == [True]
