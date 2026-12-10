"""P7 武器：精炼参数、常驻与触发效果、到期与按帧战斗。"""
import pytest

from gi_simulator import ActionRequest, PartyMember, apply_action_result, calculate_action, load_character, load_weapon
from gi_simulator.extensions.registry import equipment_registration, resolve

KEYS = ('amosbow', 'staffofhoma', 'peakpatrolsong', 'tomeoftheeternalflow', 'athousandblazingsuns')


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


def test_blazing_suns_brilliance_nightsoul_and_extension():
    from gi_simulator.engine.member_stats import resolve_member_snapshot
    from gi_simulator.skills.mavuika import actions as mv
    from gi_simulator.skills.mavuika.models import MavuikaState
    r = ActionRequest(action=mv.cast_skill(), party=party('mavuika', 'athousandblazingsuns'))
    r.character_states[10000106] = MavuikaState()
    r, _ = cast(r, mv.cast_skill())  # 施放即进入夜魂加持：效果 ×1.75
    suns = next(b for b in resolve_member_snapshot(r, 0).buffs if b.name.endswith('焚光'))
    assert suns.crit_damage == pytest.approx(.2 * 1.75) and suns.attack_percent == pytest.approx(.28 * 1.75)
    r.character_states[10000106].blessing = False
    suns = next(b for b in resolve_member_snapshot(r, 0).buffs if b.name.endswith('焚光'))
    assert suns.crit_damage == pytest.approx(.2)
    _, again = cast(r, mv.cast_skill())
    assert not [e for e in again.state_events if e.key == 'athousandblazingsuns.brilliance']  # 10 秒限频
    r.character_states[10000106].blessing, r.character_states[10000106].form = True, 'bike'
    _, hit = cast(r, mv.cast_bike(1))
    assert [e.operation for e in hit.state_events if e.key == 'athousandblazingsuns.brilliance'] == ['extend']


def test_battle_blazing_suns_extension_adds_to_expiry():
    from gi_simulator import ActionCommand, BattleRequest, Rotation, Wait, simulate_battle
    out = simulate_battle(BattleRequest(party=party('mavuika', 'athousandblazingsuns'), log_mode='full', rotations=[
        Rotation(steps=[ActionCommand(action='skill_hold'), ActionCommand(action='normal'), Wait(frames=700)])]))
    assert out.completed, out.error
    expiry = [e.frame for e in out.logs if e.kind == 'state_expire' and e.details['key'] == 'athousandblazingsuns.brilliance']
    assert expiry == [360 + 120]


def test_battle_blazing_suns_pauses_off_field_in_blessing():
    from gi_simulator import ActionCommand, BattleRequest, Rotation, Swap, Wait, simulate_battle
    out = simulate_battle(BattleRequest(party=party('mavuika', 'athousandblazingsuns'), log_mode='full', rotations=[
        Rotation(steps=[ActionCommand(action='skill'), Swap(actor='xingqiu'), Wait(frames=500), Swap(actor='mavuika'),
                        Wait(frames=400)])]))
    assert out.completed, out.error
    swaps = [e.frame for e in out.logs if e.kind == 'swap']
    expiry = [e.frame for e in out.logs if e.kind == 'state_expire' and e.details['key'] == 'athousandblazingsuns.brilliance']
    # 后台且处于夜魂加持期间不计时：回到场上后才走完剩余时间。
    assert expiry and expiry[0] > swaps[1]
