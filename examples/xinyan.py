"""辛焱：单步显式规则与按帧战斗最小示例。"""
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
    load_weapon,
    simulate_battle,
)
from gi_simulator.skills.xinyan import cast_burst, cast_skill


def main():
    xinyan = PartyMember(
        character=load_character('xinyan', level=90, ascension=6),
        constellation=6,
        weapon=load_weapon('theunforged'),
    )
    eula = PartyMember(
        character=load_character('eula', level=90, ascension=6),
        constellation=0,
        weapon=load_weapon('verdict'),
    )

    # 1. 单步显式：战技（单目标 hits=1 在 1 破下形成 2 级护盾，C4 减物抗）+ 爆发（C2 物理必暴并形成 3 级护盾）
    req = ActionRequest(party=[xinyan, eula], caster_index=0, active_index=0, action=cast_skill(hits=1))
    res_e = calculate_action(req)
    req = apply_action_result(req, res_e)

    res_q = calculate_action(req.model_copy(update={'action': cast_burst()}))
    print(
        f'热情拂扫挥舞：{res_e.damages[0].expected:.1f}（护盾等级 {req.character_states[xinyan.character.id].shield_level}），'
        f'叛逆刮弦初段：{res_q.damages[0].expected:.1f}，二命额外脉冲：{len(res_q.followups)} 次'
    )

    # 2. 按帧战斗：辛焱 E Q 后切优菈站场，享受突破四 +15% 物理伤害与四命 -15% 物理抗性
    battle = simulate_battle(
        BattleRequest(
            party=[xinyan, eula],
            equipment_states={'xinyan': {'energy': 60}, 'eula': {'energy': 80}},
            damage_mode='expected',
            rotations=[
                Rotation(
                    steps=[
                        ActionCommand(actor='xinyan', action='skill'),
                        ActionCommand(actor='xinyan', action='burst'),
                        Swap(actor='eula'),
                        ActionCommand(actor='eula', action='skill'),
                        ActionCommand(actor='eula', action='normal'),
                        ActionCommand(actor='eula', action='normal'),
                        Wait(frames=120),
                    ]
                )
            ],
        )
    )
    print(f'按帧战斗总伤：{battle.total_damage:.1f}，帧数：{battle.duration_frames}')


if __name__ == '__main__':
    main()
