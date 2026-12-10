"""Run with python -m examples.prune. 显式接口演示战技扩散后的重新施放、振铃鼓舞与寻猎模式；最后一段按帧战斗演示星反应队。"""
from gi_simulator import (
    ActionRequest, PartyMember, BattleRequest, Rotation, ActionCommand, Swap, Wait,
    load_character, load_weapon, artifacts_from_stats, calculate_action, apply_action_result, simulate_battle,
)
from gi_simulator.skills.prune import actions as prune
from gi_simulator.skills.prune.mechanics import collect_buffs
from gi_simulator.skills.prune.models import PruneInputs, PruneState

PRUNE_ID = 10000132


def main():
    artifacts = artifacts_from_stats(
        main_stats=dict(sands='attack_percent', goblet='anemo_damage_bonus', circlet='crit_damage'),
        substats={'attack_percent': 50, 'flat_attack': 200, 'crit_rate': 30, 'crit_damage': 60})
    party = [PartyMember(character=load_character('prune'), artifacts=artifacts, constellation=2,
                         weapon=load_weapon('kagurasverity')),
             PartyMember(character=load_character('odette')), PartyMember(character=load_character('alyosha')),
             PartyMember(character=load_character('sandrone'))]
    # 显式接口：声明战技扩散了冰元素（按帧战斗由反应事件判定），随后重新施放咚锵锵·裁魔之惩。
    request = ActionRequest(action=prune.cast_skill(), party=party, character_states={PRUNE_ID: PruneState()},
                            character_inputs={PRUNE_ID: PruneInputs(element='cryo')})
    result = calculate_action(request)
    request = apply_action_result(request, result).model_copy(update={'character_inputs': {}})
    print(f'叮铃铃·猎魔之音: {result.damages[0].expected:.0f}  可重新施放={request.character_states[PRUNE_ID].recast}')
    result = calculate_action(request.model_copy(update={'action': prune.cast_skill_recast()}))
    request = apply_action_result(request, result)
    state = request.character_states[PRUNE_ID]
    print(f'咚锵锵·裁魔之惩: {result.damages[0].expected:.0f}  振铃鼓舞={state.rally} 伤害提升 {state.rally_bonus:.1f}%')
    print('奥黛塔获得:', [b.name for b in collect_buffs(request, 1)])
    # 寻猎模式：二命寻猎魔女随诱巫饵铃命中叠加（按帧战斗自动安排饵铃、突破一誓锤与四命弹跳）。
    request = apply_action_result(request, calculate_action(request.model_copy(update={'action': prune.cast_burst()})))
    for _ in range(3):
        result = calculate_action(request.model_copy(update={'action': prune.cast_bell()}))
        request = apply_action_result(request, result)
    print(f'诱巫饵铃: {result.damages[0].expected:.0f}  寻猎魔女攻击力 +{request.character_states[PRUNE_ID].c2_attack:.0f}%')

    battle = simulate_battle(BattleRequest(
        party=party, damage_mode='expected', equipment_states={'prune': {'energy': 70}},
        rotations=[Rotation(steps=[
            Swap(actor='odette'), ActionCommand(action='skill'), ActionCommand(action='burst'),
            ActionCommand(action='skill'), Swap(actor='prune'), ActionCommand(action='skill'),
            ActionCommand(action='skill'), ActionCommand(action='burst'), Swap(actor='alyosha'),
            ActionCommand(action='skill'), Swap(actor='sandrone'), ActionCommand(action='skill'),
            ActionCommand(action='charged_attack'), Wait(frames=600),
        ])]))
    print('按帧战斗:', battle.completed, battle.error or '')
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1])[:8]:
        print(f'  {name}: {amount:.0f}')


if __name__ == '__main__':
    main()
