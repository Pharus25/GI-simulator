"""Run with python -m examples.citlali. 显式动作由调用方推进时间；最后一段用按帧战斗自动调度。"""
from gi_simulator import (
    ActionRequest, PartyMember, BattleRequest, Rotation, ActionCommand, Swap, Wait, ReactionEvent,
    load_character, artifacts_from_stats, calculate_action, apply_action_result, make_followup_request,
    record_combat_events, simulate_battle,
)
from gi_simulator.skills.citlali import actions as citlali
from gi_simulator.skills.citlali.mechanics import drain_nightsoul, expire_citlali

CITLALI_ID = 10000107


def show(request, label):
    s = request.character_states[CITLALI_ID]
    print(f'{label}: 夜魂值 {s.nightsoul:.1f}，白燧 {s.opal_fire}，星刃 {s.stellar_blades}，秘律之数 {s.c6_stacks:.1f}')


def main():
    artifacts = artifacts_from_stats(
        main_stats=dict(sands='elemental_mastery', goblet='elemental_mastery', circlet='elemental_mastery'),
        substats={'elemental_mastery': 100, 'energy_recharge': 30}, sets={'scrolloftheheroofcindercity': 4})
    request = ActionRequest(action=citlali.cast_skill(), party=[
        PartyMember(character=load_character('citlali'), constellation=2, artifacts=artifacts),
        PartyMember(character=load_character('furina')),
    ])
    request = apply_action_result(request, calculate_action(request, print_buffs=True))
    show(request, '施放战技后')

    # 冰风暴恢复夜魂值，并返回宿灵之髑追击；调用方按顺序执行追击。
    request.action = citlali.cast_burst()
    result = calculate_action(request, print_buffs=True)
    request = apply_action_result(request, result)
    for followup in result.followups:
        follow = make_followup_request(request, followup)
        request = apply_action_result(follow, calculate_action(follow))
    show(request, '宿灵之髑爆炸后')

    # 调用方确认队伍触发了冻结：突破一减抗并恢复夜魂值（八秒一次）。
    result = record_combat_events(request, [ReactionEvent(source_id='furina', reaction='freeze',
                                                          elements=['hydro', 'cryo'])])
    print('\n'.join(result.buff_log))
    request = apply_action_result(request, result)

    request.action = citlali.cast_frostfall_tick()
    request = apply_action_result(request, calculate_action(request, print_buffs=True))
    request = drain_nightsoul(request, 3)  # 调用方推进三秒白燧
    show(request, '三秒后')
    request = expire_citlali(request, 'blessing')
    show(request, '伊兹帕帕退场')

    battle = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('citlali'), constellation=2, artifacts=artifacts),
               PartyMember(character=load_character('furina'), constellation=1)],
        rotations=[Rotation(steps=[
            Swap(actor='furina'), ActionCommand(action='skill'), ActionCommand(action='burst'),
            Swap(actor='citlali'), ActionCommand(action='skill'), ActionCommand(action='burst'), Wait(frames=1200),
        ])]))
    print('按帧战斗:', battle.completed, battle.error or '')
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1]):
        print(f'  {name}: {amount:.0f}')


if __name__ == '__main__':
    main()
