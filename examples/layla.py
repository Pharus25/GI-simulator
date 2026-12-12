"""Run with PYTHONPATH=src python -m examples.layla. 演示莱依拉的护盾、晚星飞星、爆发星光弹与按帧战斗。"""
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
    load_weapon,
    simulate_battle,
)
from gi_simulator.skills.layla import actions as layla
from gi_simulator.skills.layla.definition import CHARACTER_ID

LAYLA_ID = CHARACTER_ID


def main():
    artifacts = artifacts_from_stats(
        main_stats=dict(sands='hp_percent', goblet='hp_percent', circlet='hp_percent'),
        substats={'hp_percent': 30, 'energy_recharge': 20},
        sets={'tenacityofthemillelith': 4},
    )
    party = [
        PartyMember(
            character=load_character('layla'),
            weapon=load_weapon('primordialjadecutter'),
            artifacts=artifacts,
            constellation=6,
        ),
        PartyMember(character=load_character('kaedeharakazuha')),
    ]

    # 显式动作：施放战技展开安眠帷幕护盾并造成冰元素伤害
    explicit_party = [
        PartyMember(
            character=load_character('layla'),
            weapon=load_weapon('primordialjadecutter'),
            constellation=6,
        ),
        PartyMember(character=load_character('kaedeharakazuha')),
    ]
    request = ActionRequest(action=layla.cast_skill(), party=explicit_party)
    result = calculate_action(request)
    request = apply_action_result(request, result)
    print('战技伤害:', f'{result.damages[0].expected:.1f}')
    print('护盾激活:', request.character_states[LAYLA_ID].shield_active)

    # 按帧战斗：莱依拉开盾开大 -> 切万叶放战技加星 -> 等待飞星与星光弹结算
    battle = simulate_battle(
        BattleRequest(
            party=party,
            seed=1,
            damage_mode='expected',
            log_mode='full',
            rotations=[
                Rotation(
                    steps=[
                        ActionCommand(action='skill'),
                        ActionCommand(action='burst'),
                        Swap(actor='kaedeharakazuha'),
                        ActionCommand(action='skill'),
                        Wait(frames=480),
                    ]
                )
            ],
        )
    )
    print('按帧战斗:', battle.completed, battle.error or '')
    print(f'总伤害: {battle.total_damage:.1f}')
    for log in battle.logs:
        if log.kind == 'shield':
            print(
                f'  第 {log.frame} 帧安眠帷幕护盾: {log.details["element"]}, '
                f'吸收量 {log.details["absorption"]:.0f}, 到期帧 {log.details["expires"]}'
            )
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1]):
        print(f'  {name}: {amount:.1f}')


if __name__ == '__main__':
    main()
