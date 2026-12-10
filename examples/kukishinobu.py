"""Run with python -m examples.kukishinobu. 超绽放队：久岐忍的越祓草轮把草原核转化为超绽放。"""
from gi_simulator import (PartyMember, BattleRequest, Rotation, ActionCommand, Swap, Wait, load_character,
                          simulate_battle)


def main():
    party = [PartyMember(character=load_character(k)) for k in ('nahida', 'kukishinobu', 'xingqiu', 'yelan')]
    steps = [ActionCommand(action='skill'), ActionCommand(action='burst'), Swap(actor='kukishinobu'),
             ActionCommand(action='skill'), Swap(actor='xingqiu'), ActionCommand(action='skill'),
             ActionCommand(action='burst'), Swap(actor='yelan'), ActionCommand(action='burst'), ActionCommand(action='skill'),
             Swap(actor='nahida'), *[ActionCommand(action='normal') for _ in range(8)], Wait(frames=300)]
    battle = simulate_battle(BattleRequest(party=party, damage_mode='expected', rotations=[Rotation(steps=steps)]))
    print('按帧战斗:', battle.completed, battle.error or '')
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1])[:8]:
        print(f'  {name}: {amount:.0f}')


if __name__ == '__main__':
    main()
