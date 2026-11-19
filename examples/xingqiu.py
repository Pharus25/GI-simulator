"""Run with python -m examples.xingqiu. 显式动作由调用方推进时间；最后一段用按帧战斗自动调度。"""
from gi_simulator import (
    ActionRequest, PartyMember, BattleRequest, Rotation, ActionCommand, Swap, Wait, Skill,
    load_character, artifacts_from_stats, calculate_action, apply_action_result, simulate_battle,
)
from gi_simulator.skills.xingqiu import actions as xingqiu
from gi_simulator.skills.xingqiu.mechanics import expire_xingqiu

XINGQIU_ID = 10000025


def main():
    artifacts = artifacts_from_stats(
        main_stats=dict(sands='attack_percent', goblet='hydro_damage_bonus', circlet='crit_rate'),
        substats={'attack_percent': 20, 'crit_rate': 20, 'crit_damage': 80, 'energy_recharge': 40}, sets={})
    request = ActionRequest(action=xingqiu.cast_burst(), party=[
        PartyMember(character=load_character('xingqiu'), constellation=6, artifacts=artifacts),
        PartyMember(character=load_character('skirk')),
    ])
    request = apply_action_result(request, calculate_action(request))
    # 四命：虹剑势期间战技伤害提升 50%。
    request.action = xingqiu.cast_skill()
    request = apply_action_result(request, calculate_action(request, print_buffs=True))

    # 切到丝柯克：调用方确认她开始普通攻击并且剑雨限频已过，依次召唤三波剑雨（2/3/5 柄）。
    request = request.model_copy(update={'active_index': 1})
    for _ in range(3):
        request.action = xingqiu.cast_sword_rain()
        result = calculate_action(request)
        request = apply_action_result(request, result)
        print('剑雨:', len(result.damages), '柄', [e.amount for e in result.energy_events])

    # 丝柯克受到 1000 点伤害：雨帘剑减伤并破碎（虹剑势期间数量不变），之后结算突破一治疗。
    hit = request.model_copy(update={'caster_index': 1, 'incoming_damage': 1000,
                                     'action': Skill(name='受击', multiplier=0, element='none')})
    result = calculate_action(hit)
    print('受到伤害:', result.incoming_damage_after_reduction)
    request = apply_action_result(hit, result)
    request = request.model_copy(update={'caster_index': 0, 'action': xingqiu.cast_rain_sword_heal()})
    result = calculate_action(request)
    print('雨帘剑治疗:', result.healings[0].healing.amount)
    request = expire_xingqiu(apply_action_result(request, result), 'stance')

    battle = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('xingqiu'), constellation=6, artifacts=artifacts),
               PartyMember(character=load_character('skirk'))],
        rotations=[Rotation(steps=[
            ActionCommand(action='burst'), ActionCommand(action='skill'), Swap(actor='skirk'),
            ActionCommand(action='skill'), *[ActionCommand(action='normal') for _ in range(20)], Wait(frames=60),
        ])]))
    print('按帧战斗:', battle.completed, battle.error or '')
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1]):
        print(f'  {name}: {amount:.0f}')


if __name__ == '__main__':
    main()
