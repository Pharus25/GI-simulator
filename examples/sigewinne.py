"""希格雯示例：展示单段伤害、战技治疗与生命之契回能、爆发及按帧战斗。"""
from gi_simulator import (
    ActionCommand,
    ActionRequest,
    ArtifactBuild,
    BattleRequest,
    Enemy,
    HealthState,
    PartyMember,
    Rotation,
    SimulationRequest,
    WeaponBuild,
    apply_action_result,
    calculate_action,
    calculate_damage,
    load_character,
    simulate_battle,
)
from gi_simulator.skills.sigewinne.actions import (
    bubblebalm,
    cast_burst,
    cast_skill,
)


def main() -> None:
    sigewinne = load_character('sigewinne', level=90, ascension=6)
    furina = load_character('furina', level=90, ascension=6)
    weapon = WeaponBuild(key='aquasimulacra', level=90, ascension=6, refinement=1)
    artifacts = ArtifactBuild(
        mode='manual',
        main_stats={'sands': 'hp_percent', 'goblet': 'hp_percent', 'circlet': 'hp_percent'},
        substats={'hp_percent': 30, 'flat_hp': 1000, 'energy_recharge': 30, 'crit_damage': 30},
        sets={'emblemofseveredfate': 4},
    )

    single = calculate_damage(
        SimulationRequest(
            character=sigewinne,
            skill=bubblebalm(level=10),
            weapon=weapon,
            artifacts=artifacts,
            enemy=Enemy(level=90, resistance=10),
        )
    )
    print(f'单段激愈水球期望伤害：{single.expected:.1f}')

    req = ActionRequest(
        party=[
            PartyMember(character=sigewinne, weapon=weapon, artifacts=artifacts),
            PartyMember(character=furina),
        ],
        caster_index=0,
        active_index=0,
        action=cast_skill(hold=2),
        health_states={
            sigewinne.id: HealthState(current=40000, maximum=50000),
            furina.id: HealthState(current=30000, maximum=40000),
        },
    )
    res_skill = calculate_action(req)
    print(f'长按战技总期望伤害：{sum(d.expected for d in res_skill.damages):.1f}')
    print(f'战技治疗次数：{len(res_skill.healings)}')

    req_burst = apply_action_result(req, res_skill).model_copy(update={'action': cast_burst()})
    res_burst = calculate_action(req_burst)
    print(f'元素爆发 6 波总期望伤害：{sum(d.expected for d in res_burst.damages):.1f}')

    battle_req = BattleRequest(
        party=[
            PartyMember(character=sigewinne, weapon=weapon, artifacts=artifacts),
            PartyMember(character=furina),
        ],
        rotations=[
            Rotation(steps=[
                ActionCommand(action='skill[hold=2]'),
                ActionCommand(action='burst'),
            ])
        ],
        damage_mode='expected',
    )
    battle_res = simulate_battle(battle_req)
    print(f'按帧战斗完成：{battle_res.completed}，总伤害：{battle_res.total_damage:.1f}，耗时：{battle_res.duration_frames} 帧')


if __name__ == '__main__':
    main()
