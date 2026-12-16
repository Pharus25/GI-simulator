"""Weapon integration uses real upstream fixtures and independent arithmetic."""
from copy import deepcopy
from pathlib import Path

import pytest
from enka.enums.gi import FightPropType
from enka.models.gi import FightProp, Weapon

from gi_simulator import (
    ActionRequest, Buff, Healing, HealingRequest, PartyMember, SimulationRequest,
    WeaponBuild, apply_effects, artifacts_from_stats, calculate_action,
    calculate_damage, calculate_healing, load_character, load_weapon,
)
from gi_simulator.data import weapons as data
from gi_simulator.engine.stats import resolve_combat_stats, sum_buffs
from gi_simulator.skills.escoffier import actions as escoffier

FIXTURES = Path(__file__).with_name('fixtures') / 'weapons'


@pytest.fixture(autouse=True)
def weapon_assets(monkeypatch):
    read = data.read_json
    monkeypatch.setattr(data, 'read_json', lambda path, directory=None: read(path, directory or FIXTURES))


@pytest.mark.parametrize('key', ['香韵奏者', 'symphonistofscents', 13514, '13514'])
def test_aliases_summary_and_roundtrip(key):
    weapon = load_weapon(key)
    assert weapon == WeaponBuild.model_validate_json(weapon.model_dump_json())
    assert weapon.key == 'symphonistofscents'
    summary = weapon.to_display_dict()
    assert summary['base_attack'] == pytest.approx(608.0745972)
    assert summary['crit_damage'] == pytest.approx(66.1536)
    assert summary['passive']['healing_duration'] == 3
    assert '香韵奏者' in weapon.to_display_json()


def test_every_registered_weapon_builds_a_display_summary():
    """passive_summary 收到的是本精炼的参数列表；每把注册武器的展示摘要都要能生成。"""
    from gi_simulator.data.weapons import WEAPON_RARITIES
    from gi_simulator.extensions.registry import equipment
    keys = sorted(k.split(':', 1)[1] for k in equipment() if k.startswith('weapon:'))
    for key in keys:
        if WEAPON_RARITIES[key] <= 2:
            # 一、二星武器不能精炼，也没有副属性和被动。
            summary = load_weapon(key).to_display_dict()
            assert (summary['level'], summary['ascension'], summary['passive']) == (70, 4, None), key
            continue
        summary = load_weapon(key, refinement=5).to_display_dict()
        assert summary['passive']['name'], key


@pytest.mark.parametrize('kwargs', [
    {'level': 0}, {'level': 91}, {'level': True}, {'level': 90.0},
    {'level': 90, 'ascension': 5}, {'level': 19, 'ascension': 1},
    {'ascension': -1}, {'ascension': 7}, {'ascension': False},
    {'refinement': 0}, {'refinement': 6}, {'refinement': 1.0}, {'refinement': True},
])
def test_invalid_progression(kwargs):
    with pytest.raises(ValueError):
        load_weapon('香韵奏者', **kwargs)


@pytest.mark.parametrize('key', ['unknown', 12345, True, 13514.0])
def test_unsupported_weapon(key):
    with pytest.raises(ValueError, match='Unsupported weapon'):
        load_weapon(key)


def test_level_one_and_all_ascension_boundaries():
    first = load_weapon('香韵奏者', level=1, ascension=0).to_display_dict()
    assert first['base_attack'] == pytest.approx(45.9364)
    assert first['crit_damage'] == pytest.approx(14.4)
    bonuses = [0, 31.1, 62.2, 93.4, 124.5, 155.6, 186.7]
    for stage, level in enumerate((20, 40, 50, 60, 70, 80)):
        before = load_weapon(13514, level=level, ascension=stage).to_display_dict()
        after = load_weapon(13514, level=level, ascension=stage + 1).to_display_dict()
        assert after['base_attack'] - before['base_attack'] == pytest.approx(bonuses[stage + 1] - bonuses[stage])
        assert after['crit_damage'] == before['crit_damage']


@pytest.mark.parametrize('rank,permanent,healing', [(1, 12, 32), (2, 15, 40), (3, 18, 48), (4, 21, 56), (5, 24, 64)])
def test_refinement_and_off_field_stats(rank, permanent, healing):
    character = load_character('escoffier')
    weapon = load_weapon(13514, refinement=rank)
    naked = resolve_combat_stats(character, []).stats
    base = naked['attack'] + 608.0745972
    assert resolve_combat_stats(character, [], weapon=weapon).stats['attack'] == pytest.approx(base * (1 + permanent / 100))
    assert resolve_combat_stats(character, [], weapon=weapon, off_field=True).stats['attack'] == pytest.approx(base * (1 + permanent / 50))
    assert weapon.to_display_dict()['passive']['healing_attack_percent'] == healing


