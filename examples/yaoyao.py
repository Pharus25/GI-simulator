"""瑶瑶：单步显式规则与按帧战斗最小示例。"""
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
from gi_simulator.skills.yaoyao.actions import cast_burst, cast_mega_radish, cast_skill, cast_skill_radish


def main():
    yaoyao = PartyMember(
        character=load_character('yaoyao', level=90, ascension=6),
        constellation=6,
        weapon=load_weapon('staffofthescarletsands'),
    )
    nahida = PartyMember(character=load_character('nahida', level=90, ascension=6), constellation=0)

    # 1. 单步显式：战技 + 爆发 + 白玉萝卜（触发一命草伤与二命回能）+ 六命大萝卜
    req = ActionRequest(party=[yaoyao, nahida], caster_index=0, active_index=0, action=cast_skill())
    res_e = calculate_action(req)
    req = apply_action_result(req, res_e)

    res_q = calculate_action(req.model_copy(update={'action': cast_burst()}))
    req = apply_action_result(req, res_q)

    res_r = calculate_action(req.model_copy(update={'active_index': 1, 'action': cast_skill_radish()}))
    res_mega = calculate_action(req.model_copy(update={'active_index': 1, 'action': cast_mega_radish()}))

    print(
        f'爆发初段：{res_q.damages[0].expected:.1f}，'
        f'桂子仙机白玉萝卜：{res_r.damages[0].expected:.1f}，'
        f'超厉害·大萝卜：{res_mega.damages[0].expected:.1f}'
    )

    # 2. 按帧战斗：瑶瑶战技 + 爆发 + 冲刺后切纳西妲站场
    battle = simulate_battle(
        BattleRequest(
            party=[yaoyao, nahida],
            damage_mode='expected',
            equipment_states={'yaoyao': {'energy': 80}},
            rotations=[
                Rotation(
                    steps=[
                        ActionCommand(actor='yaoyao', action='skill'),
                        ActionCommand(actor='yaoyao', action='burst'),
                        ActionCommand(actor='yaoyao', action='dash'),
                        Swap(actor='nahida'),
                        Wait(frames=480),
                    ]
                )
            ],
        )
    )
    energy = battle.final_state['equipment']['10000077']['energy']
    print(f'按帧战斗总伤害：{battle.total_damage:.1f}，瑶瑶结束能量：{energy:.1f}')


if __name__ == '__main__':
    main()
