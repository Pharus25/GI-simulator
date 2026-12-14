"""Run with PYTHONPATH=src python -m examples.travelerelectro. 展示旅行者（雷）显式动作与按帧战斗用法。"""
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
from gi_simulator.skills.traveler_electro import actions as traveler_electro
from gi_simulator.skills.traveler_electro.definition import CHARACTER_ID
from gi_simulator.skills.traveler_electro.models import TravelerElectroInputs


def main():
    artifacts = artifacts_from_stats(
        main_stats=dict(sands='energy_recharge', goblet='electro_damage_bonus', circlet='crit_rate'),
        substats={'energy_recharge': 40, 'crit_damage': 50, 'attack_percent': 20},
        sets={'emblemofseveredfate': 4},
    )
    party = [
        PartyMember(character=load_character('travelerelectro'), artifacts=artifacts, constellation=6),
        PartyMember(character=load_character('keqing')),
        PartyMember(character=load_character('fischl')),
        PartyMember(character=load_character('kaedeharakazuha')),
    ]

    # 显式动作：战技三段命中并拾取丰穰勾玉，随后施放元素爆发。
    req = ActionRequest(
        action=traveler_electro.cast_skill(hits=3),
        party=party,
        character_inputs={CHARACTER_ID: TravelerElectroInputs(skill_hit=True, pickup_amulets=True)},
    )
    skill_res = calculate_action(req)
    print('显式雷影剑 3 段期望:', [f'{d.expected:.0f}' for d in skill_res.damages])
    req = apply_action_result(req, skill_res)
    req = req.model_copy(update={'action': traveler_electro.cast_burst()})
    burst_res = calculate_action(req)
    print('显式雷轰电转初段期望:', f'{burst_res.damages[0].expected:.0f}')

    # 按帧战斗：旅行者（雷）施放战技（3 段）与爆发 -> 切刻晴拾取勾玉并普攻/重击触发威光落雷。
    battle = simulate_battle(
        BattleRequest(
            party=party,
            damage_mode='expected',
            log_mode='full',
            rotations=[
                Rotation(
                    steps=[
                        ActionCommand(action='skill[hits=3]'),
                        ActionCommand(action='burst'),
                        Swap(actor='keqing'),
                        ActionCommand(action='normal'),
                        ActionCommand(action='normal'),
                        ActionCommand(action='charged_attack'),
                        ActionCommand(action='normal'),
                        ActionCommand(action='normal'),
                        Wait(frames=180),
                    ]
                )
            ],
        )
    )
    print('按帧战斗:', battle.completed, battle.error or '')
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1]):
        print(f'  {name}: {amount:.0f}')


if __name__ == '__main__':
    main()
