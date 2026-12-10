"""未竟的遐思：描述校验、二件套攻击力、四件套按层数增伤、按帧战斗的燃烧检查（gcsim enemyCheck：每 30 帧，超过 6 秒
未见燃烧每秒减 1 层，见到燃烧每秒加 1 层）。"""
from pathlib import Path

import pytest

from gi_simulator import (ActionCommand, ActionRequest, ActionTiming, BattleRequest, PartyMember, Rotation, Skill, Wait,
                          artifacts_from_stats, load_character, simulate_battle)
from gi_simulator.data.upstream import read_json
from gi_simulator.engine.member_stats import collect_member_buffs
from gi_simulator.equipment.artifacts.unfinishedreverie.definition import KEY, MECHANISMS, SOURCE
from gi_simulator.equipment.artifacts.unfinishedreverie.models import UnfinishedReverieState
from gi_simulator.equipment.artifacts.unfinishedreverie.validation import validate_record
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.extensions.registry import equipment_registration, resolve

FIXTURES = Path(__file__).with_name('fixtures') / 'artifacts'
MAIN = dict(sands='attack_percent', goblet='pyro_damage_bonus', circlet='crit_rate')
BENNETT = 10000032


def party(pieces=4):
    return [PartyMember(character=load_character('bennett'),
                        artifacts=artifacts_from_stats(main_stats=MAIN, substats={}, sets={KEY: pieces})),
            PartyMember(character=load_character('nahida'))]


def bonus(r):
    return [b.damage_bonus for b in collect_member_buffs(r, 0) if b.name.startswith('未竟的遐思') and not b.name.endswith('件套')]


def test_registration_description_and_mechanisms():
    assert equipment_registration(SOURCE).identity == 15036
    validate_record(read_json(f'ChineseSimplified/artifacts/{KEY}.json', FIXTURES))
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


def test_two_piece_and_stack_bonus():
    two = ActionRequest(action=Skill(name='x', multiplier=0, element='none'), party=party(2))
    assert any(b.attack_percent == pytest.approx(.18) for b in collect_member_buffs(two, 0))
    assert not bonus(two)
    r = ActionRequest(action=Skill(name='x', multiplier=0, element='none'), party=party())
    assert bonus(r) == [pytest.approx(.5)]  # 开场已脱离战斗：满 5 层
    r.equipment_states[BENNETT] = EquipmentState(effects={SOURCE: UnfinishedReverieState(stacks=2)})
    assert bonus(r) == [pytest.approx(.2)]
    r.equipment_states[BENNETT] = EquipmentState(effects={SOURCE: UnfinishedReverieState(stacks=0)})
    assert not bonus(r)


def hit(actor, element):
    return ActionCommand(actor=actor, action=Skill(name=element, element=element, multiplier=0),
                         timing=ActionTiming(duration_frames=0, hit_frames=[0], aura_units=1, icd_frames=0))


def changes(result):
    return [(log.frame, log.details['stacks']) for log in result.logs if log.kind == 'artifact_effect'
            and log.details.get('effect') == 'unfinishedreverie.stacks']


def run(steps):
    result = simulate_battle(BattleRequest(party=party(), rotations=[Rotation(steps=steps)], log_mode='full'))
    assert result.completed, result.error
    return result


def test_battle_stacks_decay_without_burning_and_recover_while_burning():
    # 开场未见过燃烧（gcsim lastF = -1）：第 360 帧起减层；每次变化后 60 帧内不变（严格大于），检查每 30 帧一次，
    # 因此每 90 帧变化一次（gcsim 同）。
    result = run([Wait(frames=800)])
    assert changes(result) == [(360, 4), (450, 3), (540, 2), (630, 1), (720, 0)]
    # 第 700 帧点燃：第 720 帧的检查看到燃烧，加 1 层，之后每 90 帧再加 1 层。
    result = run([Wait(frames=700), hit('bennett', 'dendro'), hit('bennett', 'pyro'), hit('bennett', 'pyro'),
                  Wait(frames=300)])
    assert changes(result) == [(360, 4), (450, 3), (540, 2), (630, 1), (720, 2), (810, 3)]
    assert result.final_state['equipment'][str(BENNETT)]['effects'][SOURCE]['stacks'] == 3
