"""Run with python -m examples.alyosha. 显式接口演示弋猎印记与猎者之准、轰霆猎场与图加林；最后一段按帧战斗演示星超导队。"""
from gi_simulator import (
    ActionRequest, PartyMember, BattleRequest, Rotation, ActionCommand, Swap, Wait,
    load_character, artifacts_from_stats, calculate_action, apply_action_result, simulate_battle,
)
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.skills.alyosha import actions as alyosha
from gi_simulator.skills.alyosha.models import AlyoshaState

ALYOSHA_ID = 10000148


def main():
    artifacts = artifacts_from_stats(
        main_stats=dict(sands='energy_recharge', goblet='electro_damage_bonus', circlet='crit_damage'),
        substats={'attack_percent': 20, 'energy_recharge': 30, 'crit_rate': 30, 'crit_damage': 60})
    party = [PartyMember(character=load_character('alyosha'), artifacts=artifacts, constellation=6),
             PartyMember(character=load_character('odette')), PartyMember(character=load_character('sandrone')),
             PartyMember(character=load_character('citlali'))]
    # 显式接口：战技命中施加弋猎印记，再次命中时激活印记，获得猎者之准。
    request = ActionRequest(action=alyosha.cast_skill(), party=party, character_states={ALYOSHA_ID: AlyoshaState()})
    for label in ('施加印记', '激活印记'):
        result = calculate_action(request)
        request = apply_action_result(request, result)
        state = request.character_states[ALYOSHA_ID]
        print(f'战技（{label}）: {result.damages[0].expected:.0f}  印记={state.mark} 猎者之准={state.precision}')
    # 猎者之准只作用于当前场上角色（这里切到奥黛塔）。
    on_field = request.model_copy(update={'active_index': 1})
    print('奥黛塔攻击力:', f'{resolve_member_stats(request, 1)["attack"]:.0f} → {resolve_member_stats(on_field, 1)["attack"]:.0f}')
    # 轰霆猎场与图加林：施放爆发后由调用方按 118 帧间隔调用（按帧战斗自动安排）。
    request = apply_action_result(request, calculate_action(request.model_copy(update={'action': alyosha.cast_burst()})))
    for label, action in (('轰霆猎场', alyosha.cast_field_tick()), ('图加林', alyosha.cast_tugarin())):
        result = calculate_action(request.model_copy(update={'action': action}))
        print(f'{label}: {result.damages[0].expected:.0f}  治疗 {len(result.healings)} 次')

    battle = simulate_battle(BattleRequest(
        party=party, damage_mode='expected', equipment_states={'alyosha': {'energy': 70}},
        rotations=[Rotation(steps=[
            Swap(actor='citlali'), ActionCommand(action='skill'), Swap(actor='alyosha'),
            ActionCommand(action='skill'), ActionCommand(action='burst'), Swap(actor='odette'),
            ActionCommand(action='skill'), ActionCommand(action='skill'), Swap(actor='sandrone'),
            ActionCommand(action='skill'), ActionCommand(action='charged_attack'), Wait(frames=300),
        ])]))
    print('按帧战斗:', battle.completed, battle.error or '')
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1])[:8]:
        print(f'  {name}: {amount:.0f}')


if __name__ == '__main__':
    main()
