"""阿罗夏：固定数据、伏袭霆击与弋猎印记、猎者之准、守猎进踞的轰霆猎场与图加林、突破天赋、星赴险域、命座及按帧战斗的验收用例。"""
import json
import shutil
from pathlib import Path

import pytest
from enka.enums.gi import Element

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Wait,
                          apply_action_result, calculate_action, load_character, simulate_battle)
from gi_simulator.catalog.references import resolve_character_id
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.actions import ActionEffects, Talents
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent
from gi_simulator.models.health import HealthState
from gi_simulator.models.reactions import ReactionContributor, ReactionDamageRequest
from gi_simulator.skills.alyosha import actions as al
from gi_simulator.skills.alyosha import mechanics
from gi_simulator.skills.alyosha.battle import electro_related
from gi_simulator.skills.alyosha.definition import DEFINITION
from gi_simulator.skills.alyosha.models import AlyoshaState
from gi_simulator.skills.alyosha.validation import validate_data

ID = 10000148
ODETTE = resolve_character_id('odette')
FIXTURES = Path(__file__).with_name('fixtures') / 'alyosha'
TALENTS = json.loads((FIXTURES / 'stats/talents.json').read_text())['alyosha']
LEVELS = {0: 20, 1: 40, 4: 70, 6: 90}  # 突破阶段对应的等级
TEAM = ('odette', 'sandrone', 'furina')


def alyosha(ascension=6):
    return load_character('alyosha', level=LEVELS[ascension], ascension=ascension)


def param(combat, name, level=10):
    return TALENTS[combat][name][level - 1]


# ---- 数据 ---------------------------------------------------------------------------------------

def test_fixture_validation_and_registration():
    validate_data(FIXTURES)
    registration = character_registration('alyosha')
    assert registration.energy_max == 70 and registration.constellation_id == 14801
    resolve(registration.validate_data)(None)


@pytest.mark.parametrize('key', list(DEFINITION.components))
@pytest.mark.parametrize('level', [1, 10, 15])
def test_components_from_pinned_fixture(key, level):
    combat, name, element, scaling = DEFINITION.components[key].rule
    skill = DEFINITION.damage(key, level)
    assert skill.multiplier == pytest.approx(param(combat, name, level))
    expected = Element.ELECTRO if combat in ('combat2', 'combat3') else Element.NONE
    assert (skill.element, skill.scaling_stat.value) == (expected, 'attack')


@pytest.mark.parametrize('kind, part, old, new', [
    ('talents', 'passive1', '攻击力的120%', '攻击力的150%'), ('talents', 'passive2', '至多提升至70%', '至多提升至80%'),
    ('talents', 'passive3', '提升20%', '提升30%'), ('constellations', 'c1', '15点', '20点'),
    ('constellations', 'c2', '延长6秒', '延长8秒'), ('constellations', 'c6', '100点', '120点')])
def test_validation_rejects_changed_assumptions(tmp_path, kind, part, old, new):
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    path = tmp_path / f'ChineseSimplified/{kind}/alyosha.json'
    data = json.loads(path.read_text())
    assert old in data[part]['description']
    data[part]['description'] = data[part]['description'].replace(old, new)
    path.write_text(json.dumps(data, ensure_ascii=False))
    with pytest.raises(ValueError, match=part):
        validate_data(tmp_path)


# ---- 显式接口 -----------------------------------------------------------------------------------

def request(cons=0, ascension=6, state=None, partners=TEAM, **kwargs):
    party = [PartyMember(character=alyosha(ascension), constellation=cons),
             *(PartyMember(character=load_character(p)) for p in partners)]
    return ActionRequest(action=al.cast_skill(), party=party, character_states={ID: state or AlyoshaState()},
                         **kwargs)


def cast(r, action, caster=0, active=None):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': caster,
                                         'active_index': caster if active is None else active})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def keys(result):
    return [(e.key, e.operation, e.duration) for e in result.state_events]


def state_of(r):
    return r.character_states[ID]


