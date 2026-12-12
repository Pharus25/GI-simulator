"""五郎：单步显式规则与按帧战斗最小示例。"""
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
from gi_simulator.skills.aratakiitto import cast_skill as itto_skill
from gi_simulator.skills.gorou import CHARACTER_ID, cast_burst, cast_skill


def main():
    gorou = PartyMember(character=load_character('gorou', level=90, ascension=6), constellation=6)
    itto = PartyMember(character=load_character('aratakiitto', level=90, ascension=6), constellation=0)
    albedo = PartyMember(character=load_character('albedo', level=90, ascension=6), constellation=0)

    # 1. 单步显式：三岩队伍施放战技与爆发，查看大将威仪档位与六命增益
    req = ActionRequest(
        party=[gorou, albedo, itto],
        caster_index=0,
        active_index=0,
        action=cast_skill(),
    )
    res_skill = calculate_action(req)
    req = apply_action_result(req, res_skill)
    res_burst = calculate_action(req.model_copy(update={'action': cast_burst()}))
    req = apply_action_result(req, res_burst)
    res_itto = calculate_action(req.model_copy(update={'caster_index': 2, 'active_index': 2, 'action': itto_skill()}))
    state = req.character_states[CHARACTER_ID]
    print(
        f'战技期望：{res_skill.damages[0].expected:.1f}，爆发期望：{res_burst.damages[0].expected:.1f}，'
        f'领域岩角色数：{state.field_geo_count}，一斗战技伤害：{res_itto.damages[0].expected:.1f}'
    )

    # 2. 按帧战斗：五郎 EQ 后切荒泷一斗输出
    battle = simulate_battle(
        BattleRequest(
            party=[
                PartyMember(character=load_character('gorou'), constellation=6),
                PartyMember(character=load_character('albedo'), constellation=0),
                PartyMember(character=load_character('aratakiitto'), constellation=0),
            ],
            rotations=[
                Rotation(
                    steps=[
                        ActionCommand(actor='gorou', action=cast_skill()),
                        ActionCommand(actor='gorou', action=cast_burst()),
                        Swap(actor='aratakiitto'),
                        ActionCommand(actor='aratakiitto', action='burst'),
                        ActionCommand(actor='aratakiitto', action='normal'),
                        ActionCommand(actor='aratakiitto', action='normal'),
                        Wait(frames=120),
                    ]
                )
            ],
        )
    )
    print(f'按帧战斗总伤：{battle.total_damage:.1f}，帧数：{battle.duration_frames}')


if __name__ == '__main__':
    main()
