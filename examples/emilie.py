"""Run with python -m examples.emilie. 显式动作中创造柔灯之匣、萃集香韵升阶并浸析清露香氛；最后一段用按帧战斗自动调度（班尼特提供燃烧）。"""
from gi_simulator import (
    ActionRequest, PartyMember, BattleRequest, Rotation, ActionCommand, Swap, Wait,
    load_character, calculate_action, apply_action_result, simulate_battle,
)
from gi_simulator.models.actions import HitContext
from gi_simulator.skills.emilie import actions as emilie
from gi_simulator.skills.emilie import mechanics
from gi_simulator.skills.emilie.models import EmilieHitInputs

EMILIE_ID, BENNETT_ID = 10000099, 10000032
TEAM = ('emilie', 'bennett', 'xilonen', 'kinich')


def party():
    return [PartyMember(character=load_character(key)) for key in TEAM]


def main():
    request = ActionRequest(action=emilie.cast_skill(), party=party())
    request = apply_action_result(request, calculate_action(request))
    state = request.character_states[EMILIE_ID]
    member = request.party[0]
    for _ in range(4):  # 显式接口不推进时间：由调用方产生香韵并萃集
        mechanics.generate_scent(state, '示例')
        if mechanics.collect_scents(state, member):
            print('二阶萃集两枚香韵：浸析出清露香氛')
    print('柔灯之匣品阶:', state.case_level, '剩余香韵:', state.scents)
    burning = [HitContext(character_inputs={EMILIE_ID: EmilieHitInputs(target_burning=True)})]
    request = request.model_copy(update={'action': emilie.action('cleardew'), 'hit_contexts': burning})
    result = calculate_action(request)
    print(f'清露香氛（敌人处于燃烧状态）期望伤害 {result.damages[0].expected:.0f}')

    battle = simulate_battle(BattleRequest(
        party=party(), damage_mode='expected', active_index=1,
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            Swap(actor=EMILIE_ID), ActionCommand(action='skill'), ActionCommand(action='burst'),
            *[ActionCommand(action='normal') for _ in range(4)], Wait(frames=300),
            Swap(actor=BENNETT_ID), ActionCommand(action='skill'), Wait(frames=600),
        ])]))
    print('按帧战斗:', battle.completed, battle.error or '')
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1])[:8]:
        print(f'  {name}: {amount:.0f}')


if __name__ == '__main__':
    main()
