"""迪奥娜：单步显式规则与按帧战斗最小示例。"""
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
from gi_simulator.models.events import ShieldEvent
from gi_simulator.skills.diona import CHARACTER_ID, cast_burst, cast_charged_attack, cast_skill


def main():
    diona = PartyMember(character=load_character('diona', level=90, ascension=6), constellation=6)

    # 1. 单步显式：长按战技（5 只猫爪 + 二命强化护盾）与爆发（六命 200 精通）
    req = ActionRequest(party=[diona], caster_index=0, active_index=0, action=cast_skill(hold=1))
    res_skill = calculate_action(req)
    req = apply_action_result(req, res_skill)
    res_burst = calculate_action(req.model_copy(update={'action': cast_burst()}))
    req = apply_action_result(req, res_burst)
    state = req.character_states[CHARACTER_ID]

    print(
        f'长按战技 5 爪总伤：{sum(d.expected for d in res_skill.damages):.1f}；'
        f'爆发初始伤害：{res_burst.damages[0].expected:.1f}（领域激活={state.burst_field_active}）'
    )

    # 2. 按帧战斗：长按战技 + 爆发 + 四命缩短满蓄力瞄准射击
    battle = simulate_battle(
        BattleRequest(
            party=[PartyMember(character=load_character('diona'), constellation=6)],
            equipment_states={'diona': {'energy': 80}},
            rotations=[
                Rotation(
                    steps=[
                        ActionCommand(actor='diona', action=cast_skill(hold=1)),
                        ActionCommand(actor='diona', action=cast_burst()),
                        ActionCommand(actor='diona', action=cast_charged_attack(hold=1)),
                        Wait(frames=800),
                    ]
                )
            ],
        )
    )
    res_burst = calculate_action(req.model_copy(update={'action': cast_burst()}))
    req = apply_action_result(req, res_burst)
    state = req.character_states[CHARACTER_ID]

    print(f'按帧战斗总伤：{battle.total_damage:.1f}，帧数：{battle.duration_frames}')


if __name__ == '__main__':
    main()
