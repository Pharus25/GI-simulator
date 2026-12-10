"""Run with python -m examples.kamisatoayaka. 显式动作由调用方推进时间；最后一段用按帧战斗自动调度。"""
from gi_simulator import (
    ActionRequest, PartyMember, BattleRequest, Rotation, ActionCommand, Wait,
    load_character, artifacts_from_stats, calculate_action, apply_action_result, simulate_battle,
)
from gi_simulator.skills.ayaka import actions as ayaka
from gi_simulator.skills.ayaka.mechanics import expire_ayaka

AYAKA_ID = 10000002


def main():
    artifacts = artifacts_from_stats(
        main_stats=dict(sands='attack_percent', goblet='cryo_damage_bonus', circlet='crit_damage'),
        substats={'crit_rate': 30, 'crit_damage': 50, 'attack_percent': 20}, sets={})
    request = ActionRequest(action=ayaka.cast_skill(), party=[
        PartyMember(character=load_character('kamisatoayaka'), constellation=0, artifacts=artifacts),
        PartyMember(character=load_character('shenhe')),
    ])
    # 冰华：冰元素范围伤害，突破一使六秒内普攻与重击增伤。
    request = apply_action_result(request, calculate_action(request, print_buffs=True))

    # 霰步：冰元素附着与五秒冰元素附魔，突破四获得冰伤加成。
    request.action = ayaka.cast_senho()
    request = apply_action_result(request, calculate_action(request))
    request.action = ayaka.cast_charged_attack()
    result = calculate_action(request, print_buffs=True)
    request = apply_action_result(request, result)
    print('附魔重击三段:', [round(d.expected) for d in result.damages])

    # 显式接口没有时钟：调用方确认五秒后附魔结束。
    request = expire_ayaka(request, 'infusion')
    print('附魔结束:', request.character_states[AYAKA_ID].infusion)

    battle = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('kamisatoayaka'), constellation=2, artifacts=artifacts),
               PartyMember(character=load_character('shenhe'))],
        equipment_states={'kamisatoayaka': {'energy': 80}}, damage_mode='expected',
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'), ActionCommand(action='burst'), ActionCommand(action='dash'),
            *[ActionCommand(action=a) for a in ('normal', 'normal', 'charged_attack')] * 2, Wait(frames=300),
        ])]))
    print('按帧战斗:', battle.completed, battle.error or '')
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1]):
        print(f'  {name}: {amount:.0f}')


if __name__ == '__main__':
    main()
