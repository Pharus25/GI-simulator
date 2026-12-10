"""Run with python -m examples.nahida. 激化队的按帧战斗：蕴种印与反应触发灭净三业。"""
from gi_simulator import (PartyMember, BattleRequest, Rotation, ActionCommand, Swap, Wait, load_character,
                          simulate_battle)


def main():
    party = [PartyMember(character=load_character(k)) for k in ('nahida', 'raidenshogun', 'xingqiu', 'xiangling')]
    steps = [ActionCommand(action='skill'), ActionCommand(action='burst'), Swap(actor='raidenshogun'),
             ActionCommand(action='skill'), Swap(actor='xingqiu'), ActionCommand(action='skill'), Wait(frames=900)]
    battle = simulate_battle(BattleRequest(party=party, damage_mode='expected', rotations=[Rotation(steps=steps)]))
    print('按帧战斗:', battle.completed, battle.error or '')
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1])[:8]:
        print(f'  {name}: {amount:.0f}')


if __name__ == '__main__':
    main()
