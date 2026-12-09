"""Run with PYTHONPATH=src python -m examples.valeriy."""
from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    PartyMember,
    Rotation,
    Swap,
    Wait,
    apply_action_result,
    artifacts_from_stats,
    calculate_action,
    load_character,
    simulate_battle,
)
from gi_simulator.catalog.characters import VALERIY
from gi_simulator.skills.valeriy import actions as valeriy
from gi_simulator.skills.valeriy.models import ValeriyState

VID = VALERIY.character_id


def main():
    atk_artifacts = artifacts_from_stats(
        main_stats=dict(sands='attack_percent', goblet='electro_damage_bonus', circlet='crit_rate'),
        substats={'attack_percent': 30, 'crit_rate': 25, 'crit_damage': 50},
    )
    party = [
        PartyMember(character=load_character('valeriy'), artifacts=atk_artifacts, constellation=6),
        PartyMember(character=load_character('clorinde'), artifacts=atk_artifacts),
        PartyMember(character=load_character('odette'), artifacts=atk_artifacts),
        PartyMember(character=load_character('fischl'), artifacts=atk_artifacts),
    ]

    # 显式动作：战技展开蓄雷护盾并获得冲击势能 -> 特殊重击「臼炮直射·抵近轰击」赋予「攻斥指令」
    req = ActionRequest(action=valeriy.cast_skill(), party=party, character_states={VID: ValeriyState()})
    req = apply_action_result(req, calculate_action(req))
    print('战技后冲击势能:', req.character_states[VID].impact_momentum)

    ca_res = calculate_action(req.model_copy(update={'action': valeriy.cast_mortar_shot()}))
    req = apply_action_result(req, ca_res)
    print('特殊重击期望伤害:', f'{ca_res.damages[0].expected:.1f}',
          '攻斥指令层数:', req.character_states[VID].directive_stacks)

    # 按帧战斗：奥黛塔开启星超导与极星辉域，瓦列里 E Q 后克洛琳德输出触发突破一与攻斥指令
    battle = simulate_battle(BattleRequest(
        party=party,
        damage_mode='expected',
        log_mode='full',
        rotations=[Rotation(steps=[
            Swap(actor='odette'),
            ActionCommand(action='skill'),
            ActionCommand(action='burst'),
            Swap(actor='fischl'),
            ActionCommand(action='skill'),
            Swap(actor='valeriy'),
            ActionCommand(action='skill'),
            ActionCommand(action='burst'),
            Swap(actor='clorinde'),
            ActionCommand(action='skill'),
            ActionCommand(action='normal'),
            ActionCommand(action='normal'),
            ActionCommand(action='normal'),
            Swap(actor='valeriy'),
            ActionCommand(action='charged_attack'),
            Wait(frames=120),
        ])],
    ))
    print('按帧战斗完成:', battle.completed, battle.error or '')
    print('总伤害:', f'{battle.total_damage:.1f}')
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1]):
        print(f'  {name}: {amount:.1f}')


if __name__ == '__main__':
    main()
