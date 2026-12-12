"""柯莱：单步显式规则与按帧战斗最小示例。"""
from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    PartyMember,
    Rotation,
    Swap,
    Wait,
    apply_action_result,
    calculate_action,
    load_character,
    simulate_battle,
)
from gi_simulator.skills.collei import CHARACTER_ID, cast_burst, cast_skill


def main():
    collei = PartyMember(character=load_character('collei', level=90, ascension=6), constellation=4)
    fischl = PartyMember(character=load_character('fischl', level=90, ascension=6), constellation=6)

    req = ActionRequest(
        party=[collei, fischl],
        caster_index=0,
        active_index=0,
        action=cast_skill(),
    )
    res_skill = calculate_action(req)
    req = apply_action_result(req, res_skill)
    res_burst = calculate_action(req.model_copy(update={'action': cast_burst()}))
    print(
        f'战技两段期望合计：{sum(d.expected for d in res_skill.damages):.1f}，'
        f'爆发初段期望：{res_burst.damages[0].expected:.1f}'
    )

    battle = simulate_battle(
        BattleRequest(
            party=[
                PartyMember(character=load_character('fischl'), constellation=6),
                PartyMember(character=load_character('collei'), constellation=6),
            ],
            damage_mode='expected',
            rotations=[
                Rotation(
                    steps=[
                        ActionCommand(actor='fischl', action='skill'),
                        Swap(actor='collei'),
                        ActionCommand(actor='collei', action=cast_skill()),
                        ActionCommand(actor='collei', action=cast_burst()),
                        Wait(frames=420),
                    ]
                )
            ],
        )
    )
    print(
        f'按帧战斗总伤：{battle.total_damage:.1f}，'
        f'柯莱伤害：{battle.damage_by_character[CHARACTER_ID]:.1f}，'
        f'帧数：{battle.duration_frames}'
    )


if __name__ == '__main__':
    main()
