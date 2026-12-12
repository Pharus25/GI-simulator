"""Run with PYTHONPATH=src python -m examples.mitya."""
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
from gi_simulator.catalog.characters import MITYA
from gi_simulator.skills.mitya import actions as mitya
from gi_simulator.skills.mitya.models import MityaState

MID = MITYA.character_id


def main():
    artifacts = artifacts_from_stats(
        main_stats=dict(sands='elemental_mastery', goblet='electro_damage_bonus', circlet='crit_damage'),
        substats={'elemental_mastery': 120, 'crit_rate': 30, 'crit_damage': 60},
    )
    party = [
        PartyMember(character=load_character('mitya'), weapon=load_weapon('starsealededict'), artifacts=artifacts,
                    constellation=2),
        PartyMember(character=load_character('kaeya'), artifacts=artifacts),
        PartyMember(character=load_character('shenhe')),
        PartyMember(character=load_character('fischl')),
    ]

    # 显式动作：长按战技创造过载炉心 -> 爆发创造 3 枚信标 -> 递变聚爆消耗 3 枚信标
    req = ActionRequest(action=mitya.cast_skill(hold=True), party=party, character_states={MID: MityaState()})
    req = apply_action_result(req, calculate_action(req))
    req = apply_action_result(req, calculate_action(req.model_copy(update={'action': mitya.cast_burst()})))
    implosion_res = calculate_action(req.model_copy(update={'action': mitya.cast_charged(beacons=3)}))
    print('显式递变聚爆期望伤害合计:', f'{sum(d.expected for d in implosion_res.damages):.1f}')

    # 按帧战斗：凯亚上冰 -> 米提亚长按战技触发星超导 -> 爆发 -> 递变聚爆 -> 稳态切换
    battle = simulate_battle(BattleRequest(
        party=party,
        damage_mode='expected',
        log_mode='full',
        active_index=1,
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            Swap(actor='mitya'),
            ActionCommand(action='skill_hold'),
            ActionCommand(action='burst'),
            ActionCommand(action='charged_attack[beacons=3]'),
            Wait(frames=180),
            ActionCommand(action='normal'),
            ActionCommand(action='normal'),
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