@pytest.mark.parametrize('action, component', [(al.cast_skill(), 'param1'), (al.cast_skill_hold(), 'param2')])
def test_skill_damage_applies_then_activates_hunters_mark(action, component):
    after, result = cast(request(), action)
    damage, = result.damages
    assert damage.breakdown.skill_multiplier == pytest.approx(param('combat2', component))
    assert state_of(after).mark and keys(result) == [('alyosha.mark', 'refresh', 15)]
    # 再次命中带印记的敌人：移除印记并获得猎者之准，不再施加新的印记。
    after, result = cast(after, action)
    assert not state_of(after).mark and state_of(after).precision == 1
    assert keys(result) == [('alyosha.mark', 'clear', None), ('alyosha.precision', 'refresh', 15)]


def test_fourth_normal_applies_mark_and_tugarin_only_activates():
    r = request()
    after, result = cast(r, al.cast_normal_attack(3))
    assert not keys(result) and not state_of(after).mark  # 只有第四段施加印记
    after, result = cast(r, al.cast_tugarin())
    assert not keys(result) and not state_of(after).mark  # 图加林不施加印记
    after, _ = cast(r, al.cast_normal_attack(4))
    after, result = cast(after, al.cast_tugarin())
    assert state_of(after).precision == 1 and ('alyosha.precision', 'refresh', 15) in keys(result)


def test_precision_stacks_cap_and_reset_after_expiry():
    after, _ = cast(request(state=AlyoshaState(mark=True, precision=1)), al.cast_skill())
    assert state_of(after).precision == 1  # 未满六命：至多 1 层
    after, _ = cast(request(cons=6, state=AlyoshaState(mark=True, precision=1)), al.cast_skill())
    assert state_of(after).precision == 2
    expired = mechanics.expire_alyosha(after, 'precision')
    assert state_of(expired).precision == 0 and state_of(after).precision == 2
    with pytest.raises(ValueError, match='constellation 6'):
        cast(request(state=AlyoshaState(precision=2)), al.cast_skill())


def stats(r, index):
    return resolve_member_stats(r, index)


@pytest.mark.parametrize('cons, stacks, mastery', [(0, 1, 0), (6, 1, 0), (6, 2, 100)])
def test_precision_buffs_active_member_only(cons, stacks, mastery):
    base = request(cons=cons)
    buffed = request(cons=cons, state=AlyoshaState(precision=stacks, skill_level=9), active_index=1)
    ratio = param('combat2', 'param5', 9) * stacks
    plain, boosted = stats(base.model_copy(update={'active_index': 1}), 1), stats(buffed, 1)
    base_attack = boosted['attack'] - plain['attack']
    assert base_attack > 0
    # 攻击力百分比只加在当前场上角色；后台角色不受影响。
    assert stats(buffed, 2)['attack'] == pytest.approx(stats(base, 2)['attack'])
    assert stats(buffed, 0)['attack'] == pytest.approx(stats(base, 0)['attack'])
    assert boosted['elemental_mastery'] - plain['elemental_mastery'] == pytest.approx(mastery)
    usage = [b for b in mechanics.collect_buffs(buffed, 1) if b.attack_percent]
    assert usage[0].attack_percent == pytest.approx(ratio)


@pytest.mark.parametrize('ascension', [1, 4])
def test_a4_converts_energy_recharge_into_skill_and_burst_bonus(ascension):
    r = request(ascension=ascension)
    expected = 1 + (min(.7, stats(r, 0)['energy_recharge'] * .35) if ascension >= 4 else 0)
    for action in (al.cast_skill(), al.cast_field_tick()):
        _, result = cast(r, action)
        assert result.damages[0].breakdown.damage_bonus_multiplier == pytest.approx(expected)
    _, normal = cast(r, al.cast_normal_attack(1))
    assert normal.damages[0].breakdown.damage_bonus_multiplier == pytest.approx(1)


@pytest.mark.parametrize('cons, duration', [(0, 14), (2, 20)])
def test_burst_opens_field_without_damage(cons, duration):
    after, result = cast(request(cons=cons), al.cast_burst())
    assert not result.damages and state_of(after).field
    assert keys(result) == [('alyosha.field', 'refresh', duration)]
    assert not state_of(mechanics.expire_alyosha(after, 'field')).field


