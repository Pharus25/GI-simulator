"""Run with PYTHONPATH=src python -m examples.barbara. 演示芭芭拉显式动作与按帧战斗。"""
from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    HitContext,
    PartyMember,
    Rotation,
    Swap,
    Wait,
    apply_action_result,
    calculate_action,
    load_character,
    simulate_battle,
)
from gi_simulator.skills.barbara import actions as barbara
from gi_simulator.skills.barbara.mechanics import expire_in_place


def step(request, action, **kwargs):
    request.action = action
    for key, value in kwargs.items():
        setattr(request, key, value)
    result = calculate_action(request, print_buffs=True)
    return apply_action_result(request, result)


def main():
    party = [
        PartyMember(character=load_character('barbara'), constellation=6, talents={'normal': 10, 'skill': 10, 'burst': 10}),
        PartyMember(character=load_character('xiangling'), constellation=6, talents={'normal': 10, 'skill': 10, 'burst': 10}),
        PartyMember(character=load_character('bennett'), constellation=5, talents={'normal': 10, 'skill': 10, 'burst': 10}),
        PartyMember(character=load_character('sucrose'), constellation=6, talents={'normal': 10, 'skill': 10, 'burst': 10}),
    ]
    request = ActionRequest(action=barbara.cast_skill(), party=party)
    request = step(request, barbara.cast_skill())
    request = step(request, barbara.DEFINITION.action('normal_attack_1'), hit_contexts=[HitContext(hit=True)])
    request = step(request, barbara.DEFINITION.action('charged_attack'), hit_contexts=[HitContext(hit=True)])
    request = step(request, barbara.cast_burst())
    expire_in_place(request, 'melody_loop')

    battle = simulate_battle(BattleRequest(
        party=party,
        rotations=[Rotation(steps=[
            Swap(actor='bennett'), ActionCommand(action='skill'), ActionCommand(action='burst'),
            Swap(actor='xiangling'), ActionCommand(action='burst'), ActionCommand(action='skill'),
            Swap(actor='sucrose'), ActionCommand(action='skill'),
            Swap(actor='barbara'), ActionCommand(action='skill'),
            ActionCommand(action='normal'), ActionCommand(action='normal'), ActionCommand(action='charged_attack'),
            ActionCommand(action='burst'),
            Wait(frames=120),
        ])],
    ))
    print('按帧战斗:', battle.completed, battle.error or '')
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1]):
        print(f'  {name}: {amount:.0f}')


if __name__ == '__main__':
    main()
