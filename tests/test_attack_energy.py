"""普攻与重击命中回能：按武器类型的概率、失败递增、12 帧间隔、切人重置与开关。"""
import pytest

from gi_simulator import ActionCommand, BattleRequest, PartyMember, Rotation, Wait, load_character, simulate_battle
from gi_simulator.battle import attack_energy

XINGQIU = 10000025


def run(steps, *, enabled=True, seed=0, party=('xingqiu', 'furina')):
    members = [PartyMember(character=load_character(k)) for k in party]
    return simulate_battle(BattleRequest(party=members, rotations=[Rotation(steps=steps)], log_mode='full', seed=seed,
                                         normal_attack_energy=enabled,
                                         equipment_states={k: {'energy': 0} for k in party}))


def gains(out):
    return [e for e in out.logs if e.kind == 'energy' and e.details['reason'] == attack_energy.REASON]


def test_normal_hits_restore_flat_energy_with_gate():
    out = run([ActionCommand(action='normal')] * 15 + [Wait(frames=30)])
    assert out.completed, out.error
    found = gains(out)
    assert found and all(e.actor == XINGQIU for e in found)
    assert all(e.details['after'] - e.details['before'] == pytest.approx(1) for e in found)  # 不受充能效率影响
    frames = [e.frame for e in found]
    assert all(b - a >= attack_energy.GATE_FRAMES for a, b in zip(frames, frames[1:]))
    assert any('Normal/charged attack hits' in a for a in out.assumptions)


def test_disabled_and_skills_do_not_restore():
    assert not gains(run([ActionCommand(action='normal')] * 15, enabled=False))
    assert not gains(run([ActionCommand(action='skill'), Wait(frames=60)]))


@pytest.mark.parametrize('weapon,base,step', [('WEAPON_SWORD_ONE_HAND', .10, .05), ('WEAPON_CATALYST', 0, .10),
                                              ('WEAPON_POLE', 0, .04)])
def test_chance_tables(weapon, base, step):
    assert attack_energy.BASE_CHANCE.get(weapon, 0) == base and attack_energy.CHANCE_STEP[weapon] == step


def test_swap_resets_chance():
    # 切人时调用 reset()：全队概率回到按武器类型的初始值（单手剑 10%）。
    from gi_simulator.battle.runtime import Battle
    battle = Battle(BattleRequest(party=[PartyMember(character=load_character('xingqiu')),
                                         PartyMember(character=load_character('furina'))],
                                  rotations=[Rotation(steps=[Wait(frames=1)])]))
    battle.attack_energy.chance[XINGQIU] = .5
    battle.attack_energy.reset()
    assert battle.attack_energy.chance[XINGQIU] == pytest.approx(.10)
