"""Run with python -m examples.xiangling. 显式动作由调用方推进时间；最后一段用按帧战斗自动调度。"""
from gi_simulator import (
    ActionRequest, PartyMember, BattleRequest, Rotation, ActionCommand, Swap, Wait,
    load_character, artifacts_from_stats, calculate_action, apply_action_result, simulate_battle,
)
from gi_simulator.skills.xiangling import actions as xiangling
from gi_simulator.skills.xiangling.mechanics import pick_up_chili


def main():
    artifacts = artifacts_from_stats(
        main_stats=dict(sands='energy_recharge', goblet='pyro_damage_bonus', circlet='crit_rate'),
        substats={'crit_rate': 25, 'crit_damage': 60, 'energy_recharge': 30}, sets={})
    request = ActionRequest(action=xiangling.cast_skill(), party=[
        PartyMember(character=load_character('xiangling'), constellation=6, artifacts=artifacts),
        PartyMember(character=load_character('xingqiu')),
    ])
    # 锅巴出击：喷火作为持续效果描述（锁定面板），一命降低火抗。
    request = apply_action_result(request, calculate_action(request))
    request.action = xiangling.cast_guoba_tick()
    request = apply_action_result(request, calculate_action(request, print_buffs=True))
    # 显式接口：锅巴消失后由调用方确认拾取辣椒。
    chili = pick_up_chili(request)
    print('辣椒:', [(e.effect_id, e.target_index, e.duration) for e in chili.applied_effects])

    battle = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('xiangling'), constellation=6, artifacts=artifacts),
               PartyMember(character=load_character('xingqiu'))],
        equipment_states={'xiangling': {'energy': 80}}, damage_mode='expected',
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'), ActionCommand(action='burst'), Swap(actor='xingqiu'), Wait(frames=900),
        ])]))
    print('按帧战斗:', battle.completed, battle.error or '')
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1]):
        print(f'  {name}: {amount:.0f}')


if __name__ == '__main__':
    main()
