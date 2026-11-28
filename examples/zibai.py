"""Run with python -m examples.zibai. 显式动作由调用方提供时隙浮光；最后一段用按帧战斗自动积攒浮光并触发月结晶。"""
from gi_simulator import (
    ActionRequest, PartyMember, BattleRequest, Rotation, ActionCommand, Swap, Wait,
    load_character, artifacts_from_stats, calculate_action, apply_action_result, simulate_battle,
)
from gi_simulator.skills.zibai import actions as zibai
from gi_simulator.skills.zibai.models import ZibaiState

ZIBAI_ID = 10000126


def main():
    artifacts = artifacts_from_stats(
        main_stats=dict(sands='defense_percent', goblet='geo_damage_bonus', circlet='crit_damage'),
        substats={'defense_percent': 30, 'crit_rate': 30, 'crit_damage': 60})
    party = [PartyMember(character=load_character('zibai'), artifacts=artifacts, constellation=2),
             PartyMember(character=load_character('columbina')), PartyMember(character=load_character('furina'))]
    # 天地忽然身：进入月转时隙，并获得太阴降（突破一）。
    request = ActionRequest(action=zibai.cast_skill(), party=party, character_states={ZIBAI_ID: ZibaiState()})
    request = apply_action_result(request, calculate_action(request))
    state = request.character_states[ZIBAI_ID]
    print('月转时隙:', state.phase_shift, '太阴降:', state.descent)
    # 显式接口不推进时钟：调用方写入积攒到的时隙浮光，再施放灵驹飞踏（第二段为直接月结晶伤害）。
    state.radiance = 100
    request = request.model_copy(update={'action': zibai.cast_stride()})
    result = calculate_action(request)
    print('灵驹飞踏:', [f'{d.expected:.0f}' for d in result.damages])

    # 按帧战斗：芙宁娜挂水后兹白进入模式，普攻与月结晶积攒浮光，满辉时第四段追加月结晶伤害。
    battle = simulate_battle(BattleRequest(
        party=party, damage_mode='expected', log_mode='full',
        rotations=[Rotation(steps=[
            Swap(actor='furina'), ActionCommand(action='skill'), Swap(actor='columbina'),
            ActionCommand(action='skill'), Swap(actor='zibai'), ActionCommand(action='skill'),
            *[ActionCommand(action='normal') for _ in range(4)], ActionCommand(action='skill'),
            ActionCommand(action='burst'), Wait(frames=120),
        ])]))
    print('按帧战斗:', battle.completed, battle.error or '')
    print('结束时浮光:', battle.final_state['characters'][str(ZIBAI_ID)]['radiance'])
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1]):
        print(f'  {name}: {amount:.0f}')


if __name__ == '__main__':
    main()
