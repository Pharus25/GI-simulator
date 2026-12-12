"""九条裟罗：单步显式规则与按帧战斗最小示例。"""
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
from gi_simulator.skills.kujousara import CHARACTER_ID, cast_burst, cast_charged_attack, cast_skill


def main() -> None:
    sara = PartyMember(character=load_character('kujousara', level=90, ascension=6), constellation=6)
    raiden = PartyMember(character=load_character('raidenshogun', level=90, ascension=6), constellation=0)

    # 1. 单步显式：E（C2 弱化乌羽）-> 满蓄力（消耗乌羽护持留下天狗咒雷·伏）-> Q（金刚坏 + 6 道雷砾）
    req = ActionRequest(party=[sara, raiden], caster_index=0, active_index=0, action=cast_skill())
    res_e = calculate_action(req)
    req = apply_action_result(req, res_e)

    res_ca = calculate_action(req.model_copy(update={'action': cast_charged_attack()}))
    req = apply_action_result(req, res_ca)
    ambush_dmg = 0.0
    if res_ca.followups:
        res_ambush = calculate_action(make_followup_request(req, res_ca.followups[0]))
        ambush_dmg = res_ambush.damages[0].expected
        req = apply_action_result(req, res_ambush)

    res_q = calculate_action(req.model_copy(update={'action': cast_burst()}))
    print(
        f'战技 C2 乌羽：{res_e.damages[0].expected:.1f}，'
        f'满蓄力：{res_ca.damages[0].expected:.1f} -> 天狗咒雷·伏：{ambush_dmg:.1f}，'
        f'爆发（{len(res_q.damages)} 段）：{sum(d.expected for d in res_q.damages):.1f}'
    )

    # 2. 按帧战斗：九条裟罗 E + 蓄力 + Q 切雷电将军吃攻与 6 命雷伤暴伤
    battle = simulate_battle(BattleRequest(
        party=[sara, raiden],
        equipment_states={'kujousara': {'energy': 80}, 'raidenshogun': {'energy': 90}},
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            ActionCommand(action='charged_attack'),
            ActionCommand(action='burst'),
            Swap(actor='raidenshogun'),
            ActionCommand(action='burst'),
            ActionCommand(action='normal'),
            ActionCommand(action='normal'),
            Wait(frames=120),
        ])],
    ))
    print(f'按帧战斗完成：{battle.completed}，总伤害：{battle.total_damage:.1f}')


if __name__ == '__main__':
    main()
