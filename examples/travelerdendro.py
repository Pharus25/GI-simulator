"""Run with PYTHONPATH=src python -m examples.travelerdendro. 展示旅行者（草）显式动作与按帧战斗用法。"""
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
from gi_simulator.skills.traveler_dendro import actions as traveler_dendro
from gi_simulator.skills.traveler_dendro.definition import CHARACTER_ID
from gi_simulator.skills.traveler_dendro.models import TravelerDendroInputs


def main():
    artifacts = artifacts_from_stats(
        main_stats=dict(sands='energy_recharge', goblet='dendro_damage_bonus', circlet='crit_damage'),
        substats={'elemental_mastery': 80, 'crit_rate': 20, 'crit_damage': 40, 'energy_recharge': 30},
        sets={'deepwoodmemories': 4},
    )
    party = [
        PartyMember(character=load_character('travelerdendro'), artifacts=artifacts, constellation=6),
        PartyMember(character=load_character('xingqiu'), constellation=6),
        PartyMember(character=load_character('kukishinobu')),
        PartyMember(character=load_character('fischl'), constellation=6),
    ]

    # 显式动作：爆发（指定雷幻变与 5 层莲光遍照）-> 草灯莲攻击 -> 战技（C1 命中回能）。
    req = ActionRequest(
        action=traveler_dendro.cast_burst(),
        party=party,
        character_inputs={
            CHARACTER_ID: TravelerDendroInputs(
                transfig_element='electro',
                lotuslight_stacks=3,
                on_field_in_lamp=True,
            )
        },
    )
    req = apply_action_result(req, calculate_action(req))
    tick_res = calculate_action(req.model_copy(update={'action': traveler_dendro.cast_lamp_tick()}))
    skill_res = calculate_action(req.model_copy(update={'action': traveler_dendro.cast_skill()}))
    print('显式草灯莲攻击期望:', f'{tick_res.damages[0].expected:.1f}')
    print('显式草缘剑期望:', f'{skill_res.damages[0].expected:.1f}',
          '一命回能:', [e.amount for e in skill_res.energy_events])

    # 按帧战斗：旅行者（草）爆发 -> 战技 -> 行秋爆发（水幻变） -> 久岐忍战技。
    battle = simulate_battle(
        BattleRequest(
            party=party,
            damage_mode='expected',
            log_mode='full',
            rotations=[
                Rotation(
                    steps=[
                        ActionCommand(action='burst'),
                        ActionCommand(action='skill'),
                        Swap(actor='xingqiu'),
                        ActionCommand(action='skill'),
                        ActionCommand(action='burst'),
                        Swap(actor='kukishinobu'),
                        ActionCommand(action='skill'),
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
