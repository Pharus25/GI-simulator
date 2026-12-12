"""Run with python -m examples.lynette. 展示琳妮特单段/显式动作与按帧战斗用法。"""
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
from gi_simulator.skills.lynette import actions as lynette
from gi_simulator.skills.lynette.models import LynetteInputs

LYNETTE_ID = 10000083


def main():
    artifacts = artifacts_from_stats(
        main_stats=dict(sands='attack_percent', goblet='anemo_damage_bonus', circlet='crit_damage'),
        substats={'attack_percent': 20, 'crit_damage': 50, 'energy_recharge': 30},
        sets={'viridescentvenerer': 4},
    )
    party = [
        PartyMember(character=load_character('lynette'), artifacts=artifacts, constellation=6),
        PartyMember(character=load_character('kaeya')),
        PartyMember(character=load_character('bennett')),
        PartyMember(character=load_character('xiangling')),
    ]

    # 显式动作：战技命中治疗、获得六命风附魔与 +20% 风伤，随后施放爆发并指定火元素转化。
    req = ActionRequest(
        action=lynette.cast_skill(),
        party=party,
        character_inputs={LYNETTE_ID: LynetteInputs(skill_hit=True, drain_ticks=4)},
    )
    req = apply_action_result(req, calculate_action(req))
    req = req.model_copy(
        update={
            'action': lynette.cast_burst(),
            'character_inputs': {LYNETTE_ID: LynetteInputs(absorb_element='pyro')},
        }
    )
    req = apply_action_result(req, calculate_action(req))
    req = req.model_copy(update={'action': lynette.DEFINITION.action('vivid_shot', 10)})
    vivid = calculate_action(req)
    print('显式彩练术弹期望:', [f'{d.expected:.0f}' for d in vivid.damages])

    # 按帧战斗：凯亚挂冰 -> 琳妮特战技与风附魔普攻/重击 -> 爆发与彩练术弹。
    battle = simulate_battle(
        BattleRequest(
            party=party,
            damage_mode='expected',
            log_mode='full',
            rotations=[
                Rotation(
                    steps=[
                        Swap(actor='kaeya'),
                        ActionCommand(action='skill'),
                        Swap(actor='lynette'),
                        ActionCommand(action='skill'),
                        ActionCommand(action='normal'),
                        ActionCommand(action='normal'),
                        ActionCommand(action='charged_attack'),
                        ActionCommand(action='burst'),
                        Wait(frames=400),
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
