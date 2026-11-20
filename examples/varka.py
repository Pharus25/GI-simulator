"""Run with python -m examples.varka. 显式动作由调用方推进四风将起的恢复时间；最后一段用按帧战斗自动调度。"""
from gi_simulator import (
    ActionRequest, PartyMember, BattleRequest, Rotation, ActionCommand, Wait,
    load_character, artifacts_from_stats, calculate_action, apply_action_result, simulate_battle,
)
from gi_simulator.skills.varka import actions as varka
from gi_simulator.skills.varka.mechanics import advance_four_winds

VARKA_ID = 10000128


def step(request, action):
    request.action = action
    result = calculate_action(request, print_buffs=True)
    return apply_action_result(request, result)


def main():
    artifacts = artifacts_from_stats(
        main_stats=dict(sands='attack_percent', goblet='anemo_damage_bonus', circlet='crit_damage'),
        substats={'attack_percent': 40, 'crit_rate': 40, 'crit_damage': 40}, sets={})
    party = [PartyMember(character=load_character('varka'), constellation=1, artifacts=artifacts),
             PartyMember(character=load_character('xingqiu')), PartyMember(character=load_character('yelan')),
             PartyMember(character=load_character('kaedeharakazuha'))]
    # 两名水元素与两名风元素：突破一使狂飙突进的攻击造成 220% 伤害。
    request = ActionRequest(action=varka.cast_skill(), party=party)
    request = step(request, varka.cast_skill())  # 一命：额外一次四风将起与歌中的佳酿
    request = step(request, varka.cast_skill())  # 四风将起，佳酿使其造成 200% 伤害
    for n in (1, 2, 3):
        request = step(request, varka.cast_normal_attack(n))
    request = advance_four_winds(request, 3)  # 调用方推进三秒
    state = request.character_states[VARKA_ID]
    print('四风将起可用次数:', state.charges, '剩余恢复:', round(state.recovery, 2))

    battle = simulate_battle(BattleRequest(
        party=party,
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'), ActionCommand(action='skill'), *[ActionCommand(action='normal')] * 5,
            ActionCommand(action='charged_attack'), ActionCommand(action='burst'), Wait(frames=60),
        ])]))
    print('按帧战斗:', battle.completed, battle.error or '')
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1]):
        print(f'  {name}: {amount:.0f}')


if __name__ == '__main__':
    main()
