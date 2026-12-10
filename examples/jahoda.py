"""Run with python -m examples.jahoda. 显式接口演示秘藏瓶、猫猫球与协调器；最后一段按帧战斗演示月感电队。"""
from gi_simulator import (
    ActionRequest, PartyMember, BattleRequest, Rotation, ActionCommand, Swap, Wait,
    load_character, artifacts_from_stats, calculate_action, apply_action_result, simulate_battle,
)
from gi_simulator.skills.jahoda import actions as jahoda
from gi_simulator.skills.jahoda.models import JahodaInputs

JAHODA_ID = 10000124


def main():
    artifacts = artifacts_from_stats(
        main_stats=dict(sands='attack_percent', goblet='anemo_damage_bonus', circlet='crit_damage'),
        substats={'attack_percent': 20, 'crit_rate': 30, 'crit_damage': 60})
    party = [PartyMember(character=load_character('flins')), PartyMember(character=load_character('columbina')),
             PartyMember(character=load_character('jahoda'), artifacts=artifacts, constellation=2),
             PartyMember(character=load_character('ineffa'))]
    # 显式接口：施放战技并说明秘藏瓶吸收了雷元素且已装满（装满伤害；月兆·满辉时开始发射猫猫球）。
    request = ActionRequest(action=jahoda.cast_skill(), party=party, caster_index=2, active_index=2,
                            character_inputs={JAHODA_ID: JahodaInputs(absorb='electro', filled=True)})
    result = calculate_action(request)
    request = apply_action_result(request, result)
    print('秘藏瓶装满:', [f'{d.expected:.0f}' for d in result.damages])
    # 猫猫球：秘藏瓶吸收的元素造成伤害，调用方按 116 帧间隔自行调用。
    result = calculate_action(request.model_copy(update={'action': jahoda.cast_background('meowball')}))
    print('猫猫球:', f'{result.damages[0].expected:.0f}')
    # 协调器：突破一按队伍元素构成（雷元素最多）增加一个协调器；robot_attack 为吸收元素时固定的攻击力。
    request = request.model_copy(update={'action': jahoda.cast_background('robot_electro'),
                                         'character_inputs': {JAHODA_ID: JahodaInputs(robot_attack=1500)}})
    result = calculate_action(request)
    print('协调器（雷）:', f'{result.damages[0].expected:.0f}')

    battle = simulate_battle(BattleRequest(
        party=party, damage_mode='expected', equipment_states={'jahoda': {'energy': 70}},
        rotations=[Rotation(steps=[
            Swap(actor='ineffa'), ActionCommand(action='skill'), Swap(actor='jahoda'),
            ActionCommand(action='skill'), ActionCommand(action='burst'), Swap(actor='flins'),
            ActionCommand(action='skill'), *[ActionCommand(action='normal') for _ in range(4)], Wait(frames=300),
        ])]))
    print('按帧战斗:', battle.completed, battle.error or '')
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1])[:8]:
        print(f'  {name}: {amount:.0f}')


if __name__ == '__main__':
    main()
