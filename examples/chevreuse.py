"""Run with python -m examples.chevreuse. 显式动作由调用方提供超载通知；最后一段用按帧战斗自动调度超载队。"""
from gi_simulator import (
    ActionRequest, PartyMember, BattleRequest, Rotation, ActionCommand, Swap, Wait, ReactionEvent,
    load_character, artifacts_from_stats, calculate_action, apply_action_result, record_combat_events, simulate_battle,
)
from gi_simulator.skills.chevreuse import actions as chevreuse

TEAM = ('raidenshogun', 'xiangling', 'bennett')


def party(artifacts):
    return [PartyMember(character=load_character('chevreuse'), artifacts=artifacts),
            *(PartyMember(character=load_character(key)) for key in TEAM)]


def main():
    artifacts = artifacts_from_stats(
        main_stats=dict(sands='hp_percent', goblet='hp_percent', circlet='hp_percent'),
        substats={'hp_percent': 30, 'energy_recharge': 30}, sets={'noblesseoblige': 4})
    request = ActionRequest(action=chevreuse.cast_skill(), party=party(artifacts))
    # 显式接口：队伍触发超载的通知由调用方提供，夏沃蕾据此获得超量装药弹头。
    request = apply_action_result(request, record_combat_events(request, [
        ReactionEvent(source_id='raidenshogun', reaction='overloaded', elements=['pyro', 'electro'])]))
    request = request.model_copy(update={'action': chevreuse.cast_skill(hold=True)})
    result = calculate_action(request)
    print('超量装药弹头:', round(result.damages[0].expected))
    print('攻击力提升:', [(e.target_index, round(e.buff.attack_percent * 100, 1)) for e in result.applied_effects])

    battle = simulate_battle(BattleRequest(
        party=party(artifacts), damage_mode='expected',
        rotations=[Rotation(steps=[
            Swap(actor='raidenshogun'), ActionCommand(action='skill'), Swap(actor='xiangling'),
            ActionCommand(action='burst'), ActionCommand(action='skill'), Swap(actor='chevreuse'),
            ActionCommand(action='burst'), ActionCommand(action='skill_hold'), Swap(actor='raidenshogun'),
            ActionCommand(action='burst'), *[ActionCommand(action='normal') for _ in range(6)], Wait(frames=200),
        ])]))
    print('按帧战斗:', battle.completed, battle.error or '')
    for name, amount in sorted(battle.damage_by_character.items(), key=lambda item: -item[1]):
        print(f'  {name}: {amount:.0f}')


if __name__ == '__main__':
    main()
