"""旅行者（岩）示例：显式动作与按帧战斗。"""
from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    PartyMember,
    Rotation,
    Wait,
    apply_action_result,
    calculate_action,
    load_character,
    simulate_battle,
)
from gi_simulator.models.actions import EquipmentState, Talents
from gi_simulator.skills.traveler_geo.actions import cast_burst, cast_skill


def main() -> None:
    traveler = PartyMember(
        character=load_character('travelergeo', ascension=6),
        constellation=6,
        variant='lumine',
        talents=Talents(normal=10, skill=10, burst=10),
    )

    req = ActionRequest(party=[traveler], action=cast_skill(hold=True))
    skill_res = calculate_action(req)
    req = apply_action_result(req, skill_res)
    burst_res = calculate_action(req.model_copy(update={'action': cast_burst()}))
    print(f'显式星陨剑期望伤害: {skill_res.damages[0].expected:.1f}')
    print(f'显式岩潮叠嶂 4 段合计期望伤害: {sum(d.expected for d in burst_res.damages):.1f}')

    battle_res = simulate_battle(BattleRequest(
        party=[traveler],
        rotations=[Rotation(steps=[
            ActionCommand(actor='travelergeo', action='skill_hold'),
            ActionCommand(actor='travelergeo', action='burst'),
            ActionCommand(actor='travelergeo', action='normal'),
            ActionCommand(actor='travelergeo', action='normal'),
            ActionCommand(actor='travelergeo', action='normal'),
            ActionCommand(actor='travelergeo', action='normal'),
            ActionCommand(actor='travelergeo', action='normal'),
            ActionCommand(actor='travelergeo', action='charged_attack'),
            Wait(frames=120),
        ])],
        equipment_states={traveler.character.id: EquipmentState(energy=60.0)},
        seed=1,
        damage_mode='expected',
    ))
    print(f'按帧战斗总伤害: {battle_res.total_damage:.1f}, 总帧数: {battle_res.duration_frames}')


if __name__ == '__main__':
    main()
