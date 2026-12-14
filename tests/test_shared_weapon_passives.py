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
from gi_simulator.equipment.weapons.royal.definition import GREATSWORD_MECHANISMS as ROYAL_GREATSWORD_MECHANISMS
from gi_simulator.equipment.weapons.sacrificial_sword.definition import (
    FRAGMENTS_MECHANISMS,
    GREATSWORD_MECHANISMS as SACRIFICIAL_GREATSWORD_MECHANISMS,
)
from gi_simulator.equipment.weapons.sacrificial_sword.models import SacrificialInputs
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.models.weapons import WeaponBuild
from gi_simulator.skills.shenhe import actions as shenhe
from gi_simulator.skills.sucrose import actions as sucrose
from gi_simulator.skills.jahoda import actions as jahoda


@pytest.mark.parametrize('key,identity,mechanisms', [('favoniuslance', 13407, LANCE_MECHANISMS),
                                                     ('favoniuscodex', 14401, CODEX_MECHANISMS),
                                                     ('favoniuswarbow', 15401, WARBOW_MECHANISMS),
                                                     ('favoniusgreatsword', 12401, GREATSWORD_MECHANISMS),
                                                     ('sacrificialfragments', 14403, FRAGMENTS_MECHANISMS),
                                                     ('sacrificialgreatsword', 12403, SACRIFICIAL_GREATSWORD_MECHANISMS),
                                                     ('royalgreatsword', 12404, ROYAL_GREATSWORD_MECHANISMS)])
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


def test_battle_royal_greatsword_stacks_and_clears():
    # 雷泽持宗室大剑：每次命中间隔超过 0.3 秒，未暴击叠层（至多 5 层），暴击清空。
    razor = load_character('razor')

    def run(hits, seed):
        out = simulate_battle(BattleRequest(
            party=[PartyMember(character=razor, weapon=load_weapon('royalgreatsword', refinement=1))],
            rotations=[Rotation(steps=[
                step for _ in range(hits) for step in (ActionCommand(action='normal_attack_1'), Wait(frames=20))
            ])],
            log_mode='full',
            seed=seed,
        ))
        assert out.completed, out.error
        criticals = [e.details['critical'] for e in out.logs if e.kind == 'damage']
        assert len(criticals) == hits
        return criticals, out.final_state['equipment'][str(razor.id)]['effects']['weapon:royalgreatsword']['stacks']

    criticals, stacks = run(3, 0)
    assert not any(criticals) and stacks == 3

    seed = next(seed for seed in range(50) if run(4, seed)[0] == [False, False, False, True])
    assert run(4, seed)[1] == 0
    assert run(3, seed)[1] == 3


def test_battle_sacrificial_greatsword_always_proc_resets_once_per_cooldown():
    # 雷泽持祭礼大剑（always_proc=True）：战技命中后重置冷却，限频内不再重置。
    razor = load_character('razor')
    weapon = WeaponBuild(key='sacrificialgreatsword', refinement=1, always_proc=True)
    second = simulate_battle(BattleRequest(
        party=[PartyMember(character=razor, weapon=weapon)],
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'), Wait(frames=10),
            ActionCommand(action='skill'), Wait(frames=10),
        ])],
        log_mode='full',
        seed=0,
    ))
    assert second.completed, second.error
    resets = [e for e in second.logs if e.kind == 'state' and e.details.get('key') == 'sacrificial.reset']
    assert len(resets) == 1

    third = simulate_battle(BattleRequest(
        party=[PartyMember(character=razor, weapon=weapon)],
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'), Wait(frames=10),
            ActionCommand(action='skill'), Wait(frames=10),
            ActionCommand(action='skill'),
        ])],
        log_mode='full',
        seed=0,
    ))
    assert not third.completed and 'cooldown' in third.error
