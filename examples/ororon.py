"""Run with python -m examples.ororon. 显式动作中队友的夜魂性质伤害触发显象超感；最后一段用按帧战斗自动调度。"""
from gi_simulator import (
    ActionRequest, PartyMember, BattleRequest, Rotation, ActionCommand, Swap, Wait,
    load_character, calculate_action, apply_action_result, simulate_battle,
)
from gi_simulator.skills.chasca import actions as chasca
from gi_simulator.skills.ororon import actions as ororon
from gi_simulator.skills.ororon.mechanics import expire_ororon

ORORON_ID, CHASCA_ID, BENNETT_ID, CITLALI_ID = 10000105, 10000104, 10000032, 10000107
TEAM = ('chasca', 'ororon', 'bennett', 'citlali')


def party():
    return [PartyMember(character=load_character(key)) for key in TEAM]


def main():
    request = ActionRequest(action=ororon.cast_skill(), party=party(), caster_index=1, active_index=1)
    request = apply_action_result(request, calculate_action(request))
    state = request.character_states[ORORON_ID]
    state.nightsoul = 20  # 显式接口不推进夜魂迸发：调用方给出夜魂值
    request = request.model_copy(update={'action': chasca.cast_skill(), 'caster_index': 0, 'active_index': 0})
    result = calculate_action(request)
    request = apply_action_result(request, result)
    print('恰斯卡夜魂性质伤害触发:', [f.reason for f in result.followups],
          '欧洛伦夜魂值:', request.character_states[ORORON_ID].nightsoul)
    request = expire_ororon(request, 'hypersense')  # 显式接口由调用方推进 1.8 秒限频的到期
    print('限频到期后可再次触发:', request.character_states[ORORON_ID].hypersense_ready)

    battle = simulate_battle(BattleRequest(
        party=party(), damage_mode='expected',
        rotations=[Rotation(steps=[
            Swap(actor=ORORON_ID), ActionCommand(action='skill'), ActionCommand(action='burst'),
            Swap(actor=BENNETT_ID), ActionCommand(action='burst'), ActionCommand(action='skill'),
            Swap(actor=CITLALI_ID), ActionCommand(action='skill'), ActionCommand(action='burst'),
            Swap(actor=CHASCA_ID), ActionCommand(action='skill'),
            *[ActionCommand(action='charged_attack') for _ in range(5)], ActionCommand(action='burst'), Wait(frames=60),
        ])]))
    print('按帧战斗:', battle.completed, battle.error or '')
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1])[:12]:
        print(f'  {name}: {amount:.0f}')


if __name__ == '__main__':
    main()
