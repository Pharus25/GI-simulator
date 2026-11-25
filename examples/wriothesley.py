"""Run with python -m examples.wriothesley. 显式动作需先初始化生命值；最后一段用按帧战斗自动调度冻结队。"""
from gi_simulator import (
    ActionRequest, PartyMember, BattleRequest, Rotation, ActionCommand, Swap, Wait,
    load_character, load_weapon, artifacts_from_stats, calculate_action, apply_action_result, simulate_battle,
)
from gi_simulator.engine.health import initialize_health
from gi_simulator.skills.wriothesley import actions as wriothesley

TEAM = ('furina', 'kaedeharakazuha', 'shenhe')
ID = 10000086


def party(artifacts, cons=0):
    return [PartyMember(character=load_character('wriothesley'), constellation=cons, artifacts=artifacts,
                        weapon=load_weapon('cashflowsupervision')),
            *(PartyMember(character=load_character(key)) for key in TEAM)]


def step(request, action):
    request = request.model_copy(update={'action': action})
    result = calculate_action(request)
    return apply_action_result(request, result), result


def main():
    artifacts = artifacts_from_stats(
        main_stats=dict(sands='attack_percent', goblet='cryo_damage_bonus', circlet='crit_damage'),
        substats={'attack_percent': 30, 'crit_rate': 30, 'crit_damage': 60}, sets={'marechausseehunter': 4})
    request = initialize_health(ActionRequest(action=wriothesley.cast('skill'), party=party(artifacts)))
    request, _ = step(request, wriothesley.cast('skill'))
    # 显式接口没有时钟：0.1 秒的扣血间隔由调用方推进到期（mechanics.expire_wriothesley），这里连续出手只扣一次。
    for index in range(1, 4):
        request, normal = step(request, wriothesley.cast(f'normal_attack_{index}'))
        health = request.health_states[ID]
        print(f'强化斥逐拳 {index}:', round(normal.damages[0].expected), f'生命值 {health.current / health.maximum:.0%}',
              '检偿之敕:', request.character_states[ID].edict)
    request.health_states[ID].current = request.health_states[ID].maximum * .5
    request, vault = step(request, wriothesley.cast('charged_attack'))
    print('惩戒·凌跃拳:', round(vault.damages[0].expected),
          f'治疗后生命值 {request.health_states[ID].current / request.health_states[ID].maximum:.0%}')

    battle = simulate_battle(BattleRequest(
        party=party(artifacts), damage_mode='expected',
        rotations=[Rotation(steps=[
            Swap(actor='furina'), ActionCommand(action='skill'), ActionCommand(action='burst'),
            Swap(actor='shenhe'), ActionCommand(action='skill'), ActionCommand(action='burst'),
            Swap(actor='kaedeharakazuha'), ActionCommand(action='skill'), ActionCommand(action='high_plunge'),
            ActionCommand(action='burst'), Swap(actor='wriothesley'), ActionCommand(action='skill'),
            ActionCommand(action='burst'),
            *[ActionCommand(action=a) for a in ('normal',) * 4 + ('charged_attack',)] * 4, Wait(frames=120),
        ])]))
    print('按帧战斗:', battle.completed, battle.error or '', round(battle.total_damage))
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1])[:6]:
        print(f'  {name}: {amount:.0f}')


if __name__ == '__main__':
    main()