def test_weapon_artifacts_buffs_damage_and_healing_share_stats_without_mutation():
    character = load_character('escoffier')
    weapon = load_weapon(13514)
    artifacts = artifacts_from_stats(
        main_stats=dict(sands='attack_percent', goblet='cryo_damage_bonus', circlet='crit_damage'),
        substats={'attack_percent': 20}, sets={},
    )
    buffs = [Buff(name='additional', attack_percent=30, flat_attack=100)]
    before = deepcopy((character, weapon, artifacts, buffs))
    base = resolve_combat_stats(character, []).stats['attack'] + 608.0745972
    expected = base * (1 + .466 + .2 + .3 + .12) + 311 + 100
    damage = calculate_damage(SimulationRequest(character=character, weapon=weapon, artifacts=artifacts,
                                               buffs=buffs, skill=escoffier.skill_tick()))
    assert damage.breakdown.scaling_stat_value == pytest.approx(expected)
    assert damage.effective_crit_damage == pytest.approx(.5 + .622 + .661536)
    healing = calculate_healing(HealingRequest(caster=character, target=character,
        caster_weapon=weapon, target_weapon=weapon, caster_artifacts=artifacts,
        caster_buffs=buffs, healing=Healing(name='test', multiplier=100)))
    assert healing.amount == pytest.approx(expected)
    assert (character, weapon, artifacts, buffs) == before


def party_request(*, rank=1, active=0, action=None):
    return ActionRequest(
        party=[PartyMember(character=load_character('escoffier'), weapon=load_weapon(13514, refinement=rank)),
               PartyMember(character=load_character('kaeya'))],
        action=action or escoffier.cast_burst(), active_index=active,
    )


def echoes(result):
    return [e for e in result.applied_effects if e.effect_id == 'symphonistofscents.sweet_echo']


@pytest.mark.parametrize('rank', range(1, 6))
@pytest.mark.parametrize('hit', [True, False])
def test_burst_triggers_once_per_target_after_calculation_and_refreshes(rank, hit):
    request = party_request(rank=rank)
    request.hit = hit
    before = request.model_copy(deep=True)
    result = calculate_action(request)
    effects = echoes(result)
    assert [e.target_index for e in effects] == [0, 1]
    assert all(e.source_id == 10000112 and e.duration == 3 for e in effects)
    assert all(e.buff.attack_percent == pytest.approx((32 + 8 * (rank - 1)) / 100) for e in effects)
    assert len(result.damages) == int(hit)
    expected = resolve_combat_stats(request.party[0].character, [], weapon=request.party[0].weapon).stats['attack']
    assert all(h.healing.scaling_stat_value == pytest.approx(expected) for h in result.healings)
    updated = apply_effects(request, result.applied_effects)
    subsequent = calculate_action(updated)
    assert subsequent.healings[0].healing.amount > result.healings[0].healing.amount
    refreshed = apply_effects(updated, subsequent.applied_effects)
    assert [len(m.buffs) for m in refreshed.party] == [1, 1]
    assert request == before
    updated.action = escoffier.cast_skill_tick()
    updated.hit = True
    next_damage = calculate_action(updated).damages[0]
    assert next_damage.breakdown.scaling_stat_value > expected


@pytest.mark.parametrize('active,targets', [(0, [0]), (1, [0, 1])])
def test_recovery_targets_and_off_field_healing(active, targets):
    request = party_request(active=active, action=escoffier.recovery_tick())
    result = calculate_action(request)
    assert [e.target_index for e in echoes(result)] == targets
    assert [h.target_index for h in result.healings] == [active]
    standalone = calculate_healing(HealingRequest(
        caster=request.party[0].character, target=request.party[active].character,
        caster_weapon=request.party[0].weapon, caster_off_field=active != 0,
        healing=Healing(name='康复食疗', multiplier=138.24)))
    assert result.healings[0].healing.amount == pytest.approx(standalone.amount)


