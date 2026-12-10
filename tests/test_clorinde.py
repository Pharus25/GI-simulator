"""克洛琳德：固定数据、夜巡与驰猎 / 贯夜、生命之契与治疗转化、流涌之刃、突破天赋、命座与按帧战斗。"""
import json
import shutil
from pathlib import Path

import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, calculate_action, load_character, simulate_battle)
from gi_simulator.engine.health import initialize_health
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.events import ReactionEvent
from gi_simulator.skills import collect_character_buffs
from gi_simulator.skills.clorinde import actions as cl
from gi_simulator.skills.clorinde import mechanics
from gi_simulator.skills.clorinde.definition import DEFINITION, MECHANISMS
from gi_simulator.skills.clorinde.validation import validate_data

ID = 10000098
FIXTURES = Path(__file__).with_name('fixtures') / 'clorinde'
TALENTS = json.loads((FIXTURES / 'stats/talents.json').read_text())['clorinde']


def param(combat, name, level=10):
    return TALENTS[combat][name][level - 1]


def request(cons=0, bond=0.0):
    r = initialize_health(ActionRequest(action=cl.cast('skill'), party=[
        PartyMember(character=load_character('clorinde'), constellation=cons),
        PartyMember(character=load_character('fischl'))]))
    r.health_states[ID].bond = r.health_states[ID].maximum * bond
    return r


def step(r, action, **update):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': 0, 'active_index': 0, **update})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def state(r):
    return r.character_states[ID]


def ratio(result, index=0):
    b = result.damages[index].breakdown
    return b.skill_multiplier * b.talent_multiplier


def bond(r):
    return r.health_states[ID].bond_ratio


def keys(result):
    return [f.skill.source.key for f in result.followups]


def test_fixture_validation_and_registration():
    validate_data(FIXTURES)
    registration = character_registration('clorinde')
    assert registration.energy_max == 60 and registration.constellation_id == 9801
    assert registration.skill_casts == ('impale',)
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('key', [k for k, c in DEFINITION.components.items() if c.fixed_multiplier is None])
def test_components_from_pinned_fixture(key):
    combat, name, _, _ = DEFINITION.components[key].rule
    assert cl.damage(key, level=10).multiplier == pytest.approx(param(combat, name))


def test_validation_rejects_changed_assumptions(tmp_path):
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    path = tmp_path / 'ChineseSimplified/talents/clorinde.json'
    data = json.loads(path.read_text())
    data['passive1']['description'] = data['passive1']['description'].replace('1800', '2000')
    path.write_text(json.dumps(data, ensure_ascii=False))
    with pytest.raises(ValueError, match='passive1'):
        validate_data(tmp_path)


def test_vigil_swift_hunt_and_bond():
    r, _ = step(request(), cl.cast('skill'))
    assert state(r).vigil
    with pytest.raises(ValueError, match='charged'):
        step(r, cl.cast('charged_attack'))
    r, shot = step(r, cl.cast('vigil_normal_attack_1'))
    # 生命之契低于 100%：穿透射击，赋予 35% 生命之契，并降下流涌之刃（10 秒一次）。
    assert ratio(shot) == pytest.approx(param('combat2', 'param2')) and bond(r) == pytest.approx(.35)
    assert keys(shot) == ['surging_blade'] and not state(r).surging_ready
    r, _ = step(r, cl.cast('vigil_normal_attack_1'))
    r, _ = step(r, cl.cast('vigil_normal_attack_1'))
    assert bond(r) == pytest.approx(1.05)
    r, normal = step(r, cl.cast('vigil_normal_attack_1'))
    assert ratio(normal) == pytest.approx(param('combat2', 'param1')) and bond(r) == pytest.approx(1.05)


@pytest.mark.parametrize('start,key,hits,heal', [(0, 'param4', 1, 0), (.5, 'param5', 1, 1.04),
                                                 (1.2, 'param7', 3, 1.1)])
def test_impale_forms(start, key, hits, heal):
    r, _ = step(request(bond=start), cl.cast('skill'))
    r.health_states[ID].current = r.health_states[ID].maximum * .2
    r, result = step(r, cl.cast('impale'))
    assert [ratio(result, i) for i in range(len(result.damages))] == pytest.approx([param('combat2', key)] * hits)
    # 治疗量按生命之契计算，先抵消生命之契，剩余部分恢复生命值。
    healed = r.health_states[ID].current / r.health_states[ID].maximum - .2
    assert bond(r) == pytest.approx(0) and healed == pytest.approx(max(0, start * heal - start), abs=1e-6)


def test_vigil_converts_other_healing_into_bond():
    from gi_simulator.models.healing import HealingResult
    r, _ = step(request(), cl.cast('skill'))
    phase = None
    healing = HealingResult(name='other', amount=1000, scaling_stat_value=0, multiplier=0, flat=1000, healing_bonus=0,
                            incoming_healing_bonus=0)
    mechanics.modify_healing(r.model_copy(update={'caster_index': 1}), phase, healing, 0, ActionEffects())
    assert healing.amount == 0 and state(r).pending_bond == pytest.approx(1000)  # 突破四：100%
    mechanics.after_healing(r, phase, ActionEffects())
    assert r.health_states[ID].bond == pytest.approx(1000) and state(r).pending_bond == 0


