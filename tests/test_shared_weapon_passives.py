"""同效果武器复用：西风长枪、西风秘典、西风猎弓（西风剑规则），祭礼残章（祭礼剑规则）；来源与逐段输入按各自武器键区分。"""
import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, HitContext, PartyMember, Rotation, Wait,
                          calculate_action, load_character, load_weapon, simulate_battle)
from gi_simulator.equipment.weapons.favonius.definition import (
    CODEX_MECHANISMS,
    GREATSWORD_MECHANISMS,
    LANCE_MECHANISMS,
    WARBOW_MECHANISMS,
)
from gi_simulator.equipment.weapons.favonius.models import FavoniusInputs
from gi_simulator.equipment.weapons.sacrificial_sword.definition import FRAGMENTS_MECHANISMS
from gi_simulator.equipment.weapons.sacrificial_sword.models import SacrificialInputs
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.skills.shenhe import actions as shenhe
from gi_simulator.skills.sucrose import actions as sucrose
from gi_simulator.skills.jahoda import actions as jahoda


@pytest.mark.parametrize('key,identity,mechanisms', [('favoniuslance', 13407, LANCE_MECHANISMS),
                                                     ('favoniuscodex', 14401, CODEX_MECHANISMS),
                                                     ('favoniuswarbow', 15401, WARBOW_MECHANISMS),
                                                     ('favoniusgreatsword', 12401, GREATSWORD_MECHANISMS),
                                                     ('sacrificialfragments', 14403, FRAGMENTS_MECHANISMS)])
def test_registration_and_mechanisms(key, identity, mechanisms):
    assert equipment_registration(f'weapon:{key}').identity == identity
    assert mechanisms[0]['id'].startswith(f'weapon:{key}.')
    for mechanism in mechanisms:
        assert resolve(mechanism['implementation'])
    for refinement in range(1, 6):
        load_weapon(key, refinement=refinement)


@pytest.mark.parametrize('character,key,action', [('shenhe', 'favoniuslance', shenhe.cast_normal_attack(1)),
                                                  ('sucrose', 'favoniuscodex', sucrose.cast_normal_attack(1)),
                                                  ('jahoda', 'favoniuswarbow', jahoda.cast_normal_attack(1))])
def test_favonius_particles_use_own_key(character, key, action):
    member = load_character(character)
    r = ActionRequest(action=action, party=[PartyMember(character=member, weapon=load_weapon(key))],
                      hit_contexts=[HitContext(critical=True, equipment_inputs={member.id: {f'weapon:{key}': FavoniusInputs(
                          ready=True, proc=True)}})])
    result = calculate_action(r)
    (event,) = [e for e in result.energy_events if e.kind == 'particles']
    assert event.amount == 3 and event.reason.endswith('顺风而行') and event.reason.startswith(
        {'favoniuslance': '西风长枪', 'favoniuscodex': '西风秘典', 'favoniuswarbow': '西风猎弓'}[key])
    with pytest.raises(ValueError, match='favonius_ready'):
        calculate_action(r.model_copy(update={'hit_contexts': [HitContext(critical=True)]}))


def test_sacrificial_fragments_reset():
    member = load_character('sucrose')
    r = ActionRequest(action=sucrose.cast_skill(), party=[PartyMember(character=member, weapon=load_weapon('sacrificialfragments'))],
                      hit_contexts=[HitContext(equipment_inputs={member.id: {'weapon:sacrificialfragments': SacrificialInputs(
                          ready=True, proc=True)}})])
    result = calculate_action(r)
    assert [e.key for e in result.state_events if e.key.startswith('sacrificial.')] == ['sacrificial.reset', 'sacrificial.cooldown']


def test_battle_sacrificial_fragments_rolls():
    out = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('sucrose'), weapon=load_weapon('sacrificialfragments', refinement=5))],
        rotations=[Rotation(steps=[ActionCommand(action='skill'), Wait(frames=60)])], log_mode='full', seed=3))
    assert out.completed, out.error