def test_switching_active_updates_damage_and_non_healing_never_triggers():
    request = party_request(action=escoffier.cast_skill_tick())
    on = calculate_action(request)
    request.active_index = 1
    off = calculate_action(request)
    assert off.damages[0].breakdown.scaling_stat_value / on.damages[0].breakdown.scaling_stat_value == pytest.approx(1.24 / 1.12)
    assert echoes(on) == echoes(off) == []


def test_receiving_healing_does_not_trigger_recipients_weapon():
    request = party_request()
    request.party[0].weapon = None
    request.party[1] = PartyMember(character=load_character('xiangling'), weapon=load_weapon(13514))
    assert echoes(calculate_action(request)) == []


def test_reject_wrong_type_existing_weapon_and_final_panel():
    weapon = load_weapon(13514)
    with pytest.raises(ValueError, match='matching weapon type'):
        PartyMember(character=load_character('kaeya'), weapon=weapon)
    character = load_character('escoffier')
    character.weapon = Weapon.model_construct(item_id=13514)
    with pytest.raises(ValueError, match='already has a weapon'):
        PartyMember(character=character, weapon=weapon)
    character = load_character('escoffier')
    prop = FightPropType.FIGHT_PROP_CUR_ATTACK
    character.stats[prop] = FightProp(type=prop, value=2222)
    with pytest.raises(ValueError, match='final attack panel'):
        HealingRequest(caster=character, target=character, caster_weapon=weapon,
                       healing=Healing(name='test', multiplier=100))
    assert resolve_combat_stats(character, [Buff(name='buff', attack_percent=20)]).stats['attack'] == pytest.approx(
        2222 + character.stats[FightPropType.FIGHT_PROP_BASE_ATTACK].value * .2)


def test_runtime_revalidates_mutated_equipment():
    request = SimulationRequest(character=load_character('escoffier'), weapon=load_weapon(13514), skill=escoffier.skill_tick())
    prop = FightPropType.FIGHT_PROP_CUR_ATTACK
    request.character.stats[prop] = FightProp(type=prop, value=9999)
    with pytest.raises(ValueError, match='final attack panel'):
        calculate_damage(request)


def test_damage_weapon_validation_reads_only_current_character_metadata(monkeypatch):
    from gi_simulator.data.json_cache import clear_data_cache
    request = SimulationRequest(character=load_character('escoffier'),
        weapon=load_weapon('symphonistofscents'), skill=escoffier.skill_initial())
    clear_data_cache()
    reads = []
    original = Path.read_text

    def track(path, *args, **kwargs):
        reads.append(path.as_posix())
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, 'read_text', track)
    calculate_damage(request)
    metadata = [path for path in reads if '/ChineseSimplified/characters/' in path]
    assert len(metadata) == 1 and metadata[0].endswith('/escoffier.json')
    assert not any(path.endswith(('/stats/characters.json', '/curve/characters.json')) for path in reads)


def test_weapon_metadata_fallback_reloads_after_clear_without_name_index(monkeypatch, tmp_path):
    import json
    from gi_simulator.data.json_cache import clear_data_cache
    from gi_simulator.data.upstream import read_character_metadata
    folder = tmp_path / 'genshindb/ChineseSimplified/characters'
    folder.mkdir(parents=True)
    path = folder / 'custom.json'
    record = dict(id=12345, weaponType='WEAPON_SWORD_ONE_HAND')
    path.write_text(json.dumps(record), encoding='utf-8')
    monkeypatch.setenv('GI_SIMULATOR_ASSETS', str(tmp_path))
    assert read_character_metadata(12345, name='renamed') == record
    record['weaponType'] = 'WEAPON_POLE'
    path.write_text(json.dumps(record), encoding='utf-8')
    assert read_character_metadata(12345)['weaponType'] == 'WEAPON_SWORD_ONE_HAND'
    clear_data_cache()
    assert read_character_metadata(12345)['weaponType'] == 'WEAPON_POLE'
    assert read_character_metadata(67890) is None


def test_passive_record_falls_back_to_r1_only_without_any_higher_rank():
    """降临之剑等武器上游只有 r1：各精炼都读 r1；缺少部分精炼仍然报错。"""
    assert [data.passive_record({'r1': 'a'}, rank) for rank in range(1, 6)] == ['a'] * 5
    partial = {'r1': 'a', 'r2': 'b'}
    assert data.passive_record(partial, 2) == 'b'
    with pytest.raises(KeyError):
        data.passive_record(partial, 3)
