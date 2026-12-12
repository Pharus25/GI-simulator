"""珐露珊：单步显式规则与按帧战斗最小示例。"""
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
    make_followup_request,
    simulate_battle,
)
from gi_simulator.skills.faruzan import cast_burst, cast_charged_attack, cast_skill


def main() -> None:
    faruzan = PartyMember(character=load_character('faruzan', level=90, ascension=6), constellation=6)
    xiao = PartyMember(character=load_character('xiao', level=90, ascension=6), constellation=0)

    # 1. 单步显式：Q（祈风之赐 + 诡风之祸）-> E（疾风示现）-> 满蓄力飓烈箭 -> 风压坍陷风涡（C4 回能 2）
    req = ActionRequest(party=[faruzan, xiao], caster_index=0, active_index=0, action=cast_burst())
    res_q = calculate_action(req)
    req = apply_action_result(req, res_q)

    res_e = calculate_action(req.model_copy(update={'action': cast_skill()}))
    req = apply_action_result(req, res_e)

    res_ca = calculate_action(req.model_copy(update={'action': cast_charged_attack()}))
    req = apply_action_result(req, res_ca)
    vortex_dmg = 0.0
    if res_ca.followups:
        res_vortex = calculate_action(make_followup_request(req, res_ca.followups[0]))
        vortex_dmg = res_vortex.damages[0].expected
        req = apply_action_result(req, res_vortex)

    print(
        f'爆发：{res_q.damages[0].expected:.1f}，战技：{res_e.damages[0].expected:.1f}，'
        f'飓烈箭：{res_ca.damages[0].expected:.1f} -> 风压坍陷风涡：{vortex_dmg:.1f}'
    )

    # 2. 按帧战斗：珐露珊 Q + E + 满蓄力飓烈箭 + 切魈 E E Q 下落
    battle = simulate_battle(BattleRequest(
        party=[faruzan, xiao],
        equipment_states={'faruzan': {'energy': 80}, 'xiao': {'energy': 70}},
        rotations=[Rotation(steps=[
            ActionCommand(action='burst'),
            ActionCommand(action='skill'),
            ActionCommand(action='charged_attack'),
            Swap(actor='xiao'),
            ActionCommand(action='skill'),
            ActionCommand(action='skill'),
            ActionCommand(action='burst'),
            ActionCommand(action='jump'),
            ActionCommand(action='high_plunge'),
            Wait(frames=120),
        ])],
    ))
    print(f'按帧战斗完成：{battle.completed}，总伤害：{battle.total_damage:.1f}')


if __name__ == '__main__':
    main()
