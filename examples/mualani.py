"""Run with python -m examples.mualani. 显式动作由调用方叠浪势充能、推进豚豚球拾取；最后一段用按帧战斗自动调度。"""
from gi_simulator import (
    ActionRequest, PartyMember, BattleRequest, Rotation, ActionCommand, Wait,
    load_character, artifacts_from_stats, calculate_action, apply_action_result, simulate_battle,
)
from gi_simulator.skills.mualani import actions as mualani
from gi_simulator.skills.mualani.mechanics import expire_mualani, gain_momentum

MUALANI_ID = 10000102
TEAM = ('xilonen', 'bennett', 'kaedeharakazuha')


def party(artifacts):
    return [PartyMember(character=load_character('mualani'), artifacts=artifacts),
            *(PartyMember(character=load_character(key)) for key in TEAM)]


def main():
    artifacts = artifacts_from_stats(
        main_stats=dict(sands='hp_percent', goblet='hydro_damage_bonus', circlet='crit_damage'),
        substats={'hp_percent': 30, 'crit_rate': 30, 'crit_damage': 60}, sets={'obsidiancodex': 4})
    request = ActionRequest(action=mualani.cast_skill(), party=party(artifacts))
    request = apply_action_result(request, calculate_action(request))
    # 显式接口不模拟移动：调用方按实际接触次数叠浪势充能，3 层时施放巨浪鲨鲨撕咬。
    for _ in range(3):
        gain_momentum(request.character_states[MUALANI_ID])
    request = request.model_copy(update={'action': mualani.cast_bite(surging=True)})
    result = calculate_action(request)
    request = apply_action_result(request, result)
    print('巨浪鲨鲨撕咬:', round(result.damages[0].expected))
    request = expire_mualani(request, 'puffer')
    print('拾取豚豚球后夜魂值:', request.character_states[MUALANI_ID].nightsoul)

    # 按帧战斗：行走 / 冲刺 / 跳跃中接触敌人自动叠层（walk_<帧数> 为行走指定帧数）。
    battle = simulate_battle(BattleRequest(
        party=party(artifacts), damage_mode='expected',
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'), ActionCommand(action='walk_90'), ActionCommand(action='normal'),
            ActionCommand(action='walk_130'), ActionCommand(action='normal'), ActionCommand(action='burst'),
            Wait(frames=200),
        ])]))
    print('按帧战斗:', battle.completed, battle.error or '')
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1]):
        print(f'  {name}: {amount:.0f}')


if __name__ == '__main__':
    main()
