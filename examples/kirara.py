"""绮良良示例：显式动作与按帧战斗。"""
from gi_simulator import (
    ActionCommand, ActionRequest, BattleRequest, Rotation, Wait,
    apply_action_result, calculate_action, load_character, simulate_battle,
)
from gi_simulator.models.actions import PartyMember
from gi_simulator.skills.kirara.actions import cast_burst, cast_skill


def main() -> None:
    kirara = load_character('kirara', level=90, ascension=6)
    request = ActionRequest(
        party=[PartyMember(character=kirara, constellation=6)],
        caster_index=0,
        action=cast_skill(hold=90),
    )
    skill_result = calculate_action(request)
    print('长按战技伤害:', [round(d.expected, 2) for d in skill_result.damages])

    burst_result = calculate_action(ActionRequest(
        party=[PartyMember(character=kirara, constellation=6)],
        caster_index=0,
        action=cast_burst(),
    ))
    print('元素爆发伤害:', round(burst_result.damages[0].expected, 2))

    battle = BattleRequest(
        party=[{'character': 'kirara', 'constellation': 6}],
        damage_mode='expected',
        rotations=[Rotation(steps=[
            ActionCommand(action='skill[hold=90]'),
            ActionCommand(action='burst'),
            ActionCommand(action='normal'),
            ActionCommand(action='normal'),
            Wait(frames=600),
        ])],
    )
    battle_result = simulate_battle(battle)
    shields = [round(e.details['absorption'], 2) for e in battle_result.logs if e.kind == 'shield']
    print('按帧战斗总伤害:', round(battle_result.total_damage, 2), '护盾:', shields)


if __name__ == '__main__':
    main()
