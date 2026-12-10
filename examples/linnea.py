"""Run with PYTHONPATH=src python -m examples.linnea."""
from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    HealthState,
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
from gi_simulator.catalog.characters import LINNEA
from gi_simulator.skills.linnea import actions as linnea
from gi_simulator.skills.linnea.models import LinneaState

LID = LINNEA.character_id


def main():
    artifacts = artifacts_from_stats(
        main_stats=dict(sands='defense_percent', goblet='defense_percent', circlet='crit_damage'),
        substats={'defense_percent': 30, 'crit_rate': 30, 'crit_damage': 60},
    )
    party = [
        PartyMember(character=load_character('linnea'), artifacts=artifacts, constellation=2),
        PartyMember(character=load_character('zibai'), artifacts=artifacts),
        PartyMember(character=load_character('columbina')),
        PartyMember(character=load_character('furina')),
    ]

    # 显式动作：战技 -> 连续点按投喂（百万吨重锤）-> 元素爆发治疗
    req = ActionRequest(action=linnea.cast_skill(), party=party, character_states={LID: LinneaState()})
    req = apply_action_result(req, calculate_action(req))
    feed_res = calculate_action(req.model_copy(update={'action': linnea.cast_skill_feed()}))
    print('显式百万吨重锤期望伤害:', f'{feed_res.damages[0].expected:.1f}')

    burst_res = calculate_action(req.model_copy(
        update={'action': linnea.cast_burst(),
                'health_states': {m.character.id: HealthState(current=5000, maximum=20000) for m in party}}
    ))
    print('元素爆发首次全队治疗:', [f'{h.healing.amount:.1f}' for h in burst_res.healings])

    # 按帧战斗：芙宁娜挂水 + 莉奈娅触发月笼，随后展示露米超厉害形态交替、百万吨重锤、普通厉害形态与爆发持续治疗
    battle = simulate_battle(BattleRequest(
        party=party,
        damage_mode='expected',
        log_mode='full',
        health_states={m.character.id: HealthState(current=5000, maximum=20000) for m in party},
        rotations=[Rotation(steps=[
            Swap(actor='furina'),
            ActionCommand(action='skill'),
            Swap(actor='linnea'),
            ActionCommand(action='charged_attack'),
            Wait(frames=60),
            ActionCommand(action='charged_attack'),
            Wait(frames=60),
            ActionCommand(action='charged_attack'),
            Wait(frames=60),
            ActionCommand(action='skill'),
            Wait(frames=1100),
            ActionCommand(action='skill'),
            ActionCommand(action='skill_feed'),
            ActionCommand(action='burst'),
            Wait(frames=400),
        ])],
    ))
    print('按帧战斗完成:', battle.completed, battle.error or '')
    print('总伤害:', f'{battle.total_damage:.1f}')
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1]):
        print(f'  {name}: {amount:.1f}')
    total_heal = sum(e.details.get('amount', 0) for e in battle.logs if e.kind == 'healing')
    print('战斗总治疗量:', f'{total_heal:.1f}')


if __name__ == '__main__':
    main()
