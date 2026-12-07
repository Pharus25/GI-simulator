"""罗莎莉亚：单步显式规则与按帧战斗最小示例。"""
from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    HitContext,
    PartyMember,
    Rotation,
    Wait,
    apply_action_result,
    calculate_action,
    load_character,
    simulate_battle,
)
from gi_simulator.skills.rosaria import CHARACTER_ID, cast_burst, cast_skill


def main():
    rosaria = PartyMember(character=load_character('rosaria', level=90, ascension=6), constellation=6)
    ayaka = PartyMember(character=load_character('kamisatoayaka', level=90, ascension=6), constellation=0)

    # 1. 单步显式：战技背后命中触发突破一与四命回能，随后施放爆发分享突破四暴击率并施加六命物抗削减
    req = ActionRequest(
        party=[rosaria, ayaka],
        caster_index=0,
        active_index=0,
        action=cast_skill(),
        hit_contexts=[HitContext(hit=True, critical=True), HitContext(hit=True, critical=True)],
    )
    res_e = calculate_action(req)
    req = apply_action_result(req, res_e)

    res_q = calculate_action(
        req.model_copy(
            update={
                'action': cast_burst(),
                'hit_contexts': [HitContext(hit=True, critical=True), HitContext(hit=True, critical=True)],
            }
        )
    )
    req = apply_action_result(req, res_q)
    state = req.character_states[CHARACTER_ID]

    print(
        f'战技总伤：{sum(d.expected for d in res_e.damages):.1f}（A1={state.a1_active}），'
        f'爆发两段：{sum(d.expected for d in res_q.damages):.1f}（A4 分享暴击={state.a4_crit_rate:.2f}%，C6={state.c6_active}）'
    )

    # 2. 按帧战斗：战技 + 爆发 + 等待 6 跳冰枪持续伤害（二命延长至 12 秒）
    battle = simulate_battle(
        BattleRequest(
            party=[rosaria, ayaka],
            equipment_states={'rosaria': {'energy': 60}},
            rotations=[
                Rotation(
                    steps=[
                        ActionCommand(actor='rosaria', action=cast_skill()),
                        ActionCommand(actor='rosaria', action=cast_burst()),
                        Wait(frames=800),
                    ]
                )
            ],
        )
    )
    print(f'按帧战斗总伤：{battle.total_damage:.1f}，帧数：{battle.duration_frames}')


if __name__ == '__main__':
    main()
