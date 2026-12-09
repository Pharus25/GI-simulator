"""Run with PYTHONPATH=src python -m examples.lohen."""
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
from gi_simulator.catalog.characters import LOHEN
from gi_simulator.skills.lohen import actions as lohen
from gi_simulator.skills.lohen.models import LohenState

LID = LOHEN.character_id


def main():
    lohen_artifacts = artifacts_from_stats(
        main_stats=dict(sands='attack_percent', goblet='cryo_damage_bonus', circlet='crit_damage'),
        substats={'attack_percent': 30, 'crit_rate': 30, 'crit_damage': 60},
    )
    furina_artifacts = artifacts_from_stats(
        main_stats=dict(sands='hp_percent', goblet='hydro_damage_bonus', circlet='crit_rate'),
        substats={'hp_percent': 30, 'crit_rate': 25, 'crit_damage': 50},
    )
    party = [
        PartyMember(character=load_character('lohen'), artifacts=lohen_artifacts, constellation=2),
        PartyMember(character=load_character('furina'), artifacts=furina_artifacts, constellation=0),
        PartyMember(character=load_character('escoffier'), constellation=0),
        PartyMember(character=load_character('shenhe'), constellation=0),
    ]

    # 显式动作：进入奇谋 -> 爆发
    req = ActionRequest(action=lohen.cast_skill(), party=party, character_states={LID: LohenState()})
    req = apply_action_result(req, calculate_action(req))
    burst_res = calculate_action(req.model_copy(update={'action': lohen.cast_burst()}))
    print('显式元素爆发 6 段总期望伤害:', f'{sum(d.expected for d in burst_res.damages):.1f}')

    # 按帧战斗：队友挂水冰输出积攒争胜，洛恩切入奇谋、普攻攒欢悦、镂骨彻心与元素爆发
    battle = simulate_battle(BattleRequest(
        party=party,
        damage_mode='expected',
        log_mode='full',
        rotations=[Rotation(steps=[
            Swap(actor='furina'),
            ActionCommand(action='skill'),
            ActionCommand(action='burst'),
            Swap(actor='shenhe'),
            ActionCommand(action='skill'),
            ActionCommand(action='burst'),
            Swap(actor='escoffier'),
            ActionCommand(action='skill'),
            ActionCommand(action='burst'),
            Swap(actor='lohen'),
            ActionCommand(action='skill'),
            ActionCommand(action='normal'),
            ActionCommand(action='normal'),
            ActionCommand(action='normal'),
            ActionCommand(action='normal'),
            ActionCommand(action='normal'),
            ActionCommand(action='charged_attack'),
            ActionCommand(action='skill'),
            ActionCommand(action='burst'),
            ActionCommand(action='normal'),
            Wait(frames=120),
        ])],
    ))
    print('按帧战斗完成:', battle.completed, battle.error or '')
    print('总伤害:', f'{battle.total_damage:.1f}')
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1]):
        print(f'  {name}: {amount:.1f}')


if __name__ == '__main__':
    main()
