"""Run with python -m examples.fischl. 显式动作由调用方结算奥兹每次攻击；最后一段用按帧战斗自动调度激化队。"""
from gi_simulator import (
    ActionRequest, PartyMember, BattleRequest, Rotation, ActionCommand, Swap, Wait,
    load_character, artifacts_from_stats, calculate_action, apply_action_result, simulate_battle,
)
from gi_simulator.skills.fischl import actions as fischl

TEAM = ('raidenshogun', 'nahida', 'kukishinobu')


def party(artifacts, cons=0):
    return [PartyMember(character=load_character('fischl'), constellation=cons, artifacts=artifacts),
            *(PartyMember(character=load_character(key)) for key in TEAM)]


def main():
    artifacts = artifacts_from_stats(
        main_stats=dict(sands='attack_percent', goblet='electro_damage_bonus', circlet='crit_rate'),
        substats={'attack_percent': 30, 'crit_rate': 20, 'crit_damage': 60}, sets={'goldentroupe': 4})
    request = ActionRequest(action=fischl.cast_skill(), party=party(artifacts))
    result = calculate_action(request)
    request = apply_action_result(request, result)
    print('召唤伤害:', round(result.damages[0].expected))
    # 显式接口：奥兹的攻击由调用方按需要的次数执行（菲谢尔在后台时黄金剧团加成生效）。
    tick = calculate_action(request.model_copy(update={'action': fischl.cast_oz_tick(), 'active_index': 1}))
    print('奥兹攻击（后台）:', round(tick.damages[0].expected))

    battle = simulate_battle(BattleRequest(
        party=party(artifacts, cons=6), damage_mode='expected',
        rotations=[Rotation(steps=[
            Swap(actor='nahida'), ActionCommand(action='skill'), Swap(actor='fischl'), ActionCommand(action='skill'),
            Swap(actor='raidenshogun'), ActionCommand(action='skill'), ActionCommand(action='burst'),
            *[ActionCommand(action='normal') for _ in range(6)], Wait(frames=300),
        ])]))
    print('按帧战斗:', battle.completed, battle.error or '')
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1])[:6]:
        print(f'  {name}: {amount:.0f}')


if __name__ == '__main__':
    main()
