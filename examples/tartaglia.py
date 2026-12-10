"""Run with python -m examples.tartaglia. 显式动作演示断流与断流·闪 / 斩 / 爆；最后一段用按帧战斗自动调度国际队。"""
from gi_simulator import (
    ActionRequest, PartyMember, BattleRequest, Rotation, ActionCommand, Swap, Wait,
    load_character, load_weapon, artifacts_from_stats, calculate_action, apply_action_result, simulate_battle,
)
from gi_simulator.models.actions import HitContext
from gi_simulator.skills.tartaglia import actions as tartaglia
from gi_simulator.skills.tartaglia.mechanics import expire_tartaglia

TEAM = ('xiangling', 'bennett', 'kaedeharakazuha')
ID = 10000033


def party(artifacts, cons=0):
    return [PartyMember(character=load_character('tartaglia'), constellation=cons, artifacts=artifacts,
                        weapon=load_weapon('aquasimulacra')),
            *(PartyMember(character=load_character(key)) for key in TEAM)]


def step(request, action, **update):
    request = request.model_copy(update={'action': action, **update})
    result = calculate_action(request)
    return apply_action_result(request, result), result


def main():
    artifacts = artifacts_from_stats(
        main_stats=dict(sands='attack_percent', goblet='hydro_damage_bonus', circlet='crit_rate'),
        substats={'attack_percent': 30, 'crit_rate': 25, 'crit_damage': 60}, sets={'heartofdepth': 4})
    request = ActionRequest(action=tartaglia.cast('charged_attack'), party=party(artifacts))
    # 第一发满蓄力瞄准射击施加断流；第二发命中处于断流的敌人，引发三段断流·闪（追加攻击）。
    request, first = step(request, tartaglia.cast('charged_attack'))
    request, second = step(request, tartaglia.cast('charged_attack'))
    print('满蓄力瞄准射击:', round(first.damages[0].expected), '断流:', request.character_states[ID].riptide,
          '断流·闪:', [f.skill.name for f in second.followups])
    request, skill = step(request, tartaglia.cast_skill())
    print('魔王武装·狂澜:', round(skill.damages[0].expected), '近战状态:', request.character_states[ID].melee)
    request, n1 = step(request, tartaglia.cast('melee_normal_attack_1'), hit_contexts=[HitContext(critical=True)])
    print('近战普攻一段:', round(n1.damages[0].expected), '断流·斩:', [f.skill.name for f in n1.followups])
    # 断流·斩间隔（1.5 秒）中尽灭水光不引发断流·爆：显式接口由调用方推进到期。
    request = expire_tartaglia(request, 'slash_icd')
    request, burst = step(request, tartaglia.cast('burst_melee'))
    print('尽灭水光:', round(burst.damages[0].expected), '断流·爆:', [f.skill.name for f in burst.followups])

    battle = simulate_battle(BattleRequest(
        party=party(artifacts), damage_mode='expected',
        equipment_states={'tartaglia': {'energy': 60}, 'xiangling': {'energy': 80}, 'bennett': {'energy': 60},
                          'kaedeharakazuha': {'energy': 60}},
        rotations=[Rotation(steps=[
            ActionCommand(action='charged_attack'), Swap(actor='bennett'), ActionCommand(action='burst'),
            ActionCommand(action='skill'), Swap(actor='kaedeharakazuha'), ActionCommand(action='skill'),
            Swap(actor='xiangling'), ActionCommand(action='burst'), ActionCommand(action='skill'),
            Swap(actor='tartaglia'), ActionCommand(action='skill'),
            *[ActionCommand(action=a) for a in ('normal',) * 6 + ('charged_attack',)] * 2,
            ActionCommand(action='burst'), Wait(frames=120),
        ])]))
    print('按帧战斗:', battle.completed, battle.error or '', round(battle.total_damage))
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1])[:6]:
        print(f'  {name}: {amount:.0f}')


if __name__ == '__main__':
    main()
