"""Run with python -m examples.sucrose. 显式动作由调用方确认元素转化与时间；最后一段用按帧战斗自动调度。"""
from gi_simulator import (
    ActionRequest, PartyMember, BattleRequest, Rotation, ActionCommand, Swap, Wait,
    load_character, artifacts_from_stats, calculate_action, apply_action_result, simulate_battle,
)
from gi_simulator.skills.sucrose import actions as sucrose
from gi_simulator.skills.sucrose.mechanics import absorb_element

SUCROSE_ID = 10000043


def step(request, action):
    request.action = action
    result = calculate_action(request, print_buffs=True)
    return apply_action_result(request, result)


def main():
    artifacts = artifacts_from_stats(
        main_stats=dict(sands='elemental_mastery', goblet='elemental_mastery', circlet='elemental_mastery'),
        substats={'elemental_mastery': 100, 'energy_recharge': 30}, sets={})
    party = [PartyMember(character=load_character('sucrose'), constellation=6, artifacts=artifacts),
             PartyMember(character=load_character('xingqiu')), PartyMember(character=load_character('kaedeharakazuha'))]
    request = ActionRequest(action=sucrose.cast_skill(), party=party)
    request = step(request, sucrose.cast_skill())  # 突破四：其他队员获得砂糖元素精通的 20%
    request = step(request, sucrose.cast_burst())
    request = absorb_element(request, 'hydro')  # 调用方确认大型风灵接触水元素；六命全队水伤 +20%
    request = step(request, sucrose.cast_field_tick())

    battle = simulate_battle(BattleRequest(
        party=party,
        rotations=[Rotation(steps=[
            # 先由行秋附着水元素，大型风灵随后转化为水元素。
            Swap(actor='xingqiu'), ActionCommand(action='skill'), Swap(actor='sucrose'), ActionCommand(action='burst'),
            ActionCommand(action='skill'), ActionCommand(action='skill'), Swap(actor='xingqiu'),
            ActionCommand(action='burst'), Wait(frames=360),
        ])]))
    print('按帧战斗:', battle.completed, battle.error or '')
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1]):
        print(f'  {name}: {amount:.0f}')


if __name__ == '__main__':
    main()