@pytest.mark.parametrize('cons', [0, 2])
def test_field_tick_damage_and_c2_mark(cons):
    after, result = cast(request(cons=cons), al.cast_field_tick())
    damage, = result.damages
    assert damage.breakdown.skill_multiplier == pytest.approx(param('combat3', 'param1'))
    assert state_of(after).mark == (cons >= 2)
    # 二命的印记不激活已有印记。
    again, _ = cast(after, al.cast_field_tick())
    assert state_of(again).mark == (cons >= 2) and state_of(again).precision == 0


@pytest.mark.parametrize('cons, ascension, heals', [(0, 0, 0), (0, 1, 1), (4, 1, 2)])
def test_tugarin_heals_active_and_lowest(cons, ascension, heals):
    r = request(cons=cons, ascension=ascension)
    hp = {m.character.id: stats(r, i)['hp'] for i, m in enumerate(r.party)}
    furina = r.party[3].character.id
    r.health_states = {cid: HealthState(current=value * (.3 if cid == furina else 1), maximum=value)
                       for cid, value in hp.items()}
    after, result = cast(r, al.cast_tugarin(), active=1)
    damage, = result.damages
    assert damage.breakdown.skill_multiplier == pytest.approx(param('combat3', 'param2'))
    assert len(result.healings) == heals
    attack = stats(r, 0)['attack']
    if heals:
        assert result.healings[0].target_id == r.party[1].character.id
        assert result.healings[0].healing.amount == pytest.approx(attack * 1.2, rel=1e-6)
    if heals == 2:
        assert result.healings[1].target_id == furina
        assert result.healings[1].healing.amount == pytest.approx(attack * .6, rel=1e-6)


def stellar_damage(source=ODETTE):
    return ReactionDamageRequest(reaction=Reaction.STELLAR_CONDUCT, element='cryo', origin='direct',
                                 contributors=[ReactionContributor(source_id=source, base_damage=1)])


@pytest.mark.parametrize('state, active, expected', [
    (AlyoshaState(precision=1, radiance='stellar_conduct'), 1, 20),
    (AlyoshaState(precision=2, radiance='stellar_conduct'), 1, 40),
    (AlyoshaState(precision=1, radiance='stellar_swirl'), 1, None),
    (AlyoshaState(precision=0, radiance='stellar_conduct'), 1, None),
    (AlyoshaState(precision=1, radiance='stellar_conduct'), 2, None)])
def test_stellar_radiance_boosts_active_contributor(state, active, expected):
    r = request(cons=6, state=state, active_index=active)
    damage = stellar_damage()
    mechanics.prepare_reaction_damage(r, damage, ActionEffects())
    modifiers = damage.contributors[0].modifiers
    if expected is None:
        assert not modifiers
    else:
        assert modifiers[0].damage_bonus == pytest.approx(expected / 100)


def test_electro_related_reactions_for_c1():
    assert electro_related(ReactionEvent(source_id=ID, reaction=Reaction.SUPERCONDUCT, elements=['cryo', 'electro']))
    assert electro_related(ReactionEvent(source_id=ID, reaction=Reaction.SWIRL, elements=['anemo', 'electro']))
    assert not electro_related(ReactionEvent(source_id=ID, reaction=Reaction.SWIRL, elements=['anemo', 'cryo']))
    assert not electro_related(ReactionEvent(source_id=ID, reaction=Reaction.MELT, elements=['pyro', 'cryo']))


def test_unknown_action_and_expiry_key_are_rejected():
    with pytest.raises(ValueError, match='Unsupported Alyosha action'):
        cast(request(), DEFINITION.action('nope', 10, 'base'))
    with pytest.raises(ValueError, match='Unknown Alyosha effect'):
        mechanics.expire_alyosha(request(), 'nope')


def test_state_and_inputs_roundtrip():
    state = AlyoshaState(mark=True, precision=2, skill_level=13, field=True, radiance='stellar_conduct')
    assert AlyoshaState.model_validate(state.model_dump()) == state


# ---- 按帧战斗 -----------------------------------------------------------------------------------