def test_a1_reactions_and_flat_damage():
    r, _ = step(request(), cl.cast('skill'))
    effects = ActionEffects()
    for reaction, elements in (('aggravate', ['electro', 'dendro']), ('swirl', ['anemo', 'electro']),
                               ('swirl', ['anemo', 'pyro']), ('quicken', ['electro', 'dendro'])):
        mechanics.on_event(r, ReactionEvent(source_id=10000031, reaction=reaction, elements=elements), effects)
    assert state(r).a1_slots == [0, 1, 2]
    # 满层时刷新最早的一层（gcsim）。
    mechanics.on_event(r, ReactionEvent(source_id=10000031, reaction='overloaded', elements=['electro', 'pyro']), effects)
    assert state(r).a1_slots == [1, 2, 0]
    r = mechanics.expire_clorinde(r, 'a1_1')
    assert state(r).a1_slots == [2, 0]
    r, shot = step(r, cl.cast('vigil_normal_attack_1'))
    # 两层：攻击力的 20%×2（未达 1800 上限）。
    from gi_simulator.engine.member_stats import resolve_member_stats
    attack = resolve_member_stats(r, 0)['attack']
    assert shot.damages[0].breakdown.additive_base_damage == pytest.approx(min(attack * .4, 1800))


def test_a4_crit_and_c4_burst():
    r, _ = step(request(bond=1.0), cl.cast('skill'))
    r, _ = step(r, cl.cast('vigil_normal_attack_1'))
    r, _ = step(r, cl.cast('impale'))  # 生命之契不低于 100% 时被治疗清除：一层
    assert state(r).a4_slots == [0]
    crit = [b for b in collect_character_buffs(r, 0) if b.name.startswith('契令的酬偿')]
    assert crit[0].crit_rate == pytest.approx(.1)
    c4, burst = step(request(4, bond=.5), cl.cast('burst'))
    # 爆发先赋予生命之契（120%），命中时每 1% 生命之契增伤 2%，至多 200%。
    assert bond(c4) == pytest.approx(.5 + param('combat3', 'param2'))
    bonus = [u.values['damage_bonus'] for u in burst.damages[0].buff_usages if u.name == '「铭记泪，生命与仁爱」']
    assert bonus == [pytest.approx(2.0)]


def test_c1_shades_and_c6():
    r, _ = step(request(1), cl.cast('skill'))
    r, shot = step(r, cl.cast('vigil_normal_attack_1'))
    assert keys(shot).count('c1_shade') == 2 and not state(r).c1_ready
    r, again = step(r, cl.cast('vigil_normal_attack_1'))
    assert 'c1_shade' not in keys(again)
    c6, _ = step(request(6, bond=1.2), cl.cast('skill'))
    assert state(c6).c6 and state(c6).c6_shades == 6
    assert any(b.name == '「为此，勿将希望弃扬」' for b in collect_character_buffs(c6, 0))
    c6, full = step(c6, cl.cast('impale'))
    assert keys(full).count('c6_glimbright') == 1 and state(c6).c6_shades == 5


# ---- 按帧战斗 ---------------------------------------------------------------------------------

def battle(steps, cons=0):
    party = [PartyMember(character=load_character('clorinde'), constellation=cons),
             PartyMember(character=load_character('fischl'))]
    out = simulate_battle(BattleRequest(party=party, rotations=[Rotation(steps=steps)], log_mode='full',
                                        damage_mode='expected'))
    assert out.completed, out.error
    return out


def starts(out):
    return [(e.frame, e.details['action']) for e in out.logs if e.kind == 'action_start' and e.actor == ID]


def test_battle_vigil_mapping_and_frames():
    out = battle([ActionCommand(action=a) for a in ('skill', 'normal', 'normal', 'normal', 'skill', 'normal')]
                 + [Wait(frames=60)])
    user = [(f, a) for f, a in starts(out) if a.startswith(('skill', 'vigil_normal', 'impale'))]
    assert [a for _, a in user] == ['skill', *(f'vigil_normal_attack_{i}' for i in (1, 2, 3)), 'impale',
                                    'vigil_normal_attack_1']
    frames = [f for f, _ in user]
    # gcsim：战技→普攻 31 帧；驰猎三段衔接 18 / 17 帧，第三段→战技 11 帧；贯夜→普攻 24 帧。
    assert [b - a for a, b in zip(frames, frames[1:])] == [31, 18, 17, 11, 24]
    hits = [e.frame for e in out.logs if e.kind == 'damage' and e.details['action'] == 'impale']
    assert hits == [frames[4] + 11] * 3  # 三发后生命之契达到 105%：贯夜·契令
    blades = [e.frame for e in out.logs if e.kind == 'damage' and e.details['action'] == 'surging_blade']
    assert blades == [frames[1] + 8 + 42]


def test_battle_swap_ends_vigil():
    out = battle([ActionCommand(action='skill'), ActionCommand(action='normal'), Swap(actor='fischl'), Wait(frames=30)])
    assert out.final_state['characters'][str(ID)]['vigil'] is False
    spawns = [e for e in out.logs if e.kind == 'particles_spawn' and e.actor == ID]
    assert len(spawns) == 1
