"""早柚示例：单段技能、显式动作（战技长按/爆发）与按帧战斗。"""
from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    Rotation,
    SimulationRequest,
    Wait,
    apply_action_result,
    calculate_action,
    calculate_damage,
    initialize_health,
    load_character,
    simulate_battle,
)
from gi_simulator.catalog.characters import SAYU
from gi_simulator.models.actions import PartyMember
from gi_simulator.skills.sayu.actions import cast_burst, cast_skill, skill_kick_press
from gi_simulator.skills.sayu.models import SayuInputs


def main() -> None:
    sayu = load_character('sayu', level=90, ascension=6)
    single = calculate_damage(SimulationRequest(character=sayu, skill=skill_kick_press(level=10)))
    print(f'单段点按风风轮舞踢期望伤害：{single.expected:.1f}')

    request = initialize_health(ActionRequest(
        party=[PartyMember(character=sayu, constellation=6)],
        caster_index=0,
        active_index=0,
        action=cast_skill(level=10, hold=120),
        character_inputs={SAYU.character_id: SayuInputs(absorbed='hydro')},
    ))
    skill_result = calculate_action(request)
    print(f'显式长按战技（水转化）总伤害：{sum(d.expected for d in skill_result.damages):.1f}，段数：{len(skill_result.damages)}')

    next_req = apply_action_result(request, skill_result)
    next_req = next_req.model_copy(update={'action': cast_burst(level=10)})
    burst_result = calculate_action(next_req)
    print(f'显式爆发发动伤害：{burst_result.damages[0].expected:.1f}，全队治疗：{burst_result.healings[0].healing.amount:.1f}')

    battle_req = BattleRequest(
        party=[{'character': 'sayu', 'constellation': 6}],
        rotations=[Rotation(steps=[
            ActionCommand(action='skill[hold=90]'),
            ActionCommand(action='burst'),
            ActionCommand(action='normal'),
            ActionCommand(action='normal'),
            Wait(frames=180),
        ])],
        damage_mode='expected',
    )
    battle_res = simulate_battle(battle_req)
    print(f'按帧战斗完成：{battle_res.completed}，总伤害：{battle_res.total_damage:.1f}')


if __name__ == '__main__':
    main()
