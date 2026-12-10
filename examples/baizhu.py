"""Run with python -m examples.baizhu. 绽放队中白术的护盾刷新、治疗与木运之岁。"""
from gi_simulator import (PartyMember, BattleRequest, Rotation, ActionCommand, Swap, Wait, load_character,
                          simulate_battle)


def main():
    party = [PartyMember(character=load_character(k)) for k in ('nilou', 'nahida', 'sangonomiyakokomi', 'baizhu')]
    steps = [Swap(actor='baizhu'), ActionCommand(action='skill'), ActionCommand(action='burst'), Swap(actor='nahida'),
             ActionCommand(action='skill'), Swap(actor='nilou'), *[ActionCommand(action='skill') for _ in range(4)],
             Wait(frames=600)]
    battle = simulate_battle(BattleRequest(party=party, damage_mode='expected', rotations=[Rotation(steps=steps)]))
    print('按帧战斗:', battle.completed, battle.error or '')
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1])[:8]:
        print(f'  {name}: {amount:.0f}')


if __name__ == '__main__':
    main()
