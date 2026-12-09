"""Run with PYTHONPATH=src python -m examples.kachina."""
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
from gi_simulator.catalog.characters import KACHINA
from gi_simulator.skills.kachina import actions as kachina
from gi_simulator.skills.kachina.models import KachinaState

KID = KACHINA.character_id


def main():
    artifacts = artifacts_from_stats(
        main_stats=dict(sands='defense_percent', goblet='geo_damage_bonus', circlet='crit_damage'),
        substats={'defense_percent': 30, 'crit_rate': 30, 'crit_damage': 60},
    )
    party = [
        PartyMember(character=load_character('kachina'), artifacts=artifacts, constellation=6),
        PartyMember(character=load_character('furina')),
        PartyMember(character=load_character('xilonen')),
        PartyMember(character=load_character('zhongli')),
    ]

    # 显式动作：长按战技召唤并搭乘 -> 搭乘普攻冲击 -> 元素爆发
    req = ActionRequest(action=kachina.cast_skill_hold(), party=party, character_states={KID: KachinaState()})
    req = apply_action_result(req, calculate_action(req))
    slam_res = calculate_action(req.model_copy(update={'action': kachina.cast_ride_slam()}))
    print('显式搭乘冲击期望伤害:', f'{slam_res.damages[0].expected:.1f}')

    burst_res = calculate_action(req.model_copy(update={'action': kachina.cast_burst()}))
    print('元素爆发期望伤害:', f'{burst_res.damages[0].expected:.1f}')

    # 按帧战斗：芙宁娜挂水 -> 卡齐娜长按 E 搭乘普攻 2 次 -> 再按 E 脱离转为独立转转 -> Q 触发二命/四命 -> 等待独立冲击耗尽夜魂值
    battle = simulate_battle(BattleRequest(
        party=party,
        damage_mode='expected',
        log_mode='full',
        rotations=[Rotation(steps=[
            Swap(actor='furina'),
            ActionCommand(action='skill'),
            Swap(actor='kachina'),
            ActionCommand(action='skill_hold'),
            ActionCommand(action='normal'),
            ActionCommand(action='normal'),
            ActionCommand(action='skill'),  # 脱离冲天转转，转为独立存在
            ActionCommand(action='burst'),
            Wait(frames=800),
        ])],
    ))
    print('按帧战斗完成:', battle.completed, battle.error or '')
    print('总伤害:', f'{battle.total_damage:.1f}')
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1]):
        print(f'  {name}: {amount:.1f}')


if __name__ == '__main__':
    main()