def battle(steps, *, cons=0, partners=TEAM, energy=70, seed=0):
    party = [PartyMember(character=alyosha(), constellation=cons, talents=Talents()),
             *(PartyMember(character=load_character(p)) for p in partners)]
    out = simulate_battle(BattleRequest(party=party, rotations=[Rotation(steps=steps)], log_mode='full',
                                        damage_mode='expected', equipment_states={'alyosha': {'energy': energy}},
                                        seed=seed))
    assert out.completed, out.error
    return out


def act(action, **kwargs):
    return ActionCommand(action=action, **kwargs)


def logs(out, kind, actor=ID):
    return [e for e in out.logs if e.kind == kind and (actor is None or e.actor == actor)]


def state_logs(out, key):
    return [(e.frame, e.details['operation']) for e in logs(out, 'state') if e.details.get('key') == key]


@pytest.mark.parametrize('action, hit, cooldown', [('skill', 18, 16), ('skill_hold', 113, 111)])
def test_battle_skill_timing_particles_and_delayed_mark(action, hit, cooldown):
    out = battle([act(action), Wait(frames=60)])
    damage, = logs(out, 'damage')
    assert damage.frame == hit
    assert logs(out, 'cooldown')[0].details['ready_frame'] == cooldown + 900
    particles, = logs(out, 'particles_spawn')
    assert particles.details['count'] == 5 and particles.details['element'] == 'electro'
    assert state_logs(out, 'alyosha.mark') == [(hit + 6, 'refresh')]


@pytest.mark.parametrize('cons, ticks', [(0, 7), (2, 10)])
def test_battle_field_ticks_and_tugarin(cons, ticks):
    out = battle([act('burst'), Wait(frames=1300)], cons=cons)
    fields = [e.frame for e in logs(out, 'damage') if e.details['action'] == 'field_tick']
    dogs = [e.frame for e in logs(out, 'damage') if e.details['action'] == 'tugarin']
    assert fields == [79 + 118 * i for i in range(ticks)]
    assert dogs == [f + 39 for f in fields]
    assert out.final_state['characters'][str(ID)]['field'] is False  # 持续时间结束
    if cons >= 2:
        # 二命：每次猎场伤害施加印记，图加林随后 6 帧激活（叠到猎者之准）。
        assert (fields[0], 'refresh') in state_logs(out, 'alyosha.mark')
        assert (dogs[0] + 6, 'refresh') in state_logs(out, 'alyosha.precision')
    else:
        assert not state_logs(out, 'alyosha.precision')


def test_battle_normal_combo_mark_activated_by_tugarin_buffs_active():
    out = battle([act('burst'), *(act('normal') for _ in range(4)), Wait(frames=200)])
    n4 = next(e.frame for e in logs(out, 'damage') if e.details['action'] == 'normal_attack_4')
    assert (n4 + 6, 'refresh') in state_logs(out, 'alyosha.mark')
    dog = next(e.frame for e in logs(out, 'damage') if e.details['action'] == 'tugarin' and e.frame > n4 + 6)
    assert (dog + 6, 'refresh') in state_logs(out, 'alyosha.precision')
    assert out.final_state['characters'][str(ID)]['precision'] == 1


def test_battle_c1_energy_on_electro_reaction_once_per_18s():
    from gi_simulator import Swap
    steps = [Swap(actor='odette'), act('skill'), Swap(actor='alyosha'), act('skill'), Wait(frames=60),
             act('normal'), act('normal'), act('normal'), act('normal'), Wait(frames=120)]
    for cons, expected in ((0, 0), (1, 1)):
        out = battle(steps, cons=cons, energy=0)
        c1 = [e for e in logs(out, 'energy') if '寒谷轰雷' in json.dumps(e.details, ensure_ascii=False)]
        assert len(c1) == expected


def test_battle_is_deterministic():
    steps = [act('skill'), act('burst'), *(act('normal') for _ in range(4)), Wait(frames=600)]
    first, second = battle(steps, cons=6), battle(steps, cons=6)
    assert first.total_damage == pytest.approx(second.total_damage)
