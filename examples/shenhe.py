"""Run with python -m examples.shenhe. 显式动作由调用方推进时间；最后一段用按帧战斗自动调度。"""
from gi_simulator import (
    ActionRequest, PartyMember, BattleRequest, Rotation, ActionCommand, Swap, Wait,
    load_character, artifacts_from_stats, calculate_action, apply_action_result, simulate_battle,
)
from gi_simulator.skills.shenhe import actions as shenhe
from gi_simulator.skills.shenhe.mechanics import expire_shenhe
from gi_simulator.skills.skirk import actions as skirk

SHENHE_ID = 10000063


def main():
    artifacts = artifacts_from_stats(
        main_stats=dict(sands='attack_percent', goblet='attack_percent', circlet='attack_percent'),
        substats={'attack_percent': 40, 'energy_recharge': 30}, sets={})
    request = ActionRequest(action=shenhe.cast_skill_hold(), party=[
        PartyMember(character=load_character('shenhe'), constellation=2, artifacts=artifacts),
        PartyMember(character=load_character('skirk')),
    ])
    # 长按：全队七次冰翎；突破四使全队普攻、重击、下落增伤。
    result = calculate_action(request, print_buffs=True)
    request = apply_action_result(request, result)
    print('冰翎剩余:', request.character_states[SHENHE_ID].quill)

    request.action = shenhe.cast_burst()
    result = calculate_action(request, print_buffs=True)
    request = apply_action_result(request, result)

    # 切到丝柯克：她的冰元素伤害消耗自己的冰翎，并获得领域内场上角色的增益。
    request = request.model_copy(update={'caster_index': 1, 'active_index': 1,
                                         'action': skirk.cast_skill()})
    request = apply_action_result(request, calculate_action(request))
    request.action = skirk.cast_flash_normal_attack_1()
    result = calculate_action(request, print_buffs=True)
    request = apply_action_result(request, result)
    print('冰翎剩余:', request.character_states[SHENHE_ID].quill)

    # 显式接口没有时钟：调用方确认十五秒后冰翎到期。
    request = expire_shenhe(request, 'quill')
    print('到期后:', request.character_states[SHENHE_ID].quill)

    battle = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('shenhe'), constellation=1, artifacts=artifacts),
               PartyMember(character=load_character('skirk'))],
        equipment_states={'shenhe': {'energy': 80}},
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'), ActionCommand(action='skill'), ActionCommand(action='burst'),
            Swap(actor='skirk'), ActionCommand(action='skill'),
            *[ActionCommand(action='normal') for _ in range(5)], Wait(frames=600),
        ])]))
    print('按帧战斗:', battle.completed, battle.error or '')
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1]):
        print(f'  {name}: {amount:.0f}')


if __name__ == '__main__':
    main()
