"""Run with python -m examples.illuga. 显式接口演示执灯之誓与夜莺之歌；最后一段按帧战斗演示月结晶队。"""
from gi_simulator import (
    ActionRequest, PartyMember, BattleRequest, Rotation, ActionCommand, Skill, Swap, Wait,
    load_character, artifacts_from_stats, calculate_action, apply_action_result, simulate_battle,
)
from gi_simulator.skills.illuga import actions as illuga
from gi_simulator.skills.illuga.models import IllugaState

ILLUGA_ID = 10000127


def main():
    artifacts = artifacts_from_stats(
        main_stats=dict(sands='elemental_mastery', goblet='elemental_mastery', circlet='crit_damage'),
        substats={'elemental_mastery': 100, 'crit_rate': 30, 'crit_damage': 60})
    party = [PartyMember(character=load_character('illuga'), artifacts=artifacts, constellation=2),
             PartyMember(character=load_character('zibai')), PartyMember(character=load_character('columbina')),
             PartyMember(character=load_character('furina'))]
    # 衔莺破晓：岩元素伤害（元素精通 + 防御力），队伍其他角色获得执灯之誓。
    request = ActionRequest(action=illuga.cast_skill(), party=party, character_states={ILLUGA_ID: IllugaState()})
    result = calculate_action(request)
    print('衔莺破晓:', f'{result.damages[0].expected:.0f}')
    request = apply_action_result(request, result)
    # 鉴照无影：获得魇夜的莺歌；附近有月结晶的月笼时额外获得 15 层夜莺之歌。
    request = request.model_copy(update={'action': illuga.cast_burst(), 'moondrift': True})
    request = apply_action_result(request, calculate_action(request))
    print('夜莺之歌层数:', request.character_states[ILLUGA_ID].stacks)
    # 兹白在场上的一次岩元素普攻：消耗 1 层，按叶洛亚的元素精通提升伤害。
    hit = Skill(name='岩元素普攻', multiplier=100, element='geo', damage_type='normal')
    request = request.model_copy(update={'action': hit, 'caster_index': 1, 'active_index': 1})
    result = calculate_action(request)
    print('夜莺之歌加伤:', f'{result.damages[0].breakdown.additive_base_damage:.0f}')

    battle = simulate_battle(BattleRequest(
        party=party, damage_mode='expected', log_mode='full',
        rotations=[Rotation(steps=[
            Swap(actor='furina'), ActionCommand(action='skill'), Swap(actor='columbina'),
            ActionCommand(action='skill'), Swap(actor='illuga'), ActionCommand(action='skill'),
            ActionCommand(action='burst'), Swap(actor='zibai'), ActionCommand(action='skill'),
            *[ActionCommand(action='normal') for _ in range(4)], Wait(frames=30), ActionCommand(action='skill'),
            Wait(frames=120),
        ])]))
    print('按帧战斗:', battle.completed, battle.error or '')
    print('剩余夜莺之歌:', battle.final_state['characters'][str(ILLUGA_ID)]['stacks'])
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1])[:8]:
        print(f'  {name}: {amount:.0f}')


if __name__ == '__main__':
    main()
