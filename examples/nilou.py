"""Run with python -m examples.nilou. 绽放队的按帧战斗：旋舞步完成后金杯的丰馈让绽放生成丰穰之核。"""
from gi_simulator import (PartyMember, BattleRequest, Rotation, ActionCommand, Swap, Wait, load_character,
                          simulate_battle)


def main():
    party = [PartyMember(character=load_character(k)) for k in ('nilou', 'nahida', 'sangonomiyakokomi', 'xingqiu')]
    steps = [Swap(actor='nahida'), ActionCommand(action='skill'), Swap(actor='nilou'),
             *[ActionCommand(action='skill') for _ in range(4)], ActionCommand(action='burst'),
             Swap(actor='sangonomiyakokomi'), ActionCommand(action='skill'), Wait(frames=600)]
    battle = simulate_battle(BattleRequest(party=party, damage_mode='expected', rotations=[Rotation(steps=steps)]))
    print('按帧战斗:', battle.completed, battle.error or '')
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1])[:8]:
        print(f'  {name}: {amount:.0f}')


if __name__ == '__main__':
    main()
