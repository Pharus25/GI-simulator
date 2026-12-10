"""Run with python -m examples.kazuha. 显式动作由调用方确认元素转化与时间；最后一段用按帧战斗自动调度。"""
from gi_simulator import (
    ActionRequest, PartyMember, BattleRequest, Rotation, ActionCommand, Swap, Wait, ReactionEvent,
    load_character, artifacts_from_stats, calculate_action, apply_action_result, record_combat_events,
    simulate_battle,
)
from gi_simulator.skills.kazuha import actions as kazuha
from gi_simulator.skills.kazuha.mechanics import absorb_element


def main():
    artifacts = artifacts_from_stats(
        main_stats=dict(sands='elemental_mastery', goblet='elemental_mastery', circlet='elemental_mastery'),
        substats={'elemental_mastery': 100, 'energy_recharge': 40}, sets={})
    request = ActionRequest(action=kazuha.cast_skill(), party=[
        PartyMember(character=load_character('kaedeharakazuha'), constellation=2, artifacts=artifacts),
        PartyMember(character=load_character('xingqiu')),
    ])
    request = apply_action_result(request, calculate_action(request, print_buffs=True))
    # 调用方确认千早振接触了水元素：乱岚拨止附加 200% 攻击力的水元素伤害。
    request = absorb_element(request, 'skill', 'hydro')
    request.action = kazuha.cast_midare_ranzan()
    request = apply_action_result(request, calculate_action(request, print_buffs=True))

    # 调用方确认万叶触发了水扩散：全队水伤加成按万叶元素精通提高八秒。
    result = record_combat_events(request, [ReactionEvent(source_id='kaedeharakazuha', reaction='swirl',
                                                          elements=['anemo', 'hydro'])])
    print('\n'.join(result.buff_log))
    request = apply_action_result(request, result)

    battle = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('kaedeharakazuha'), constellation=2, artifacts=artifacts),
               PartyMember(character=load_character('xingqiu'))],
        rotations=[Rotation(steps=[
            Swap(actor='xingqiu'), ActionCommand(action='skill'), Swap(actor='kaedeharakazuha'),
            ActionCommand(action='skill'), ActionCommand(action='high_plunge'), ActionCommand(action='burst'),
            Wait(frames=600),
        ])]))
    print('按帧战斗:', battle.completed, battle.error or '')
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1]):
        print(f'  {name}: {amount:.0f}')


if __name__ == '__main__':
    main()
