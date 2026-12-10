"""Run with python -m examples.alhaitham. 显式动作由调用方结算光幕攻击与爆发后的琢光镜；最后一段用按帧战斗自动调度激化队。"""
from gi_simulator import (
    ActionRequest, PartyMember, BattleRequest, Rotation, ActionCommand, Swap, Wait,
    load_character, load_weapon, artifacts_from_stats, calculate_action, apply_action_result, simulate_battle,
)
from gi_simulator.skills.alhaitham import actions as alhaitham

TEAM = ('fischl', 'nahida', 'kukishinobu')
ID = 10000078


def party(artifacts, cons=0):
    return [PartyMember(character=load_character('alhaitham'), constellation=cons, artifacts=artifacts,
                        weapon=load_weapon('lightoffoliarincision')),
            *(PartyMember(character=load_character(key)) for key in TEAM)]


def step(request, action):
    request = request.model_copy(update={'action': action})
    result = calculate_action(request)
    return apply_action_result(request, result), result


def main():
    artifacts = artifacts_from_stats(
        main_stats=dict(sands='elemental_mastery', goblet='dendro_damage_bonus', circlet='crit_rate'),
        substats={'elemental_mastery': 80, 'crit_rate': 20, 'crit_damage': 60}, sets={'gildeddreams': 4})
    request = ActionRequest(action=alhaitham.cast_skill(), party=party(artifacts))
    request, skill = step(request, alhaitham.cast_skill())
    mirrors = request.character_states[ID].mirrors
    print('突进伤害:', round(skill.damages[0].expected), '琢光镜:', mirrors)
    # 显式接口：普攻转为草元素伤害；光幕攻击由调用方按触发时的琢光镜数量执行。
    request, normal = step(request, alhaitham.cast_normal_attack(1))
    print('普攻一段（草元素）:', round(normal.damages[0].expected))
    request, projection = step(request, alhaitham.cast_projection(mirrors))
    print(f'{mirrors} 枚光幕攻击:', [round(d.expected) for d in projection.damages])
    request, burst = step(request, alhaitham.cast_burst())
    print(f'爆发（消耗 {mirrors} 枚）: {len(burst.damages)} 次，每次 {round(burst.damages[0].expected)}')

    battle = simulate_battle(BattleRequest(
        party=party(artifacts), damage_mode='expected',
        rotations=[Rotation(steps=[
            Swap(actor='nahida'), ActionCommand(action='skill'), Swap(actor='fischl'), ActionCommand(action='skill'),
            Swap(actor='kukishinobu'), ActionCommand(action='skill'), Swap(actor='alhaitham'),
            ActionCommand(action='skill'), ActionCommand(action='burst'),
            *[ActionCommand(action=a) for a in ('normal', 'normal', 'normal', 'charged_attack') * 3], Wait(frames=200),
        ])]))
    print('按帧战斗:', battle.completed, battle.error or '')
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1])[:6]:
        print(f'  {name}: {amount:.0f}')


if __name__ == '__main__':
    main()
