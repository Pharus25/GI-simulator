"""旅行者（风）可运行示例：演示普攻、点按/长按战技、元素爆发与国家队按帧战斗。"""
from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    PartyMember,
    Rotation,
    Swap,
    Wait,
    calculate_action,
    load_character,
    simulate_battle,
)
from gi_simulator.skills.traveler_anemo.actions import cast_burst, cast_skill_hold
from gi_simulator.skills.traveler_anemo.models import TravelerAnemoInputs


def main() -> None:
    member_lumine = load_character('traveleranemo')
    party_member = PartyMember(character=member_lumine)
    req_skill = ActionRequest(
        party=[party_member],
        action=cast_skill_hold(hold_ticks=6),
        character_inputs={member_lumine.id: TravelerAnemoInputs(absorb_element='pyro')},
    )
    res_skill = calculate_action(req_skill)
    print(f'长按风涡剑（火转化）共 {len(res_skill.damages)} 段，期望总伤: {sum(d.expected for d in res_skill.damages):.1f}')

    req_burst = ActionRequest(
        party=[party_member],
        action=cast_burst(),
        character_inputs={member_lumine.id: TravelerAnemoInputs(absorb_element='hydro')},
    )
    res_burst = calculate_action(req_burst)
    print(f'风息激荡（水转化）共 {len(res_burst.damages)} 段，期望总伤: {sum(d.expected for d in res_burst.damages):.1f}')

    bennett = PartyMember(character=load_character('bennett'), constellation=6)
    traveler = PartyMember(character=member_lumine, constellation=6)
    battle_req = BattleRequest(
        party=[bennett, traveler],
        damage_mode='expected',
        log_mode='full',
        rotations=[
            Rotation(
                steps=[
                    Swap(actor='bennett'),
                    ActionCommand(action='burst'),
                    ActionCommand(action='skill'),
                    Swap(actor='traveleranemo'),
                    ActionCommand(action=cast_skill_hold(hold_ticks=6)),
                    ActionCommand(action=cast_burst()),
                    *[ActionCommand(action='normal') for _ in range(5)],
                    ActionCommand(action='charged_attack'),
                    Wait(frames=300),
                ]
            )
        ],
    )
    battle_res = simulate_battle(battle_req)
    print(f'按帧战斗总帧数: {battle_res.duration_frames}, 总伤害: {battle_res.total_damage:.1f}')


if __name__ == '__main__':
    main()
