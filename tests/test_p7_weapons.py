"""P7 武器：精炼参数、常驻与触发效果、到期与按帧战斗。"""
import pytest

from gi_simulator import ActionRequest, PartyMember, apply_action_result, calculate_action, load_character, load_weapon
from gi_simulator.extensions.registry import equipment_registration, resolve

KEYS = ('amosbow', 'staffofhoma', 'peakpatrolsong', 'tomeoftheeternalflow')


def party(holder, weapon, refinement=1, others=('xingqiu',)):
    return [PartyMember(character=load_character(holder), weapon=load_weapon(weapon, refinement=refinement)),
            *(PartyMember(character=load_character(k)) for k in others)]


def cast(r, action, caster=0):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': caster, 'active_index': caster})
    result = calculate_action(r)
    return apply_action_result(r, result), result


@pytest.mark.parametrize('key', KEYS)
def test_registration_refinements_and_mechanisms(key):
    registration = equipment_registration(f'weapon:{key}')
    for refinement in range(1, 6):
        load_weapon(key, refinement=refinement)
    for mechanism in resolve(registration.mechanisms_loader):
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement,arrow,bloom', [(1, .12 + .08, .12 + .32), (5, .24 + .16, .24 + .64)])
def test_amos_travel_stacks(refinement, arrow, bloom):
    from gi_simulator.skills.ganyu import actions as ga
    r = ActionRequest(action=ga.cast_frostflake(), party=party('ganyu', 'amosbow', refinement))
    _, with_bow = cast(r, ga.cast_frostflake())
    usages = [{u.name: u for u in d.buff_usages} for d in with_bow.damages]
    assert next(v for k, v in usages[0].items() if k.startswith('阿莫斯之弓')).values['damage_bonus'] == pytest.approx(arrow)
    assert next(v for k, v in usages[1].items() if k.startswith('阿莫斯之弓')).values['damage_bonus'] == pytest.approx(bloom)
    _, skill = cast(r, ga.cast_skill())
    assert not any(u.name.startswith('阿莫斯之弓') for d in skill.damages for u in d.buff_usages)


@pytest.mark.parametrize('ratio,per', [(1, .8), (.5, 1.8), (.6, .8)])
def test_homa_hp_and_attack_from_hp(ratio, per):
    from gi_simulator.engine.member_stats import resolve_member_stats
    from gi_simulator.models.health import HealthState
    from gi_simulator.skills.hutao import actions as ht
    r = ActionRequest(action=ht.cast_normal(1), party=party('hutao', 'staffofhoma'))
    hp = resolve_member_stats(r, 0)['hp']
    r.health_states[10000046] = HealthState(current=hp * ratio, maximum=hp)
    r.health_states[10000025] = HealthState(current=1, maximum=1)
    from gi_simulator.engine.member_stats import resolve_member_snapshot
    homa = next(b for b in resolve_member_snapshot(r, 0).buffs if b.name == '护摩之杖')
    assert homa.hp_percent == pytest.approx(.2)
    assert homa.flat_attack == pytest.approx(hp * per / 100)


def test_peak_patrol_song_stacks_and_team_bonus():
    from gi_simulator.engine.member_stats import resolve_member_stats, resolve_member_snapshot
    from gi_simulator.skills.xilonen import actions as xl
    r = ActionRequest(action=xl.cast_normal(1), party=party('xilonen', 'peakpatrolsong'))
    r, first = cast(r, xl.cast_normal(1))
    assert not first.applied_effects
    weapon = next(b for b in resolve_member_snapshot(r, 0).buffs if b.name.endswith('荣花之歌'))
    assert weapon.defense_percent == pytest.approx(.08) and weapon.all_elemental_damage_bonus == pytest.approx(.1)
    r.equipment_states[10000103].effect('weapon:peakpatrolsong').ready = True
    defense = resolve_member_stats(r, 0)['defense']
    from enka.enums.gi import FightPropType
    from gi_simulator.engine.stats import fight_value
    base = fight_value(r.party[0].character, FightPropType.FIGHT_PROP_BASE_DEFENSE)
    r, second = cast(r, xl.cast_normal(1))
    team = [e for e in second.applied_effects if e.effect_id == 'peakpatrolsong.team']
    assert [e.target_index for e in team] == [0, 1]
    assert team[0].buff.all_elemental_damage_bonus == pytest.approx(min(.256, .08 * (defense + .08 * base) / 1000))


def test_tome_stacks_on_hp_change_and_energy():
    from gi_simulator.engine.member_stats import resolve_member_stats, resolve_member_snapshot
    from gi_simulator.models.health import HealthState
    from gi_simulator.skills.neuvillette import actions as nv
    r = ActionRequest(action=nv.cast_drain(), party=party('neuvillette', 'tomeoftheeternalflow'))
    for i, m in enumerate(r.party):
        hp = resolve_member_stats(r, i)['hp']
        r.health_states[m.character.id] = HealthState(current=hp, maximum=hp)
    tome = next(b for b in resolve_member_snapshot(r, 0).buffs if b.name == '万世流涌大典')
    assert tome.hp_percent == pytest.approx(.16)
    energy = []
    for _ in range(3):
        r, result = cast(r, nv.cast_drain())
        energy += [e.amount for e in result.energy_events if e.reason == '万世流涌大典']
        r.equipment_states[10000087].effect('weapon:tomeoftheeternalflow').ready = True
    stacks = next(b for b in resolve_member_snapshot(r, 0, damage_type='charged').buffs if b.name.endswith('3层'))
    assert stacks.damage_bonus == pytest.approx(.42) and energy == [8]
