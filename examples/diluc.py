"""Run with python -m examples.diluc. 显式动作由调用方推进逆焰之刃段数与状态到期；最后一段用按帧战斗自动调度。"""
from gi_simulator import (
    ActionRequest, PartyMember, BattleRequest, Rotation, ActionCommand, Swap, Wait,
    load_character, artifacts_from_stats, calculate_action, apply_action_result, simulate_battle,
)
from gi_simulator.skills.diluc import actions as diluc
from gi_simulator.skills.diluc.mechanics import activate_c4, expire_diluc


def step(request, action, **kwargs):
    request.action = action
    for key, value in kwargs.items():
        setattr(request, key, value)
    result = calculate_action(request, print_buffs=True)
    return apply_action_result(request, result)


def main():
    artifacts = artifacts_from_stats(
        main_stats=dict(sands='attack_percent', goblet='pyro_damage_bonus', circlet='crit_damage'),
        substats={'attack_percent': 20, 'elemental_mastery': 80, 'crit_rate': 10, 'crit_damage': 40},
        sets={'crimsonwitchofflames': 4})
    party = [PartyMember(character=load_character('diluc'), constellation=6, artifacts=artifacts),
             PartyMember(character=load_character('xingqiu')), PartyMember(character=load_character('bennett'))]
    request = ActionRequest(action=diluc.cast_burst(), party=party)
    request = step(request, diluc.cast_burst(dot=4))          # 火元素附魔；突破四火伤 +20%
    request = step(request, diluc.cast_skill())               # 第一段；六命：接下来 2 次普攻强化
    request = step(request, diluc.cast_normal_attack(1))      # 附魔：火元素普攻
    request = activate_c4(request)                            # 调用方确认距上一段命中 2 秒
    request = step(request, diluc.cast_skill())               # 第二段，四命 +40%
    request = expire_diluc(request, 'skill_window')           # 4 秒内未施放第三段：回到第一段
    request = step(request, diluc.cast_normal_attack(2), incoming_damage=500)   # 二命：受到伤害叠加一层

    battle = simulate_battle(BattleRequest(
        party=party, equipment_states={'diluc': {'energy': 40}},
        rotations=[Rotation(steps=[
            Swap(actor='xingqiu'), ActionCommand(action='skill'), ActionCommand(action='burst'),
            Swap(actor='bennett'), ActionCommand(action='burst'), Swap(actor='diluc'), ActionCommand(action='burst'),
            ActionCommand(action='skill'), ActionCommand(action='normal'), ActionCommand(action='skill'),
            ActionCommand(action='normal'), ActionCommand(action='skill'), ActionCommand(action='normal'),
            ActionCommand(action='normal'), Wait(frames=120),
        ])]))
    print('按帧战斗:', battle.completed, battle.error or '')
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1]):
        print(f'  {name}: {amount:.0f}')


if __name__ == '__main__':
    main()
