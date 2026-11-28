"""Run with python -m examples.lanyan. 显式动作由调用方提供转化元素；最后一段用按帧战斗自动调度。"""
from gi_simulator import (
    ActionRequest, PartyMember, BattleRequest, Rotation, ActionCommand, Swap, Wait,
    load_character, artifacts_from_stats, calculate_action, apply_action_result, simulate_battle,
)
from gi_simulator.skills.lanyan import actions as lanyan
from gi_simulator.skills.lanyan.models import LanyanInputs

LANYAN_ID = 10000108


def main():
    artifacts = artifacts_from_stats(
        main_stats=dict(sands='elemental_mastery', goblet='elemental_mastery', circlet='elemental_mastery'),
        substats={'elemental_mastery': 80, 'energy_recharge': 30}, sets={'viridescentvenerer': 4})
    party = [PartyMember(character=load_character('lanyan'), artifacts=artifacts, constellation=1),
             PartyMember(character=load_character('bennett'))]
    # 凤缕随翦舞：显式接口在施放时即接触敌人；突进接触火元素，护盾与翦月环发生元素转化。
    request = ActionRequest(action=lanyan.cast_skill(), party=party,
                            character_inputs={LANYAN_ID: LanyanInputs(absorb='pyro')})
    request = apply_action_result(request, calculate_action(request))
    state = request.character_states[LANYAN_ID]
    print('腾跃:', state.leap_back, '转化元素:', state.absorbed)
    # 腾跃中抛出翦月环：一命额外一枚，每段附加 50% 火元素伤害，突破四按元素精通提升伤害值。
    request = request.model_copy(update={'action': lanyan.cast_ring()})
    result = calculate_action(request)
    print('翦月环:', [f'{d.expected:.0f}' for d in result.damages])

    # 按帧战斗：班尼特的战技附着火元素后，蓝砚战技 → 普攻键位抛出翦月环 → 爆发。
    battle = simulate_battle(BattleRequest(
        party=party, damage_mode='expected', log_mode='full',
        rotations=[Rotation(steps=[
            Swap(actor='bennett'), ActionCommand(action='skill'), Swap(actor='lanyan'),
            ActionCommand(action='skill'), ActionCommand(action='normal'), ActionCommand(action='normal'),
            ActionCommand(action='burst'), Wait(frames=120),
        ])]))
    print('按帧战斗:', battle.completed, battle.error or '')
    for log in battle.logs:
        if log.kind == 'shield':
            print(f'  第 {log.frame} 帧凤缕护盾: {log.details["element"]}，吸收量 {log.details["absorption"]:.0f}')
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1]):
        print(f'  {name}: {amount:.0f}')


if __name__ == '__main__':
    main()
